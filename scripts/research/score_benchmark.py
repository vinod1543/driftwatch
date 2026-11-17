"""Score results: python scripts/research/score_benchmark.py <out-dir>

Prints a per-method table and writes <out-dir>/summary.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from driftwatch.experiment.score import bootstrap, by_method, confusion, summarise  # noqa: E402


def fmt(value) -> str:
    return "  n/a" if value is None else f"{value:5.2f}"


def main() -> int:
    out = Path(sys.argv[1])
    rows = [json.loads(line) for line in (out / "results.jsonl").open(encoding="utf-8") if line.strip()]
    summary = {}
    print(f"{'method':24s} cases  cov   err   [95% CI]      acc   mF1  missed")
    for name, group in sorted(by_method(rows).items()):
        s = summarise(group)
        s["decisive_error_ci"] = bootstrap(group, "decisive_error")
        s["coverage_ci"] = bootstrap(group, "coverage")
        s["confusion"] = confusion(group)
        summary[name] = s
        ci = s["decisive_error_ci"]
        ci_text = f"[{ci[0]:.2f},{ci[1]:.2f}]" if ci else "    n/a    "
        print(f"{name:24s} {s['scored']:5d} {fmt(s['coverage'])} {fmt(s['decisive_error'])} {ci_text} "
              f"{fmt(s['accuracy'])} {fmt(s['macro_f1'])} {s['missed_violations']:3d}/{s['violated_cases']}")
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
