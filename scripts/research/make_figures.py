"""Paper figures from saved results (no model calls, no Prometheus).

Fig. 1: coverage vs decisive error per method (results/main, plus post-hoc v4).
Fig. 2: wrong decisive answers in the degraded-telemetry scenarios (s4, s5, s6) on the
        201 cases every method shares (the recordings llm-direct judged).

Usage: python scripts/research/make_figures.py [--out docs/paper/figures]
Requires matplotlib (a plotting dependency only; not needed to run the benchmark).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

# Categorical slots 1-3 of the validated default palette (light mode), fixed order.
GROUP_COLOR = {"DriftWatch and ablations": "#2a78d6", "LLM and code-only baselines": "#eb6834",
               "Deterministic reference": "#1baf7a"}
GROUP = {"driftwatch": "DriftWatch and ablations", "driftwatch-no-fresh": "DriftWatch and ablations",
         "driftwatch-no-persist": "DriftWatch and ablations", "driftwatch-no-scope": "DriftWatch and ablations",
         "driftwatch-v4": "DriftWatch and ablations", "llm-promql": "LLM and code-only baselines",
         "llm-direct": "LLM and code-only baselines", "su2026-static": "LLM and code-only baselines",
         "template": "Deterministic reference"}
LABEL = {"driftwatch": "DriftWatch", "driftwatch-no-fresh": "no-fresh", "driftwatch-no-persist": "no-persist",
         "driftwatch-no-scope": "no-scope", "driftwatch-v4": "DriftWatch v4 (post-hoc)", "llm-promql": "llm-promql",
         "llm-direct": "llm-direct", "su2026-static": "su2026-static", "template": "template"}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def legend(ax, loc, **kw):
    handles = [plt.Line2D([], [], marker="o", linestyle="", color=c, markersize=6, label=g)
               for g, c in GROUP_COLOR.items()]
    ax.legend(handles=handles, loc=loc, fontsize=7.5, frameon=False, labelcolor=INK, **kw)


def fig_coverage_error(out: Path) -> None:
    main = json.loads((ROOT / "results/main/summary.json").read_text(encoding="utf-8"))
    v4 = json.loads((ROOT / "results/v4-main/summary.json").read_text(encoding="utf-8"))
    rows = {m: main[m] for m in GROUP if m in main} | {"driftwatch-v4": v4["driftwatch-v4"]}
    offsets = {"driftwatch": (-6, -3), "driftwatch-no-fresh": (6, 3), "driftwatch-no-persist": (6, 2),
               "driftwatch-no-scope": (6, 0), "driftwatch-v4": (-7, -9), "llm-promql": (6, 4),
               "llm-direct": (6, 2), "su2026-static": (-6, 0), "template": (6, -2)}
    fig, ax = plt.subplots(figsize=(3.5, 3.5), dpi=200)
    style(ax)
    for name, s in rows.items():
        color = GROUP_COLOR[GROUP[name]]
        lo, hi = s["decisive_error_ci"]
        ax.errorbar(s["coverage"], s["decisive_error"], yerr=[[s["decisive_error"] - lo], [hi - s["decisive_error"]]],
                    fmt="none", ecolor=color, elinewidth=1, capsize=0, zorder=2)
        hollow = name == "driftwatch-v4"
        ax.scatter(s["coverage"], s["decisive_error"], s=34, zorder=3, linewidths=1.4,
                   facecolors="#fcfcfb" if hollow else color, edgecolors=color if hollow else "#fcfcfb")
        dx, dy = offsets[name]
        ax.annotate(LABEL[name].replace(" (post-hoc)", "\n(post-hoc)"), (s["coverage"], s["decisive_error"]), xytext=(dx, dy), textcoords="offset points",
                    fontsize=7, color=INK, ha="right" if dx < 0 else "left")
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.03, 0.8)
    ax.set_xlabel("Coverage (share of cases with a yes/no verdict)", fontsize=8, color=INK)
    ax.set_ylabel("Decisive error (share of verdicts wrong)", fontsize=8, color=INK)
    legend(ax, "upper center", bbox_to_anchor=(0.45, -0.2), ncol=1)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(out / f"fig_coverage_error.{ext}", facecolor="#fcfcfb")
    plt.close(fig)


def fig_degraded(out: Path) -> None:
    rows = [json.loads(x) for x in (ROOT / "results/main/results.jsonl").open(encoding="utf-8") if x.strip()]
    degraded = [r for r in rows if r["scenario_id"].split("-")[1] in ("s4", "s5", "s6")
                and r["truth"]["warranted_status"] != "AMBIGUOUS"]
    shared = {(r["assumption_id"], r["run_id"]) for r in degraded if r["method"] == "llm-direct"}
    wrong: dict[str, int] = {}
    for r in degraded:
        if (r["assumption_id"], r["run_id"]) in shared and r["method"] in GROUP:
            wrong.setdefault(r["method"], 0)
            if r["status"] != "UNCERTAIN" and r["status"] != r["truth"]["warranted_status"]:
                wrong[r["method"]] += 1
    order = sorted(wrong, key=lambda m: wrong[m])
    fig, ax = plt.subplots(figsize=(3.5, 2.7), dpi=200)
    style(ax)
    ax.grid(axis="y", visible=False)
    ys = range(len(order))
    ax.barh(list(ys), [wrong[m] for m in order], height=0.62, color=[GROUP_COLOR[GROUP[m]] for m in order],
            edgecolor="#fcfcfb", linewidth=1)
    for y, m in zip(ys, order):
        ax.text(wrong[m] + 2, y, str(wrong[m]), va="center", fontsize=7, color=INK)
    ax.set_yticks(list(ys), [LABEL[m] for m in order], fontsize=7.5, color=INK)
    ax.set_xlim(0, max(wrong.values()) * 1.15)
    ax.set_xlabel(f"Wrong yes/no verdicts ({len(shared)} shared cases)", fontsize=8, color=INK)
    legend(ax, "lower right")
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(out / f"fig_degraded.{ext}", facecolor="#fcfcfb")
    plt.close(fig)
    print("degraded wrong counts:", {m: wrong[m] for m in order}, "shared cases:", len(shared))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(ROOT / "docs/paper/figures"))
    out = Path(parser.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    fig_coverage_error(out)
    fig_degraded(out)
    print("figures written to", out)
