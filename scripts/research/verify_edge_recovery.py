"""Verify an isolated cache run. Keep all windows paired by deployment and minute."""

import argparse
import json
from pathlib import Path

from capture_edge_recovery import ARMS, LIMITS, ROUNDS, addresses, spec_for
from compare_recovery import prepare, read_rows
from verify_recovery_check import certificate, full_reference, require

from driftwatch.runtime.archive import Archive
from driftwatch.runtime.promql import build_query, freshness_query
from driftwatch.runtime.recovery import recover


def complete(url, start, spec):
    source = Archive(url, max_calls=2, max_bytes=2**20)
    v, s = source.pair((build_query(spec), freshness_query(spec)), start, start + 50, 5)
    grid = list(range(start, start + 51, 5))
    require(sorted(v) == sorted(s) == grid, "Incomplete reference")
    return dict(values=[v[t] for t in grid], stamps=[s[t] - start for t in grid])


def verify_ledgers(folder, plan):
    records = read_rows(folder / "edge.jsonl")
    available = {key for key in records if key.startswith(plan["run"] + "-")}
    by_arm = {}
    for arm in ARMS:
        client = read_rows(folder / f"{arm}.jsonl")
        expected = {f"{plan['run']}-{n}-{arm}-{j}" for n, (_, r, _, _) in enumerate(ROUNDS)
                    for j in range(60 * (4 if arm == "cached" else r))}
        require(client.keys() == expected and expected <= available, "Request ID mismatch")
        available -= expected
        events = []
        for key, c in client.items():
            edge = records[key]
            require(c["status"] == edge["status"] == 200 and edge["arm"] == arm,
                    "Mismatched response or arm")
            require(c["cache"] in (("MISS", "HIT") if arm == "cached" else ("BYPASS",)),
                    "Unexpected cache state")
            require(c["start"] <= c["end"] and abs(edge["time"] - c["end"]) < 1, "Clock mismatch")
            origin = c["cache"] != "HIT"
            require(origin == (edge["upstream"] == "200"), "Cache header and upstream disagree")
            if origin:
                events.append(c["end"])
        by_arm[arm] = events
    require(not available, "Extra server activity in this run")
    return by_arm


def compare(row, case, url, strategy, calls, size, original):
    spec, frozen, _ = case
    if strategy == "v3" or "_snapshot" not in frozen:
        return dict(status=frozen["status"], calls=0, body_bytes=0, stop="NO_LOOKUP",
                    warranted=certificate(row["values"], row["stamps"], 2))
    result = recover(spec, frozen, Archive(url, max_calls=calls, max_bytes=size),
                     strategy, exact_mirror=True)
    require(result["calls"] <= calls and result["body_bytes"] <= size, "Budget overrun")
    values, stamps = row["values"].copy(), row["stamps"].copy()
    for t, v, s in result["recovered"]:
        offset = t - row["start"]
        require(offset % 5 == 0 and 0 <= offset <= 50, "Off-grid recovery")
        i = int(offset / 5)
        require(values[i] is None and v == original["values"][i]
                and s - row["start"] == original["stamps"][i], "Unjustified replacement")
        require(any(q["start"] <= t <= q["end"] and q["accepted"] for q in result["requests"]),
                "Recovered point outside requested range")
        values[i], stamps[i] = v, s - row["start"]
    result["warranted"] = certificate(values, stamps, 2)
    return result


def verify(folder, urls):
    plan = json.loads((folder / "plan.json").read_text(encoding="utf8"))
    require(plan["urls"] == {k: v for k, v in urls.items() if k != "empty"}, "Different stack")
    require(plan["rounds"] == [list(r) for r in ROUNDS] and plan["limits"] == [list(b) for b in LIMITS],
            "Plan mismatch")
    rows = read_rows(folder / "windows.jsonl")
    require(list(rows) == [f"{name}-{arm}" for name, *_ in ROUNDS for arm in ARMS], "Missing cases")
    events = verify_ledgers(folder, plan)
    audit = {}
    for n, (name, _, _, gaps) in enumerate(ROUNDS):
        for arm in ARMS:
            key = f"{name}-{arm}"
            row = rows[key]
            start = plan["begin"] + 60 * n + 10
            spec = spec_for(arm)
            require(row["start"] == start and row["spec"] == spec.to_dict(), "Window or check mismatch")
            primary = complete(urls["primary"], start, spec)
            require(primary == complete(urls["archive"], start, spec), "Archive does not mirror the source")
            witness = complete(urls["archive"], start, spec_for(arm, "witness"))
            require(witness["stamps"] != primary["stamps"], "No independent scrape")
            for i in range(11):
                if i in gaps:
                    require(all(row[k][i] is None for k in ("reads", "values", "stamps")), "Unexpected read")
                else:
                    require(all(row[k][i] == primary[k][i] for k in primary), "Observed data changed")
                    require(0 <= row["reads"][i] - start - 5 * i < 5, "Late observation")
            rates = [sum(t - 10 < end <= t for end in events[arm]) / 10 for t in range(start, start + 51, 5)]
            ledger = "CONTRADICTED" if any(min(rates[j:j+4]) > 2 for j in range(8)) else "SUPPORTED"
            audit[key] = dict(round=name, arm=arm, primary=primary, witness=witness, rates=rates,
                              original_status=full_reference(primary, 2),
                              telemetry=full_reference(witness, 2), ledger=ledger)

    cases = {k: prepare(row) for k, row in rows.items()}
    comparisons = []
    for target, budgets in (("archive", LIMITS), ("empty", [(6, 16384)])):
        for calls, size in budgets:
            results = {}
            for n, (key, row) in enumerate(rows.items()):
                methods = plan["policies"]
                k = n % len(methods)
                results[key] = {}
                for method in methods[k:] + methods[:k]:
                    r = compare(row, cases[key], urls[target], method, calls, size, audit[key]["primary"])
                    r["match"] = r["status"] != "UNCERTAIN" and r["status"] == audit[key]["telemetry"]
                    r["unsupported"] = r["status"] not in ("UNCERTAIN", r["warranted"])
                    results[key][method] = r
            print(target, calls, size)
            summary = {}
            for method in plan["policies"]:
                entries = [d[method] for d in results.values()]
                summary[method] = {k: sum(e[k] for e in entries)
                                   for k in ("match", "calls", "body_bytes", "unsupported")}
                summary[method]["wrong"] = sum(e["status"] != "UNCERTAIN" and not e["match"] for e in entries)
                print(method, *summary[method].values())
            comparisons.append(dict(target=target, max_calls=calls, max_bytes=size,
                                    summary=summary, cases=results))
    return dict(purpose=plan["purpose"], run=plan["run"], references=audit,
                origin_events={k: len(v) for k, v in events.items()}, comparisons=comparisons)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--project", required=True)
    args = parser.parse_args()
    report = verify(args.folder, addresses(args.project, include_empty=True))
    with (args.folder / "audit.json").open("x", encoding="utf8") as out:
        json.dump(report, out, allow_nan=False, indent=2)
