"""Run the benchmark: python scripts/research/run_benchmark.py --items <jsonl> --out <dir>

  --runs      glob of scenario run dirs (default testbed/runs/tp-*)
  --methods   comma list (default: all); see driftwatch.experiment.methods
  --replay    serve LLM calls only from <out>/llm-recordings.jsonl (offline rerun)
Requires the testbed's Prometheus to be running (it holds the evidence).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

try:  # load API keys from the project .env safely (never via shell `source`)
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env", override=False)
except ImportError:
    pass

from driftwatch.experiment.methods import ALL_METHODS, Template  # noqa: E402
from driftwatch.experiment.policy import SENSITIVITY  # noqa: E402
from driftwatch.experiment.runner import Run, load_items, run_benchmark, target_scopes  # noqa: E402
from driftwatch.runtime.llm import OpenAICompatibleClient, ReplayClient  # noqa: E402
from driftwatch.runtime.prometheus import PrometheusSource  # noqa: E402

NOISE = ("go_", "process_", "nodejs_", "prometheus_", "scrape_", "net_conntrack", "promhttp", "up")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--items", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--runs", default="testbed/runs/official/*", help="pilot runs live in testbed/runs/pilot/ and are never scored")
    parser.add_argument("--methods", default=",".join(ALL_METHODS))
    parser.add_argument("--prometheus", default="http://127.0.0.1:9090")
    parser.add_argument("--replay", action="store_true")
    parser.add_argument("--first-repetition", action="store_true",
                        help="keep only the earliest run of each scenario (llm-direct budget rule)")
    parser.add_argument("--context-field", default="context",
                        help="item field with the operator context (e.g. context_no_bound)")
    parser.add_argument("--reference", default="reference", choices=sorted(SENSITIVITY),
                        help="policy variant for the reference (sensitivity analysis)")
    args = parser.parse_args()

    source = PrometheusSource(args.prometheus)
    catalog = source.metric_catalog(exclude_prefixes=NOISE)
    recordings = args.out / "llm-recordings.jsonl"
    client = None
    names = [n.strip() for n in args.methods.split(",") if n.strip()]
    if any(not issubclass(ALL_METHODS[n], Template) for n in names):
        if args.replay:
            import os

            client = ReplayClient(recordings, os.environ["DRIFTWATCH_LLM_MODEL"])
        else:
            client = OpenAICompatibleClient.from_env(recording_path=recordings)
    methods = []
    for name in names:
        cls = ALL_METHODS[name]
        methods.append(cls(source, catalog) if cls is Template else cls(source, catalog, client))
    runs = [Run(p) for p in sorted(ROOT.glob(args.runs)) if (p / "manifest.json").exists()]
    if args.first_repetition:  # protocol-v10 budget rule for per-assessment methods
        first: dict[str, Run] = {}
        for run in sorted(runs, key=lambda r: r.run_id):
            first.setdefault(run.spec["scenario_id"], run)
        runs = list(first.values())
    items = load_items(args.items)
    print(f"{len(items)} items x {len(runs)} runs x {len(methods)} methods")
    run_benchmark(
        items=items,
        runs=runs,
        methods=methods,
        scopes_by_target=target_scopes(ROOT / "testbed/sockshop/prometheus/targets"),
        out_dir=args.out,
        reference=SENSITIVITY[args.reference],
        context_field=args.context_field,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
