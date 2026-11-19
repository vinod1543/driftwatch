"""Score results: python scripts/research/score_benchmark.py <out-dir>

Prints a per-method table and writes <out-dir>/summary.json.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from driftwatch.experiment.score import (  # noqa: E402
    bootstrap,
    by_method,
    confusion,
    llm_cost,
    paired_difference,
    summarise,
)


def fmt(value) -> str:
    return "  n/a" if value is None else f"{value:5.2f}"


def main() -> int:
    out = Path(sys.argv[1])
    rows = [json.loads(line) for line in (out / "results.jsonl").open(encoding="utf-8") if line.strip()]
    # protocol-v16: provider outages must never be scored as method behaviour. Only the
    # exact transport error messages count (model text may mention "HTTP 5xx" legitimately).
    transport = re.compile(r"^(HTTP \d{3} from provider|provider unreachable|provider returned invalid JSON"
                           r"|unexpected provider response shape|provider reply too large|all providers failed)")
    leaked = [r for r in rows if r.get("reason") == "LLM_FAILED"
              and transport.match(str((r.get("detail") or {}).get("error", "")))]
    interp = out / "interpretations.jsonl"
    if interp.exists():
        for line in interp.open(encoding="utf-8"):
            try:
                state = json.loads(line)["state"]
            except (ValueError, KeyError):
                continue
            if state.get("status") == "PROVIDER_ERROR" or (
                state.get("status") == "INVALID" and transport.match(str(state.get("error", "")))
            ):
                leaked.append(state)
    if leaked:
        raise SystemExit(f"protocol-v16: {len(leaked)} provider-error records found in {out}; delete them and rerun the stage")
    summary = {}
    print(f"{'method':24s} cases  cov   err   [95% CI]      acc   mF1  unwAbs  fail  missed")
    for name, group in sorted(by_method(rows).items()):
        s = summarise(group)
        s["decisive_error_ci"] = bootstrap(group, "decisive_error")
        s["coverage_ci"] = bootstrap(group, "coverage")
        s["confusion"] = confusion(group)
        summary[name] = s
        ci = s["decisive_error_ci"]
        ci_text = f"[{ci[0]:.2f},{ci[1]:.2f}]" if ci else "    n/a    "
        print(f"{name:24s} {s['scored']:5d} {fmt(s['coverage'])} {fmt(s['decisive_error'])} {ci_text} "
              f"{fmt(s['accuracy'])} {fmt(s['macro_f1'])} {fmt(s['unwarranted_abstention'])}  "
              f"{fmt(s['failure_rate'])} {s['missed_violations']:3d}/{s['violated_cases']}")
    groups = by_method(rows)
    if "driftwatch" in groups:
        print("\nPaired difference driftwatch - other (point [95% CI]); negative error is better:")
        for name in sorted(n for n in groups if n != "driftwatch"):
            for metric in ("decisive_error", "unwarranted_abstention", "accuracy"):
                result = paired_difference(groups["driftwatch"], groups[name], metric)
                summary.setdefault("paired", {}).setdefault(name, {})[metric] = result
                text = f"{result[0]:+.2f} [{result[1]:+.2f},{result[2]:+.2f}]" if result else "n/a"
                print(f"  vs {name:22s} {metric:24s} {text}")
    interp_path = out / "interpretations.jsonl"
    interpretations = [json.loads(x) for x in interp_path.open(encoding="utf-8") if x.strip()] if interp_path.exists() else []
    cost = llm_cost(interpretations, rows)
    summary["llm_cost"] = cost
    print("\nModel cost (interpretation calls are one-off; a direct judge pays on every assessment):")
    for name in sorted(cost):
        c = cost[name]
        print(f"  {name:22s} interpretation calls {c['interpretation_calls']:4d}  assessment calls "
              f"{c['assessment_calls']:5d}  tokens {c['tokens']:8d}  calls per further cycle {c.get('calls_per_further_cycle', 0)}")
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
