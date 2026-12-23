"""Validate the access ledger, compare paired workloads and replay captured telemetry offline."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from driftwatch.runtime.acs import AssumptionCheckSpec  # noqa: E402
from driftwatch.runtime.comparison import Observation, compare_reduction  # noqa: E402
from driftwatch.runtime.evaluator import evaluate  # noqa: E402
from driftwatch.runtime.promql import build_query, freshness_query, scope_match  # noqa: E402


class Recording:
    def __init__(self, trace):
        self.trace = trace
        self.spec = AssumptionCheckSpec.from_dict(trace["spec"])

    def describe(self):
        return "cache-pilot:recorded-prometheus"

    def series_exists(self, match, start, end):
        if match != scope_match(self.spec):
            raise ValueError("Mismatched selector")
        return self.trace["exists"]

    def query_range(self, query, start, end, step):
        if end != self.trace["end"] or start != end - 40 or step != 5:
            raise ValueError("Mismatched window")
        return self.trace[{build_query(self.spec): "values", freshness_query(self.spec): "times"}[query]]


def fingerprint(rows, field):
    return sha256(json.dumps([r[field] for r in rows]).encode()).hexdigest()


def read(folder, name):
    with (folder / name).open(encoding="utf8") as f:
        return [json.loads(line) for line in f]


def compare(rows, kind):
    arms = []
    totals, latencies, order = {}, {}, Counter()
    for arm in ("bypass", "cached"):
        segment = [r for r in rows if r["arm"] == arm and r["kind"] == kind]
        totals[arm] = sum(r["origin"] for r in segment)
        latencies[arm] = round(median(r["elapsed_ms"] for r in segment), 3)
        blocks = []
        for block in range(10):
            part = [r for r in segment if r["block"] == block]
            if [r["index"] for r in part] != list(range(20)):
                raise ValueError("Incomplete paired block")
            if len({r["key"] for r in part}) != (1 if kind == "repeated" else 20):
                raise ValueError("Workload does not match declared key reuse")
            blocks.append(Observation(str(block), fingerprint(part, "key"), len(part),
                                      sum(r["origin"] for r in part), fingerprint(part, "content")))
        arms.append(blocks)
    for block in range(10):
        order[next(r["arm"] for r in rows if r["kind"] == kind and r["block"] == block)] += 1
    if order != {"bypass": 5, "cached": 5}:
        raise ValueError("Arm order is unbalanced")
    opts = dict(expected_blocks=10, minimum_reduction=.5)
    return dict(result=compare_reduction(*arms, **opts),
                incomplete_control=compare_reduction(arms[0], arms[1][:-1], **opts),
                origin_calls=totals, median_client_ms=latencies, first_arm=order)


def check_trace(rows, rep, case, trace):
    source = Recording(trace)
    at = trace["end"]
    arm = source.spec.scope["arm"]
    reference = "UNCERTAIN"
    if case in ("bypass", "cached"):
        if arm != case:
            raise ValueError("Wrong arm")
        part = [r for r in rows if r["kind"] == "telemetry" and r["block"] == rep and r["arm"] == arm]
        if len(part) != 110:
            raise ValueError("Incomplete traffic")
        windows = [sum(r["origin"] for r in part if end - 10 < r["sent"] <= end) / 10
                   for end in range(at - 40, at + 1, 5)]
        if all(rate > 1 for rate in windows):
            reference = "CONTRADICTED"
        elif all(rate <= 1 for rate in windows):
            reference = "SUPPORTED"
        else:
            raise ValueError("Variable load requires separate truth adjudication")
    elif case == "missing":
        if source.spec.scope["environment"] != "absent":
            raise ValueError("Missing-environment control missing")
    elif not trace["times"] or at - max(v for _, v in trace["times"]) <= 8:
        raise ValueError("No verified interruption")
    result = dict(repetition=rep, case=case, reference=reference)
    for legacy in (True, False):
        verdict = evaluate(source.spec, source, at, legacy_v1=legacy)
        result["v1" if legacy else "v2"] = dict(status=verdict.status.value, reason=verdict.reason.value,
                                              coverage=verdict.coverage, seconds=verdict.longest_violation_seconds)
    return result


def score(folder):
    rows, logs = read(folder, "client.jsonl"), read(folder, "server.jsonl")
    by_id = {r["id"]: r for r in logs}
    if (len(rows) != 1460 or len(rows) != len(logs) or len(by_id) != len(rows)
            or {r["id"] for r in rows} != set(by_id)):
        raise ValueError("Incomplete or duplicate request IDs")
    for row in rows:
        server = by_id[row["id"]]
        if server["status"] != 200 or row["status"] != 200 or server["arm"] != row["arm"]:
            raise ValueError("Invalid response or arm")
        if server["upstream"] not in ("", "-", "200"):
            raise ValueError("Unexpected upstream response")
        row["origin"] = int(server["upstream"] == "200")
        if row["cache"] not in ("BYPASS", "MISS", "HIT") or row["origin"] != (row["cache"] != "HIT"):
            raise ValueError("Disagreement between upstream ledger and client cache status")
        if (row["arm"] == "bypass") != (row["cache"] == "BYPASS"):
            raise ValueError("Wrong cache treatment")
    runs = json.loads((folder / "traces.json").read_text(encoding="utf8"))
    if [run["rep"] for run in runs] != [0, 1, 2]:
        raise ValueError("Missing telemetry trial")
    results = [check_trace(rows, run["rep"], case, trace) for run in runs for case, trace in
               zip(("bypass", "cached", "missing", "interruption"), run["snapshots"], strict=True)]
    return dict(paired={kind: compare(rows, kind) for kind in ("repeated", "unique")},
                verified_requests=len(rows), telemetry=results,
                correct={v: sum(r[v]["status"] == r["reference"] for r in results) for v in ("v1", "v2")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    result = score(args.folder)
    if args.save:
        with (args.folder / "summary.json").open("x", encoding="utf8") as f:
            json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))
