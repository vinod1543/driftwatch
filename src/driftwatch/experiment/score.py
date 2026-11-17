"""Scoring (``score-v1``) with assumption-clustered bootstrap confidence intervals.

Primary: decisive error rate against ``warranted_status`` (incorrect decisive
outputs / decisive outputs) together with decisive coverage (decisive outputs /
scored cases). AMBIGUOUS references are excluded from scoring and counted.
Zero decisive outputs gives an undefined error rate (None), never 0%.

Secondary: accuracy and macro-F1 over the three statuses vs warranted status;
missed violations vs scenario truth (truth VIOLATED but method said SUPPORTED).
"""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Any, Iterable, Mapping

LABELS = ("SUPPORTED", "CONTRADICTED", "UNCERTAIN")


def summarise(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    scored = [r for r in rows if r["truth"]["warranted_status"] != "AMBIGUOUS"]
    decisive = [r for r in scored if r["status"] != "UNCERTAIN"]
    wrong = [r for r in decisive if r["status"] != r["truth"]["warranted_status"]]
    correct = sum(r["status"] == r["truth"]["warranted_status"] for r in scored)
    f1s = []
    for label in LABELS:
        tp = sum(r["status"] == label and r["truth"]["warranted_status"] == label for r in scored)
        fp = sum(r["status"] == label and r["truth"]["warranted_status"] != label for r in scored)
        fn = sum(r["status"] != label and r["truth"]["warranted_status"] == label for r in scored)
        f1s.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    violated = [r for r in rows if r["truth"]["scenario_truth"] == "VIOLATED"]
    return {
        "cases": len(rows),
        "scored": len(scored),
        "ambiguous": len(rows) - len(scored),
        "decisive": len(decisive),
        "coverage": len(decisive) / len(scored) if scored else None,
        "decisive_error": len(wrong) / len(decisive) if decisive else None,
        "accuracy": correct / len(scored) if scored else None,
        "macro_f1": sum(f1s) / len(LABELS) if scored else None,
        "missed_violations": sum(r["status"] == "SUPPORTED" for r in violated),
        "violated_cases": len(violated),
    }


def bootstrap(rows: list[Mapping[str, Any]], metric: str, *, resamples: int = 2000, seed: int = 20261117):
    """95% percentile interval, resampling whole assumptions (cluster bootstrap)."""

    clusters = defaultdict(list)
    for row in rows:
        clusters[row["assumption_id"]].append(row)
    keys = sorted(clusters)
    if len(keys) < 2:
        return None
    rng = random.Random(seed)
    values = []
    for _ in range(resamples):
        sample = [r for k in rng.choices(keys, k=len(keys)) for r in clusters[k]]
        value = summarise(sample)[metric]
        if value is not None:
            values.append(value)
    if not values:
        return None
    values.sort()
    return values[int(0.025 * len(values))], values[int(0.975 * len(values)) - 1]


def by_method(rows: Iterable[Mapping[str, Any]]) -> dict[str, list[Mapping[str, Any]]]:
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["method"]].append(row)
    return dict(grouped)


def confusion(rows: list[Mapping[str, Any]]) -> dict[str, dict[str, int]]:
    table = {w: {s: 0 for s in LABELS} for w in LABELS + ("AMBIGUOUS",)}
    for row in rows:
        table[row["truth"]["warranted_status"]][row["status"]] += 1
    return table
