"""Scoring (``score-v1``) with assumption-clustered bootstrap confidence intervals.

Primary: decisive error rate against ``warranted_status`` (incorrect decisive
outputs / decisive outputs) together with decisive coverage (decisive outputs /
scored cases). AMBIGUOUS references are excluded from scoring and counted.
Zero decisive outputs gives an undefined error rate (None), never 0%.

Co-primary (score-v2, after design review): unwarranted-abstention rate
(UNCERTAIN where the warranted status is decisive) and abstention precision/recall,
so a method cannot buy low error by abstaining. Method failures (no spec, invalid
output, failed query/provider) are counted separately from evidence-based UNCERTAIN.

Secondary: accuracy and macro-F1 over the three statuses vs warranted status;
missed violations vs scenario truth (truth VIOLATED but method said SUPPORTED).
Comparisons use a paired, assumption-clustered bootstrap of the difference.
"""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Any, Iterable, Mapping

LABELS = ("SUPPORTED", "CONTRADICTED", "UNCERTAIN")
FAILURE_PREFIXES = ("NO_SPEC", "SPEC_UNFIT", "LLM_FAILED", "QUERY_FAILED")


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
        if tp + fp + fn:
            f1s.append(2 * tp / (2 * tp + fp + fn))
    violated = [r for r in rows if r["truth"]["scenario_truth"] == "VIOLATED"]
    warranted_decisive = [r for r in scored if r["truth"]["warranted_status"] != "UNCERTAIN"]
    abstained = [
        r for r in scored
        if r["status"] == "UNCERTAIN" and not str(r.get("reason", "")).startswith(FAILURE_PREFIXES)
    ]
    should_abstain = [r for r in scored if r["truth"]["warranted_status"] == "UNCERTAIN"]
    right_abstain = [r for r in abstained if r["truth"]["warranted_status"] == "UNCERTAIN"]
    failures = [r for r in scored if str(r.get("reason", "")).startswith(FAILURE_PREFIXES)]
    return {
        "cases": len(rows),
        "scored": len(scored),
        "ambiguous": len(rows) - len(scored),
        "decisive": len(decisive),
        "coverage": len(decisive) / len(scored) if scored else None,
        "decisive_error": len(wrong) / len(decisive) if decisive else None,
        "accuracy": correct / len(scored) if scored else None,
        "macro_f1": sum(f1s) / len(f1s) if f1s else None,
        "missed_violations": sum(r["status"] == "SUPPORTED" for r in violated),
        "violated_cases": len(violated),
        "unwarranted_abstention": (
            sum(r["status"] == "UNCERTAIN" for r in warranted_decisive) / len(warranted_decisive)
            if warranted_decisive else None
        ),
        "abstention_precision": len(right_abstain) / len(abstained) if abstained else None,
        "abstention_recall": len(right_abstain) / len(should_abstain) if should_abstain else None,
        "failure_rate": len(failures) / len(scored) if scored else None,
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


def paired_difference(
    rows_a: list[Mapping[str, Any]],
    rows_b: list[Mapping[str, Any]],
    metric: str,
    *,
    resamples: int = 2000,
    seed: int = 20261117,
):
    """Point estimate and 95% interval of metric(A) - metric(B), resampling assumptions
    jointly for both methods (paired, clustered). Returns None if undefined."""

    shared = {(r["assumption_id"], r["run_id"]) for r in rows_a} & {
        (r["assumption_id"], r["run_id"]) for r in rows_b
    }
    clusters_a, clusters_b = defaultdict(list), defaultdict(list)
    for row in rows_a:
        if (row["assumption_id"], row["run_id"]) in shared:
            clusters_a[row["assumption_id"]].append(row)
    for row in rows_b:
        if (row["assumption_id"], row["run_id"]) in shared:
            clusters_b[row["assumption_id"]].append(row)
    keys = sorted(set(clusters_a) & set(clusters_b))
    if len(keys) < 2:
        return None

    def diff(sample_keys):
        a = summarise([r for k in sample_keys for r in clusters_a[k]])[metric]
        b = summarise([r for k in sample_keys for r in clusters_b[k]])[metric]
        return None if a is None or b is None else a - b

    point = diff(keys)
    rng = random.Random(seed)
    values = sorted(v for v in (diff(rng.choices(keys, k=len(keys))) for _ in range(resamples)) if v is not None)
    if point is None or not values:
        return None
    return point, values[int(0.025 * len(values))], values[int(0.975 * len(values)) - 1]


def llm_cost(interpretations: Iterable[Mapping[str, Any]], rows: list[Mapping[str, Any]]) -> dict[str, dict]:
    """Model calls and tokens per method: one-off interpretation vs per-assessment calls.

    Spec-based methods pay once per assumption and then evaluate deterministically
    (0 calls per further monitoring cycle); a direct judge pays on every assessment.
    """

    def tokens(usage):
        return int((usage or {}).get("total_tokens") or 0)

    cost: dict[str, dict] = defaultdict(lambda: {"interpretation_calls": 0, "assessment_calls": 0, "tokens": 0})
    for record in interpretations:
        state, method = record["state"], record["method"]
        completions = state.get("completions") or ([{"usage": state.get("usage")}] if state.get("request_hash") else [])
        cost[method]["interpretation_calls"] += len(completions)
        cost[method]["tokens"] += sum(tokens(c.get("usage")) for c in completions)
    assessed = defaultdict(int)
    for row in rows:
        assessed[row["method"]] += 1
        detail = row.get("detail") or {}
        if detail.get("request_hash"):
            cost[row["method"]]["assessment_calls"] += 1
            cost[row["method"]]["tokens"] += tokens(detail.get("usage"))
    for method, n in assessed.items():
        cost[method]["assessments"] = n
        cost[method]["calls_per_further_cycle"] = 1 if cost[method]["assessment_calls"] else 0
    return dict(cost)
