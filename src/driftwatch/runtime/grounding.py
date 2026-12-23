"""Product policy for turning a draft into a reviewable, scoped check."""

from __future__ import annotations

import math
import re
from dataclasses import replace

from .acs import AssumptionCheckSpec, Comparator


def monitoring_defaults(spec: AssumptionCheckSpec) -> AssumptionCheckSpec:
    """Bounded product defaults. A manual version may explicitly override them."""
    return replace(spec, rate_window_seconds=60, step_seconds=15, lookback_seconds=600,
                   persistence_seconds=120, min_coverage=0.8, max_staleness_seconds=60)


def scope_problem(spec: AssumptionCheckSpec, service: str, env: str) -> str:
    labels = spec.scope
    environments = [labels[k] for k in ("env", "environment") if k in labels]
    if (spec.global_scope or labels.get("service") != service or not environments
            or any(value != env for value in environments)):
        return f"Use service={service} and env={env} for this assumption. Global checks are disabled."
    return ""


# This deliberately recognises only direct, single bounds. A timeout, a number
# of users, or a policy duration cannot serve as a latency / request-rate limit.
BOUND = re.compile(
    r"(?<!\w)(at most|at least|at or below|at or above|no more than|under|below|above|over|"
    r"less than|more than|fewer than|<=|>=|<|>)\s*"
    r"(\d+(?:\.\d+)?)\s*(requests?\s*(?:/|per)\s*(?:seconds?|sec|s)|rps|"
    r"milliseconds?|ms|seconds?|s|%)(?!\w)", re.I,
)
COMPARATORS = {
    "<=": ("at most", "at or below", "no more than", "<="),
    "<": ("under", "below", "less than", "fewer than", "<"),
    ">=": ("at least", "at or above", ">="),
    ">": ("above", "over", "more than", ">"),
}


def ground_limit(spec: AssumptionCheckSpec, text: str, context: str) -> tuple[AssumptionCheckSpec, str]:
    """Require a matching limit and quantity. Do not infer measurement semantics from a number."""
    matches = [(source, passage, m) for source, passage in
               (("Assumption", text), ("Operator notes", context)) for m in BOUND.finditer(passage)]
    if len(matches) != 1:
        raise ValueError("Choose what to measure and enter one limit. No unambiguous limit was found.")
    source, passage, match = matches[0]
    phrase, raw, unit = (s.lower() for s in match.groups())
    op = next(op for op, terms in COMPARATORS.items() if phrase in terms)
    threshold = float(raw)
    if unit == "%":
        if (spec.aggregation.value != "ERROR_RATIO" or spec.unit != "ratio"
                or not re.search(r"\b5xx\b", passage, re.I) or spec.error_regex != "5.."):
            raise ValueError("Specify which responses count as failures and the allowed percentage.")
        threshold /= 100
    elif unit.startswith("r"):
        if (spec.aggregation.value != "RATE_SUM" or spec.unit not in ("requests/s", "rps")
                or not re.search(r"request|http", spec.metric, re.I) or spec.metric.endswith("_sum")):
            raise ValueError("Select a request counter and give its limit in requests per second.")
    else:
        percentiles = re.findall(r"\b(?:p(\d{2})|(\d{2})th[- ]percentile)\b", passage, re.I)
        if (spec.aggregation.value != "HISTOGRAM_QUANTILE" or spec.unit != "seconds"
                or len(percentiles) != 1 or spec.quantile != int("".join(percentiles[0])) / 100
                or re.search(r"timeout", passage, re.I)):
            raise ValueError("Specify a response time percentile and its limit. A timeout alone is insufficient.")
        if unit.startswith("m"):
            threshold /= 1000
    if not math.isclose(spec.threshold, threshold, rel_tol=1e-9):
        raise ValueError("The suggested limit differs from the source. Enter the correct limit.")
    if op[0] != spec.comparator.value[0]:
        raise ValueError("The proposed comparison reverses the limit. Confirm which direction is allowed.")
    if re.search(r"\b(?:for|over|within|every|per)\s+(?:\d+|one|two|five|ten)\s*"
                 r"(?:s|m|h|seconds?|minutes?|hours?|days?)\b", passage, re.I):
        raise ValueError("The statement specifies a time policy. Set its windows explicitly in the manual editor.")
    return replace(monitoring_defaults(spec), comparator=Comparator(op), threshold=threshold), (
        f'{source} limit from “{match.group()}”. Check the metric and timing before approval.'
    )
