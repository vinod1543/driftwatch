"""Paper tables from benchmark results (LaTeX + CSV; no plotting libraries needed).

Usage: python scripts/research/make_tables.py <results-dir> [<results-dir> ...] --out docs/paper/tables

Writes, per results dir (label = dir name):
  main_<label>.tex/.csv        per method: cases, coverage, decisive error [95% CI],
                               unwarranted abstention, accuracy, macro-F1, failures
  scenario_<label>.tex/.csv    accuracy per method x scenario kind (s1..s7), with n
  cost_<label>.tex/.csv        model calls (one-off vs per assessment) and tokens
Each figure-ready CSV can be plotted with pgfplots in the paper.
Every number comes from results.jsonl; nothing is typed by hand.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from driftwatch.experiment.score import bootstrap, by_method, llm_cost, summarise  # noqa: E402

SCENARIO_KINDS = {
    "s1": "normal", "s2": "sustained", "s3": "brief", "s4": "outage+violation",
    "s5": "wrong scope", "s6": "stale", "s7": "early violation",
}


def pct(value) -> str:
    return "--" if value is None else f"{100 * value:.0f}"


def write(out: Path, stem: str, header: list[str], rows: list[list], caption: str) -> None:
    with (out / f"{stem}.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)
    esc = lambda x: str(x).replace("_", r"\_").replace("%", r"\%")  # noqa: E731
    lines = [r"\begin{table}[t]", r"\centering", rf"\caption{{{caption}}}", rf"\label{{tab:{stem}}}",
             r"\small", r"\begin{tabular}{l" + "r" * (len(header) - 1) + "}", r"\toprule",
             " & ".join(esc(h) for h in header) + r" \\", r"\midrule"]
    lines += [" & ".join(esc(c) for c in row) + r" \\" for row in rows]
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    (out / f"{stem}.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dirs", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "docs/paper/tables")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for results in args.dirs:
        label = results.name
        rows = [json.loads(x) for x in (results / "results.jsonl").open(encoding="utf-8") if x.strip()]
        groups = by_method(rows)

        main_rows = []
        for name in sorted(groups):
            s = summarise(groups[name])
            ci = bootstrap(groups[name], "decisive_error")
            err = pct(s["decisive_error"]) + (f" [{pct(ci[0])},{pct(ci[1])}]" if ci else "")
            main_rows.append([name, s["scored"], pct(s["coverage"]), err, pct(s["unwarranted_abstention"]),
                              pct(s["accuracy"]), pct(s["macro_f1"]), pct(s["failure_rate"])])
        write(args.out, f"main_{label}",
              ["Method", "Cases", "Cov.%", "Dec. err.% [95% CI]", "Unw. abst.%", "Acc.%", "Macro-F1%", "Fail%"],
              main_rows, f"Overall results ({label}). Percentages; decisive error vs warranted status.")

        per = defaultdict(lambda: defaultdict(list))
        for row in rows:
            match = re.search(r"-(s\d)-", row["scenario_id"] + "-")
            if match and row["truth"]["warranted_status"] != "AMBIGUOUS":
                per[row["method"]][match.group(1)].append(row["status"] == row["truth"]["warranted_status"])
        kinds = [k for k in SCENARIO_KINDS if any(k in per[m] for m in per)]
        scen_rows = [[m] + [f"{pct(sum(v) / len(v))} ({len(v)})" if (v := per[m].get(k)) else "--" for k in kinds]
                     for m in sorted(per)]
        write(args.out, f"scenario_{label}", ["Method"] + [SCENARIO_KINDS[k] for k in kinds], scen_rows,
              f"Accuracy (\\%) per scenario kind ({label}); n in parentheses.")

        interp_path = results / "interpretations.jsonl"
        interps = [json.loads(x) for x in interp_path.open(encoding="utf-8") if x.strip()] if interp_path.exists() else []
        cost = llm_cost(interps, rows)
        cost_rows = [[m, c["interpretation_calls"], c["assessment_calls"], c["tokens"], c.get("calls_per_further_cycle", 0)]
                     for m, c in sorted(cost.items())]
        write(args.out, f"cost_{label}", ["Method", "One-off calls", "Per-assessment calls", "Tokens", "Calls/cycle"],
              cost_rows, f"Model cost ({label}).")
        print(f"{label}: wrote main/scenario/cost tables to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
