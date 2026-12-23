"""Audit the Docker integration checks. No human labels or journal results."""

from __future__ import annotations

import argparse
import itertools
import json
import math
import subprocess
import tempfile
from pathlib import Path

from capture_recovery_check import BUDGETS, CHECK, FRESH_PLAN, PLAN, endpoint
from compare_recovery import prepare, read_rows, run_case, summarize, validate_refs

from driftwatch.runtime.archive import Archive
from driftwatch.runtime.promql import build_query, freshness_query


def require(condition, message):
    if not condition:
        raise ValueError(message)


def observations(url, start, job):
    spec = type(CHECK).from_dict({**CHECK.to_dict(), "scope": {**CHECK.scope, "job": job}})
    reader = Archive(url, max_calls=2, max_bytes=2**20)
    values, stamps = reader.pair((build_query(spec), freshness_query(spec)), start, start + 50, 5)
    grid = list(range(start, start + 51, 5))
    require(sorted(values) == grid == sorted(stamps), "Incomplete telemetry reference")
    return dict(values=[values[t] for t in grid], stamps=[stamps[t] - start for t in grid])


def certificate(values, stamps, threshold=5):
    """Independent exhaustive sign check for the fixed 11-slot lab rule.

    Discard out-of-window and repeated scrapes. Require both wall and raw
    elapsed time for contradictions. Enumerate every unknown sign for support.
    """
    require(len(values) == len(stamps) == 11, "Wrong lab window length")
    observed = {}
    previous = -math.inf
    for i, (value, stamp) in enumerate(zip(values, stamps, strict=True)):
        if (value is not None and stamp is not None and stamp >= 0 and stamp > previous
                and 0 <= 5 * i - stamp <= 7):
            observed[i] = value > threshold
            previous = stamp
    for left in range(8):
        for right in range(left + 3, 11):
            if (all(observed.get(k, False) for k in range(left, right + 1))
                    and stamps[right] - stamps[left] >= 15
                    and all(stamps[k] - stamps[k-1] <= 7.5 for k in range(left + 1, right + 1))):
                return "CONTRADICTED"
    if len(observed) < 8 or max((s for s in stamps if s is not None), default=-1) < 43:
        return "UNCERTAIN"
    missing = sorted(set(range(11)) - observed.keys())
    for signs in itertools.product([False, True], repeat=len(missing)):
        filled = observed | dict(zip(missing, signs, strict=True))
        if any(all(filled[k] for k in range(left, left + 4)) for left in range(8)):
            return "UNCERTAIN"
    return "SUPPORTED"


def full_reference(series, threshold=5):
    stamps = series["stamps"]
    require(all(0 <= i * 5 - stamp <= 2 for i, stamp in enumerate(stamps)),
            "Stale or future scrape in complete reference")
    require(all(0 < b - a <= 7.5 for a, b in itertools.pairwise(stamps)),
            "Discontinuous complete reference")
    return certificate(**series, threshold=threshold)


def ledger_reference(log, start):
    # The client measures actual successful response completions. No PromQL,
    # no interpolation of the server counter and no planned rates as labels.
    rates = [sum(t - 10 < end <= t and status == 200 for _, end, status in log) / 10
             for t in range(start, start + 51, 5)]
    over = [v > 5 for v in rates]
    persistent = any(all(over[i:i+4]) for i in range(8))
    return rates, "CONTRADICTED" if persistent else "SUPPORTED"


def inspect_reads(row, archived, result, policy, calls, size):
    require(result["calls"] <= calls and result["body_bytes"] <= size, "Budget exceeded")
    values, stamps = row["values"].copy(), row["stamps"].copy()
    for read in result.get("requests", []):
        # The lab archive is complete. Reconstruct only the evidence the
        # method actually obtained. Never expose other offsets to selection.
        if not read["accepted"]:
            continue
        left = (read["start"] - row["start"]) / 5
        right = (read["end"] - row["start"]) / 5
        require(0 <= left <= right <= 10 and left.is_integer() and right.is_integer(),
                "Lookup outside the window")
        require(left == right or policy in ("full", "selective_batch"), "Unexpected range lookup")
        if policy == "selective_batch":
            require(all(values[i] is None for i in range(int(left), int(right) + 1)),
                    "Batch crossed an existing observation")
        slots = [i for i in range(int(left), int(right) + 1)
                 if values[i] is None and archived["stamps"][i] >= 0]
        require(len(slots) == read["accepted"], "Mismatch in accepted evidence")
        for i in slots:
            values[i] = archived["values"][i]
            stamps[i] = archived["stamps"][i]
    warranted = certificate(values, stamps)
    result["independent_check"] = warranted
    result["unjustified"] = result["status"] not in ("UNCERTAIN", warranted)


def conventional(windows):
    """Check the raw-coverage baseline on recorded inputs with promtool 3.5."""
    rules = [
        dict(alert="Breach", expr="observed_rate > 5", **{"for": "15s"}),
        dict(alert="Incomplete", expr="count_over_time(observed_rate[51s]) < 8"),
        dict(alert="RawIncomplete", expr="count_over_time(raw_time[51s]) < 8"),
        dict(alert="Stale", expr="time() - max_over_time(raw_time[51s]) > 7"),
    ]
    checks = {("Breach", t): [] for t in range(0, 51, 5)}
    checks.update({(rule["alert"], 50): [] for rule in rules[1:]})
    inputs, output = [], {}
    for name, row in windows.items():
        label = dict(exp_labels=dict(case=name))
        for metric, key in (("observed_rate", "values"), ("raw_time", "stamps")):
            series = metric + '{case="' + name + '"}'
            values = " ".join("stale" if v is None else str(v) for v in row[key])
            inputs.append(dict(series=series, values=values))
        consecutive = 0
        fired = False
        for i, v in enumerate(row["values"]):
            consecutive = consecutive + 1 if v is not None and v > 5 else 0
            if consecutive >= 4:
                checks[("Breach", 5 * i)].append(label)
                fired = True
        raw = [s for s in row["stamps"] if s is not None]
        guards = dict(Incomplete=sum(v is not None for v in row["values"]) < 8,
                      RawIncomplete=len(raw) < 8, Stale=50 - max(raw) > 7)
        for key, active in guards.items():
            if active:
                checks[(key, 50)].append(label)
        output[name] = "CONTRADICTED" if fired else "UNCERTAIN" if any(guards.values()) else "SUPPORTED"
    test = dict(interval="5s", input_series=inputs, alert_rule_test=[
        dict(eval_time=f"{t}s", alertname=alert, exp_alerts=labels)
        for (alert, t), labels in checks.items()])
    with tempfile.TemporaryDirectory() as temp:
        files = {"rules.yml": dict(groups=[dict(name="lab", interval="5s", rules=rules)]),
                 "test.yml": dict(rule_files=["rules.yml"], evaluation_interval="5s", tests=[test])}
        for filename, data in files.items():
            (Path(temp) / filename).write_text(json.dumps(data), encoding="utf8")
        subprocess.run(["docker", "run", "--rm", "--pull", "never", "--network", "none",
                        "--entrypoint", "/bin/promtool", "-v", f"{temp}:/suite:ro",
                        "-w", "/suite", "prom/prometheus:v3.5.0", "test", "rules", "test.yml"],
                       timeout=60, check=True)
    return output


def collect(folder, project):
    plan = json.loads((folder / "plan.json").read_text(encoding="utf8"))
    scenarios = FRESH_PLAN if plan.get("variants") == ["selective_batch", "single_span"] else PLAN
    require(plan["spec"] == CHECK.to_dict() and plan["budgets"] == [list(b) for b in BUDGETS]
            and plan["scenarios"] == [list(s) for s in scenarios], "Plan changed")
    for service in ("archive", "primary"):
        require(plan[service] == endpoint(project, service, 9090), "Stack changed since capture")
    require(plan["archive"] != plan["primary"], "A distinct archive is required")
    windows = read_rows(folder / "windows.jsonl")
    log = [json.loads(line) for line in (folder / "ledger.jsonl").read_text(encoding="utf8").splitlines()]
    require(list(windows) == [name for name, _, _ in scenarios], "Unexpected or incomplete windows")
    expected = sum(9 if rise is not None and t >= rise else 2
                   for _, rise, _ in scenarios for t in range(-10, 50))
    require(len(log) == expected and all(a <= b and status == 200 for a, b, status in log)
            and all(a[1] <= b[0] for a, b in itertools.pairwise(log)), "Invalid client ledger")
    refs, audit, cases = {}, {}, {}
    for n, (name, _, skip) in enumerate(scenarios):
        row = windows[name]
        start = row["start"]
        require(row["spec"] == plan["spec"] and start == plan["begin"] + 60 * n + 10,
                "Window does not match the planned scope or time")
        primary = observations(plan["primary"], start, "reader")
        mirror = observations(plan["archive"], start, "reader")
        witness = observations(plan["archive"], start, "witness")
        require(primary == mirror, "Archived primary telemetry differs from source")
        require(witness["stamps"] != primary["stamps"], "No distinct scrape timing")
        for i in range(11):
            if i in skip:
                require(all(row[k][i] is None for k in ("values", "stamps", "reads")),
                        "Unexpected observation in planned gap")
            else:
                require(all(row[k][i] == primary[k][i] for k in ("values", "stamps")),
                        "Original live observations do not match archive")
                require(0 <= row["reads"][i] - start - 5 * i < 5, "Late live collection")
        rates, ledger = ledger_reference(log, start)
        complete, telemetry = full_reference(primary), full_reference(witness)
        refs[name] = dict(id=name, telemetry=telemetry, ledger=ledger,
                          recoverable=complete == telemetry and complete != "UNCERTAIN")
        cases[name] = prepare(row)
        audit[name] = dict(archived=mirror, witness=witness, client_rates=rates,
                           primary_status=complete, telemetry=telemetry, ledger=ledger,
                           initial=cases[name][1]["status"], trace=cases[name][1]["grid"]["trace"])
    validate_refs(refs, cases)
    return plan, windows, refs, cases, audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--project", required=True)
    args = parser.parse_args()
    plan, windows, refs, cases, audit = collect(args.folder, args.project)
    baseline = conventional(windows)
    report = dict(purpose=plan["purpose"], references=refs, audit=audit, comparisons=[])
    for calls, size in BUDGETS:
        results = {}
        for n, (name, case) in enumerate(cases.items()):
            results[name] = run_case(case, plan["archive"], calls, size, n)
            if results[name]:
                results[name]["prometheus_guarded"] = dict(
                    status=baseline[name], calls=0, body_bytes=0, stop="NO_LOOKUP")
            for method, result in results[name].items():
                inspect_reads(windows[name], audit[name]["archived"], result, method, calls, size)
        summary = summarize(results, refs)
        for method, totals in summary.items():
            totals["unjustified"] = sum(r[method]["unjustified"] for r in results.values() if r)
        report["comparisons"].append(dict(max_calls=calls, max_bytes=size, summary=summary, cases=results))
        print("Per-window limits", calls, size)
        for method, totals in summary.items():
            print(method, {k: totals[k] for k in ("matches", "eligible", "unjustified", "calls", "body_bytes")})
    with (args.folder / "audit.json").open("x", encoding="utf8") as output:
        json.dump(report, output, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
