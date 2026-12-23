"""Reproduce the paired one-range comparison on isolated Prometheus and sparse replay."""

import argparse
import hashlib
import json
import random
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from driftwatch.runtime.archive import Archive
from driftwatch.runtime.promql import build_query, freshness_query
from driftwatch.runtime.recovery import recover
from driftwatch.runtime.timed_range import timed_recover
from scripts.research.adaptive_v2 import run_v2
from scripts.research.compare_recovery import ROOT, prepare
from scripts.research.range_lab import fixture
from scripts.research.recovery_inference import check_evidence, require
from scripts.research.timed_capture import arrivals

BASE = ROOT / "docs/research/timed-range"
FROZEN = ROOT / "docs/research/frozen-review-20261220"
sys.path.insert(0, str(FROZEN))
import prometheus_check as prom  # noqa: E402
import review  # noqa: E402

CAPS = (512, 1024, 4096, 16384)
METHODS = ("timed_range", "adaptive_v2", "selective_batch", "span", "full")
UNKNOWN = "UNCERTAIN"


def measured(path):
    import_data = json.loads(path.read_text())
    rng = random.Random(20261223)
    schedule = {(q, i): n for q, i, n in arrivals()}
    ledger = import_data["ledger"]
    require(len(ledger) == 372, "Missing database events")
    for q in range(12):
        depth = 0
        values, stamps = [], []
        for i in range(31):
            queue, slot, n, done, observed, stamp = ledger[i*12+q]
            require((queue, slot, n) == (q, i, schedule[q, i]), "Unexpected arrival")
            depth += n
            require(done == min(depth, 6) and observed == depth-done, "Ledger mismatch")
            require(5*i-1 < stamp <= 5*i, "Missed poll")
            depth -= done
            if i:
                values.append(observed)
                stamps.append(stamp)
        stamps = [round(t-stamps[0], 3) for t in stamps]
        require(all(i*5-1 < t <= i*5 for i, t in enumerate(stamps)), "Clock alignment")
        masks = {"scattered": sorted(rng.sample(range(30), 7)), "block": list(range(4+q, 11+q)),
                 "periodic": list(range(3, 28, 4))}
        for mask, gaps in masks.items():
            row, _ = fixture("C"*30, "C"*30, 5, .9)
            row["spec"].update(threshold=6, assumption_text="At most one batch pending")
            row["id"] = f"db-{q:02d}-{mask}"
            yield "postgres", row, dict(values=values, stamps=stamps), gaps


def constructed():
    rng = random.Random(23012026)
    for i in range(240):
        n, width = rng.choice([21, 31, 61, 121]), rng.randint(3, 8)
        row, _ = fixture("C"*n, "C"*n, width, rng.choice([.75, .85, .95]))
        row["id"] = f"new-{i:03d}"
        vals = [rng.uniform(.1, .9) for _ in range(n)]
        for _ in range(rng.randint(0, 4)):
            first = rng.randrange(n-width)
            for j in range(first, min(n, first+rng.randint(1, width+3))):
                vals[j] = rng.uniform(1.1, 1.9)
        count = rng.randint(n//6, n//3)
        start = rng.randrange(n-count+1)
        gaps = sorted(rng.sample(range(n), count)) if i % 2 else list(range(start, start+count))
        stamps = [0]+[round(j*5-rng.uniform(0, 1), 3) for j in range(1, n)]
        yield "generated", row, dict(values=[round(v, 5) for v in vals], stamps=stamps), gaps


def inputs(capture):
    yield from measured(capture)
    yield from constructed()
    for row, full, _, gaps, *_ in review.windows():
        yield "development", row, full, gaps


def metrics(cases):
    lines = ["# TYPE load gauge"]
    for _, row, full, _ in cases:
        for value, stamp in zip(full["values"], full["stamps"], strict=True):
            lines.append(f'load{{env="test",service="{row["id"]}"}} {value} {row["start"]+stamp:.3f}')
    return ("\n".join(lines)+"\n# EOF\n").encode()


def reference(row, full, url):
    row["spec"]["scope"]["service"] = row["id"]
    before = dict(row, **full)
    spec = prepare(before)[0]
    start = row["start"]
    grid = [start+spec.step_seconds*i for i in range(len(full["values"]))]
    client = Archive(url, max_calls=2, max_bytes=1048576)
    v, t = client.pair((build_query(spec), freshness_query(spec)), start, grid[-1], spec.step_seconds)
    require(set(v) == set(t) == set(grid), "Incomplete import")
    actual = dict(values=[v[k] for k in grid], stamps=[t[k]-start for k in grid])
    require(actual["values"] == full["values"], "Gauge mismatch")
    require(all(abs(x-y) < .002 for x, y in zip(full["stamps"], actual["stamps"], strict=True)),
            "Scrape import drift")
    label = check_evidence(dict(row, **actual), {"calls": 0})
    require(label == check_evidence(before, {"calls": 0}), "Import changed reference")
    require(label == prepare(dict(row, **actual))[1]["status"], "Reference mismatch")
    return actual, label


def execute(case, url):
    group, row, full, gaps = case
    actual, truth = reference(row, full, url)
    for k in actual:
        row[k] = [None if j in gaps else v for j, v in enumerate(actual[k])]
    spec, frozen, _ = prepare(row)
    info = dict(group=group, row=row, archive=actual, truth=truth, live=frozen["status"])
    if truth == UNKNOWN or frozen["status"] != UNKNOWN:
        info["excluded"] = "uncertain reference" if truth == UNKNOWN else "already decided"
        return info, []
    require("_snapshot" in frozen, "Missing original evidence")
    sparse = {k: [None if j in gaps[::3] else v for j, v in enumerate(seq)]
              for k, seq in actual.items()}
    sources = [("prometheus", Archive)]
    if spec.step_seconds == 5:
        sources.append(("sparse-replay", review.responses(row, sparse, "compact")[0]))
    outcomes = []
    caps = CAPS + ((400, 640) if row["id"] == "qa-091" else ())
    for source, factory in sources:
        for cap in caps:
            methods = list(METHODS)
            random.Random(row["id"]+str(cap)).shuffle(methods)
            for method in methods:
                client = factory(url, max_calls=2, max_bytes=cap)
                if method == "timed_range":
                    result = timed_recover(spec, frozen, client)
                elif method == "adaptive_v2":
                    result = run_v2(row, client, exact_mirror=True)
                else:
                    result = recover(spec, frozen, client, method, exact_mirror=True)
                require(client.calls == result["calls"] <= 2 and client.bytes == result["body_bytes"]
                        <= cap, "Exceeded budget")
                require(result["stop"] not in ("INVALID_RESPONSE", "UNAVAILABLE", "HTTP_ERROR",
                                               "INCOMPLETE", "CONFLICT"), result["stop"])
                for t, value, raw in result["recovered"]:
                    j = int((t-row["start"])/spec.step_seconds)
                    archive = actual if source == "prometheus" else sparse
                    require(j in gaps and value == archive["values"][j]
                            and raw == row["start"]+archive["stamps"][j], "Recovered value mismatch")
                evidence = check_evidence(row, result)
                status = result["status"]
                outcomes.append(dict(group=group, window=row["id"], source=source, cap=cap,
                                     method=method, truth=truth, status=status, evidence=evidence,
                                     correct=int(status == truth == evidence),
                                     wrong=int(status not in (truth, UNKNOWN)),
                                     unsupported=int(status not in (evidence, UNKNOWN)),
                                     calls=result["calls"], body_bytes=result["body_bytes"],
                                     stop=result["stop"], ranges=json.dumps([
                                         [(q[k]-row["start"])/spec.step_seconds for k in ("start", "end")]
                                         for q in result["requests"]])))
    return info, outcomes


def summarize(records):
    groups = defaultdict(list)
    baseline = {}
    for r in records:
        key = r["group"], r["source"], r["cap"]
        groups[key+(r["method"],)].append(r)
        if r["method"] == "timed_range":
            baseline[key+(r["window"],)] = r
    for (group, source, cap, method), rows in sorted(groups.items()):
        paired = [(baseline[group, source, cap, r["window"]], r) for r in rows]
        same = [(a, b) for a, b in paired if a["correct"] and b["correct"]]
        yield dict(group=group, source=source, cap=cap, method=method, eligible=len(rows),
                   **{k: sum(r[k] for r in rows) for k in
                      ("correct", "wrong", "unsupported", "calls", "body_bytes")},
                   uncertain=sum(r["status"] == UNKNOWN for r in rows),
                   breach_total=sum(r["truth"] == "CONTRADICTED" for r in rows),
                   breaches=sum(r["truth"] == "CONTRADICTED" and r["correct"] for r in rows),
                   timed_wins=sum(a["correct"] > b["correct"] for a, b in paired),
                   timed_losses=sum(a["correct"] < b["correct"] for a, b in paired),
                   both=len(same), timed_shared_bytes=sum(a["body_bytes"] for a, _ in same),
                   method_shared_bytes=sum(b["body_bytes"] for _, b in same))


def run(out, capture):
    out.mkdir(parents=True, exist_ok=False)
    cases = list(inputs(capture))
    require(len(cases) == len({c[1]["id"] for c in cases}) == 372, "Incomplete workload")
    sources = [Path(__file__), capture, BASE/"protocol.md", FROZEN/"protocol.json",
               FROZEN/"prometheus_check.py", FROZEN/"review.py",
               *[ROOT/"src/driftwatch/runtime"/(n+".py") for n in
                 ("timed_range", "archive", "recovery", "acs", "promql", "evaluator", "gap_analysis")],
               *[ROOT/"scripts/research"/(n+".py") for n in
                 ("adaptive_v2", "timed_capture", "adaptive_recovery", "recovery_range",
                  "range_lab", "compare_recovery", "recovery_inference")]]

    def hashes():
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}

    frozen = hashes()
    records, manifest = [], []
    with patch.object(prom, "metrics", lambda: metrics(cases)), prom.server() as (image, url):
        with ThreadPoolExecutor(max_workers=6) as pool:
            for i, (detail, results) in enumerate(pool.map(lambda c: execute(c, url), cases)):
                manifest.append(detail)
                records.extend(results)
                if i % 30 == 0:
                    print(i+1, "windows processed", flush=True)
    require(hashes() == frozen, "Sources changed during run")
    review.write_csv(out/"attempts.csv", records)
    review.write_csv(out/"summary.csv", list(summarize(records)))
    (out/"inputs.json").write_text(json.dumps(manifest, separators=(",", ":")), encoding="utf8")
    receipt = dict(image=image, sources=frozen, cases=len(cases), attempts=len(records),
                   excluded=sum("excluded" in r for r in manifest))
    (out/"receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf8")
    print(len(records), "attempts,", receipt["excluded"], "excluded inputs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--capture", type=Path, default=BASE/"postgres.json")
    args = parser.parse_args()
    run(args.output, args.capture)
