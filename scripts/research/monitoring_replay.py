"""Record or replay one window per lab run. Verify conventional alerts with promtool."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "docs/research/validation3"
sys.path.insert(0, str(ROOT / "src"))

from driftwatch.runtime.acs import AssumptionCheckSpec  # noqa: E402
from driftwatch.runtime.evaluator import evaluate  # noqa: E402
from driftwatch.runtime.prometheus import PrometheusSource  # noqa: E402
from driftwatch.runtime.promql import build_query, freshness_query, scope_match  # noqa: E402

GRID = range(0, 601, 15)
IMAGE = "prom/prometheus:v3.5.0"
RULES = {
    "groups": [
        {
            "name": "decision",
            "interval": "15s",
            "rules": [
                {"alert": "OverBudget", "expr": "budget_fraction > 1", "for": "120s"},
                {"alert": "Incomplete", "expr": "count_over_time(budget_fraction[601s]) < 33"},
                {"alert": "Stale", "expr": "time() - max_over_time(scraped_at[601s]) > 60"},
            ],
        }
    ]
}


def read(path):
    with path.open(encoding="utf8") as f:
        for line in f:
            yield json.loads(line)


def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def originals():
    folder = ROOT / "results/main"
    specs = {
        r["assumption_id"]: r["state"]["spec"]
        for r in read(folder / "interpretations.jsonl")
        if r["method"] == "template"
    }
    runs = {}
    for r in read(folder / "results.jsonl"):
        if r["method"] != "template":
            continue
        raw = specs[r["assumption_id"]]
        key = r["run_id"]
        if key.startswith("tp-") and raw["scope"]["service"] != "front-end":
            continue
        spec = dict(
            raw,
            interpretation_notes="",
            spec_id="lab",
            assumption_id="lab",
            assumption_text="Service upper bound",
            lookback_seconds=600,
        )
        start, end = int(r["window_start"]), int(r["window_end"])
        if (
            end - start != 600
            or build_query(AssumptionCheckSpec.from_dict(spec)) != r["detail"]["query"]
        ):
            raise ValueError("Inconsistent original window or query")
        record = dict(
            id=key,
            start=start,
            spec=spec,
            reference=r["truth"]["warranted_status"],
            original="Sock Shop",
            scenario=r["scenario_id"],
        )
        if runs.setdefault(key, record) != record:
            raise ValueError(f"Conflicting source labels in {key}")
    if len(runs) != 63 or set(Counter(r["scenario"] for r in runs.values()).values()) != {3}:
        raise ValueError("Expected three runs per scenario")
    return [runs[k] for k in sorted(runs)]


def capture(url):
    source = PrometheusSource(url)
    runs = originals()
    for r in runs:
        start = r["start"]
        spec = AssumptionCheckSpec.from_dict(r["spec"])
        for field, query in (("values", build_query(spec)), ("stamps", freshness_query(spec))):
            points = source.query_range(query, start, start + 600, 15)
            by_time = {
                t - start: v - start if field == "stamps" else v
                for t, v in points
                if math.isfinite(v)
            }
            if not by_time or not by_time.keys() <= set(GRID):
                raise ValueError(f"Missing or misaligned trace {r['id']} {field}")
            r[field] = [by_time.get(t) for t in GRID]
    return runs


def controls():
    rows = []
    for family, service, metric, bound, unit in [
        ("memory", "indexer", "heap_used_percent", 80, "percent"),
        ("connections", "database", "active_connections", 100, "connections"),
    ]:
        for form in "AB":
            key = f"{family}-{form}"
            spec = AssumptionCheckSpec(
                spec_id=key,
                assumption_id=key,
                assumption_text="Capacity budget",
                metric=metric,
                aggregation="GAUGE_MAX",
                comparator="<=",
                threshold=bound,
                unit=unit,
                scope={"env": "prod", "service": service},
                lookback_seconds=600,
            )
            values, stamps = [], []
            for i, t in enumerate(GRID):
                jitter = (i * 13 + 7) % 7 - 3
                if key == "memory-A":
                    value = round(57 + 1.02 * i + jitter * 0.35, 2)
                    truth = "CONTRADICTED"
                elif key == "connections-B":
                    value = (118 if 13 <= i <= 17 else 68 + i // 3) + jitter
                    truth = "SUPPORTED"
                else:
                    value = (bound - 14 + jitter) if not (13 <= i <= 24) else None
                    truth = "UNCERTAIN"
                values.append(value)
                stamps.append(t if value is not None else None)
            rows.append(
                dict(
                    id=key,
                    scenario=key,
                    original="Simulated",
                    start=0,
                    spec=spec.to_dict(),
                    values=values,
                    stamps=stamps,
                    reference=truth,
                )
            )
    return rows


class Replay:
    def __init__(self, row):
        self.r = row
        self.spec = AssumptionCheckSpec.from_dict(row["spec"])

    def describe(self):
        return "study:" + self.r["id"]

    def series_exists(self, match, start, end):
        return match == scope_match(self.spec) and any(x is not None for x in self.r["stamps"])

    def query_range(self, query, start, end, step):
        if (start, end, step) != (self.r["start"], self.r["start"] + 600, 15):
            raise ValueError("Wrong window")
        field = {build_query(self.spec): "values", freshness_query(self.spec): "stamps"}[query]
        return [
            (start + t, v + start if field == "stamps" else v)
            for t, v in zip(GRID, self.r[field], strict=True)
            if v is not None
        ]


def evaluate_row(r):
    replay = Replay(r)
    result = evaluate(replay.spec, replay, r["start"] + 600)
    if result.reason.value == "QUERY_FAILED":
        raise ValueError(result.detail)
    # Expected alert timeline, verified against the Prometheus engine at every step.
    fired = []
    above = 0
    for t, x in zip(GRID, r["values"], strict=True):
        above = above + 1 if x is not None and x > replay.spec.threshold else 0
        if above >= 9:
            fired.append(t)
    n = sum(x is not None for x in r["values"])
    age = 600 - max(t for t in r["stamps"] if t is not None)
    basic = "CONTRADICTED" if fired else "SUPPORTED"
    guarded = "UNCERTAIN" if not fired and (age > 60 or n < 33) else basic
    return dict(
        id=r["id"],
        reference=r["reference"],
        basic=basic,
        guarded=guarded,
        driftwatch=result.status.value,
        reason=result.reason.value,
        samples=n,
        age=round(age, 6),
        coverage=result.coverage,
        longest=result.longest_violation_seconds,
        fired=fired,
    )


def suite_data(rows, results, raw_check=False):
    # Prometheus accepts JSON as YAML. A stale marker stops range lookback across holes.
    inputs = []
    for r in rows:
        for name, points in (("budget_fraction", r["values"]), ("scraped_at", r["stamps"])):
            scale = r["spec"]["threshold"] if name == "budget_fraction" else 1
            inputs.append(
                dict(
                    series=name + '{case="' + r["id"] + '"}',
                    values=" ".join("stale" if v is None else str(v / scale) for v in points),
                )
            )
    checks = []
    for t in GRID:
        checks.append(
            dict(
                eval_time=f"{t}s",
                alertname="OverBudget",
                exp_alerts=[{"exp_labels": {"case": r["id"]}} for r in results if t in r["fired"]],
            )
        )
    for name, key, test in [
        ("Incomplete", "samples", lambda n: n < 33),
        ("Stale", "age", lambda age: age > 60),
    ]:
        checks.append(
            dict(
                eval_time="600s",
                alertname=name,
                exp_alerts=[{"exp_labels": {"case": r["id"]}} for r in results if test(r[key])],
            )
        )
    rules = json.loads(json.dumps(RULES))
    if raw_check:
        rules["groups"][0]["rules"].append(
            {"alert": "RawIncomplete", "expr": "count_over_time(scraped_at[601s]) < 33"}
        )
        checks.append(
            dict(
                eval_time="600s",
                alertname="RawIncomplete",
                exp_alerts=[{"exp_labels": {"case": r["id"]}} for r in rows if raw_count(r) < 33],
            )
        )
    suite = dict(
        rule_files=["rules.yml"],
        evaluation_interval="15s",
        tests=[dict(interval="15s", input_series=inputs, alert_rule_test=checks)],
    )
    return rules, suite


def raw_count(row):
    return sum(s is not None for s in row["stamps"])


def receipt(rules, suite, count):
    return dict(
        image=IMAGE,
        suite_sha256=fingerprint(suite),
        rules_sha256=fingerprint(rules),
        cases=count,
        timeline_checks=count * len(GRID),
        end_checks=count * (len(rules["groups"][0]["rules"]) - 1),
    )


def promtool(rows, results, raw_check=False):
    rules, suite = suite_data(rows, results, raw_check)
    with tempfile.TemporaryDirectory() as temp:
        for filename, content in (("rules.yml", rules), ("test.yml", suite)):
            (Path(temp) / filename).write_text(json.dumps(content), encoding="utf8")
        subprocess.run(
            [
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "--entrypoint",
                "/bin/promtool",
                "-v",
                f"{temp}:/suite:ro",
                "-w",
                "/suite",
                IMAGE,
                "test",
                "rules",
                "test.yml",
            ],
            check=True,
            timeout=120,
        )
    return receipt(rules, suite, len(rows))


def sensitivity(rows, results):
    changes = []
    adjusted = []
    for row, verdict in zip(rows, results, strict=True):
        new = verdict["guarded"]
        if new == "SUPPORTED" and raw_count(row) < 33:
            new = "UNCERTAIN"
            changes.append(
                dict(
                    id=row["id"],
                    raw=raw_count(row),
                    derived=verdict["samples"],
                    previous=verdict["guarded"],
                    updated=new,
                )
            )
        if row["original"] == "Sock Shop":
            adjusted.append(dict(verdict, guarded=new))
    rules, suite = suite_data(rows, results, True)
    summary = summarize(adjusted)
    return dict(
        design="Post-hoc raw timestamp coverage alert",
        changes=changes,
        n=summary["n"],
        outcomes=summary["guarded"],
        rules=rules,
        verification=receipt(rules, suite, len(rows)),
    )


def summarize(results):
    use = [r for r in results if r["reference"] != "AMBIGUOUS"]
    out = dict(n=len(use), ambiguous=len(results) - len(use))
    for method in ("basic", "guarded", "driftwatch"):
        out[method] = dict(
            correct=sum(r[method] == r["reference"] for r in use),
            abstained=sum(r[method] == "UNCERTAIN" for r in use),
            wrong_decisive=sum(
                r[method] != r["reference"] and r[method] != "UNCERTAIN" for r in use
            ),
            disagreements=[r["id"] for r in use if r[method] != r["reference"]],
        )
    return out


def report(rows):
    if [
        dict((k, v) for k, v in r.items() if k not in ("values", "stamps")) for r in rows
    ] != originals():
        raise ValueError("Source run identity or reference changed")
    cases = rows + controls()
    results = [evaluate_row(r) for r in cases]
    lab = results[: len(rows)]
    return dict(
        input_sha256=fingerprint(cases),
        overall=summarize(lab),
        families={
            k: summarize([r for r in lab if r["id"].startswith(k)]) for k in ("er", "lt", "tp")
        },
        simulation=summarize(results[len(rows) :]),
        cases=results,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", help="Read from a disposable Prometheus copy")
    parser.add_argument("--promtool", action="store_true")
    parser.add_argument("--folder", type=Path, default=BASE)
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    path = args.folder / "windows.jsonl"
    if args.capture:
        if path.exists():
            parser.error("Select an empty output folder for capture")
        rows = capture(args.capture)
        with path.open("x", encoding="utf8") as f:
            for r in rows:
                print(json.dumps(r, allow_nan=False), file=f)
    rows = list(read(path))
    result = report(rows)
    extra = sensitivity(rows + controls(), result["cases"])
    if args.promtool:
        verification = promtool(rows + controls(), result["cases"])
        if promtool(rows + controls(), result["cases"], True) != extra["verification"]:
            raise ValueError("Supplementary alert comparison did not reproduce")
        for name, data in [
            ("promtool.json", verification),
            ("replay.json", result),
            ("rules.yml", RULES),
            ("sensitivity.json", extra),
        ]:
            dest = args.folder / name
            if dest.exists():
                if json.loads(dest.read_text()) != data:
                    raise ValueError("Reproduction mismatch: " + name)
            else:
                with dest.open("x", encoding="utf8") as f:
                    json.dump(data, f, indent=2)
    elif (
        json.loads((args.folder / "replay.json").read_text()) != result
        or json.loads((args.folder / "sensitivity.json").read_text()) != extra
    ):
        raise ValueError("Replay differs from recorded results")
    print(json.dumps(result["overall"], indent=2))


if __name__ == "__main__":
    main()
