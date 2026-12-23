"""Detection latency after fault onset (protocol-v13, claim C/iii).

For each item x run whose scenario truth is VIOLATED, the onset is the first second at
which the 10 s reading of the reference breaches the bound (from the load generator's
own records, independent of every method). Each spec-based method (and llm-promql) is
then re-assessed at onset + 30 s, + 60 s, ... up to the window end using only evidence
up to that time; the latency is the first time it returns CONTRADICTED, or censored.
llm-direct is excluded (one model call per assessment time).

Usage: python scripts/research/latency_analysis.py --items <items.jsonl> --results <dir>
       [--runs "testbed/runs/official/*"] [--step 30]
Requires the testbed Prometheus (it holds the evidence).
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from driftwatch.experiment.methods import ALL_METHODS, Case, Item, Template  # noqa: E402
from driftwatch.experiment.runner import Run, load_items, target_scopes  # noqa: E402
from driftwatch.experiment.truth import (  # noqa: E402
    rolling_quantile_violation,
    rolling_ratio_violation,
    rolling_violation,
)
from driftwatch.runtime.prometheus import PrometheusSource  # noqa: E402

METHODS = ("driftwatch", "driftwatch-no-fresh", "driftwatch-no-scope", "driftwatch-no-persist",
           "template", "llm-promql")
NOISE = ("go_", "process_", "nodejs_", "prometheus_", "scrape_", "net_conntrack", "promhttp", "up")


def onset_offset(run: Run, raw: dict, start: int, width: int) -> int | None:
    loads = run.in_scope_loads(raw["service"], raw["env"])
    threshold = float(raw["testbed_threshold"])
    family = raw.get("family")
    if family == "LATENCY":
        durations = [[d for n in loads for d in run.durations[n].get(start + i, [])] for i in range(width)]
        flags = rolling_quantile_violation(durations, 10, 0.95, threshold)
    else:
        counts = [sum(run.truth[n].get(start + i, 0.0) for n in loads) for i in range(width)]
        if family == "ERRORS":
            errors = [sum(run.server_errors[n].get(start + i, 0.0) for n in loads) for i in range(width)]
            flags = rolling_ratio_violation(errors, counts, 10, threshold)
        else:
            flags = rolling_violation(counts, 10, threshold, True)
    return next((i for i, f in enumerate(flags) if f), None)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--items", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True, help="dir with interpretations.jsonl")
    parser.add_argument("--runs", default="testbed/runs/official/*")
    parser.add_argument("--step", type=int, default=30)
    args = parser.parse_args()

    source = PrometheusSource("http://127.0.0.1:9090")
    catalog = source.metric_catalog(exclude_prefixes=NOISE)
    states = {}
    for line in (args.results / "interpretations.jsonl").open(encoding="utf-8"):
        rec = json.loads(line)
        states[(rec["method"], rec["assumption_id"])] = rec["state"]
    methods = {}
    for name in METHODS:
        cls = ALL_METHODS[name]
        methods[name] = cls(source, catalog) if cls is Template else cls(source, catalog, None)
    scopes = target_scopes(ROOT / "testbed/sockshop/prometheus/targets")
    rows = []
    for raw in load_items(args.items):
        item = Item(raw["assumption_id"], raw["text"], raw["service"], raw["env"], raw["context"])
        for path in sorted(ROOT.glob(args.runs)):
            if not (path / "manifest.json").exists():
                continue
            try:
                run = Run(path)
                built = run.case_for(raw, scopes)
            except ValueError:
                continue
            if built is None or built[1].scenario_truth != "VIOLATED":
                continue
            case, _ = built
            start, width = int(case.window_start), int(case.window_end - case.window_start)
            onset = onset_offset(run, raw, start, width)
            if onset is None:
                continue
            for name, method in methods.items():
                owner = getattr(method, "interpretation_key", name)
                state = states.get((owner, item.assumption_id))
                if state is None:
                    continue
                latency = None
                t = start + onset + args.step
                while t <= case.window_end:
                    verdict = method.assess(item, state, Case(case.run_id, case.scenario_id, case.window_start, float(t)))
                    if verdict.status == "CONTRADICTED":
                        latency = t - (start + onset)
                        break
                    t += args.step
                rows.append({"method": name, "assumption_id": item.assumption_id, "run_id": case.run_id,
                             "scenario_id": case.scenario_id, "onset_offset_s": onset,
                             "latency_s": latency, "censored": latency is None})
    out = args.results / "detection_latency_full_persistence.csv"
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else ["method"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"{'method':24s} {'cases':>5s} {'detected':>8s} {'median s':>9s}")
    for name in METHODS:
        mine = [r for r in rows if r["method"] == name]
        hits = [r["latency_s"] for r in mine if r["latency_s"] is not None]
        med = f"{statistics.median(hits):.0f}" if hits else "--"
        print(f"{name:24s} {len(mine):5d} {len(hits):8d} {med:>9s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
