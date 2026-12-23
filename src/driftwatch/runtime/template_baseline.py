"""Deterministic template baseline for assumption -> ACS translation (``template-v1``).

A competent non-LLM comparator: it recognises a comparator phrase, a number and a
unit, picks the catalogue metric whose type and name fit that unit family, and
applies the same operator-supplied scope and the same evaluation defaults as the
LLM method. Its specs run through the identical evaluator, so measured differences
isolate interpretation quality. It must not be tuned on test assumptions.
"""

from __future__ import annotations

import re
from typing import Any, Mapping, Sequence

from .acs import Aggregation, AssumptionCheckSpec, Comparator, SpecError

TEMPLATE_VERSION = "template-v2"  # reads the operator context and the stated policy

_UPPER = r"(?:at most|no more than|no higher than|not (?:exceed|more than)|up to|maximum of|max(?:imum)?|under|below|less than|fewer than|lower than|within|<=|<|does not exceed|won't exceed|will not exceed)"
_LOWER = r"(?:at least|no less than|minimum of|min(?:imum)?|above|over|more than|greater than|exceed(?:s|ing)?|>=|>)"
_NUMBER = r"(\d[\d,]*(?:\.\d+)?)\s*(k|thousand|m|million)?"

_UNIT_FAMILIES: list[tuple[str, str, float, str]] = [
    # regex, family, multiplier to base unit, base unit label
    (r"(?:requests?|req|calls?|queries|transactions|messages|events|orders)\s*(?:/|per)\s*(?:s|sec|second)", "rate", 1.0, "requests/s"),
    (r"(?:rps|qps|tps)\b", "rate", 1.0, "requests/s"),
    (r"(?:requests?|req|calls?|queries|transactions|messages|events|orders)\s*(?:/|per)\s*(?:min|minute)", "rate", 1 / 60, "requests/s"),
    (r"(?:requests?|req|calls?|queries|transactions|messages|events|orders)\s*(?:/|per)\s*(?:h|hr|hour)", "rate", 1 / 3600, "requests/s"),
    (r"(?:requests?|req|calls?|queries|transactions|messages|events|orders)\s*(?:/|per)\s*day", "rate", 1 / 86400, "requests/s"),
    (r"ms\b|milliseconds?", "latency", 0.001, "seconds"),
    (r"(?:s|sec|secs|seconds?)\b", "latency", 1.0, "seconds"),
    (r"(?:kb|kilobytes?)\b", "size", 1e3, "bytes"),
    (r"(?:mb|megabytes?)\b", "size", 1e6, "bytes"),
    (r"(?:gb|gigabytes?)\b", "size", 1e9, "bytes"),
    (r"bytes?\b", "size", 1.0, "bytes"),
    (r"(?:concurrent\s+)?(?:connections|sessions|users)\b", "concurrency", 1.0, "count"),
]

_FAMILY_KEYWORDS = {
    "rate": ("request", "http", "rpc", "call", "message", "order", "total"),
    "latency": ("duration", "latency", "seconds"),
    "size": ("bytes", "size", "payload"),
    "concurrency": ("connection", "session", "inflight", "in_flight", "active", "users"),
}
_FAMILY_TYPES = {
    "rate": ("counter",),
    "latency": ("histogram",),
    "size": ("histogram", "gauge"),
    "concurrency": ("gauge",),
}
_MULTIPLIERS = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6}


def parse_claim(text: str) -> tuple[Comparator, float, str, str] | None:
    """Return (comparator, threshold in base unit, family, base unit) or None."""

    lowered = text.lower()
    for direction, phrase in ((Comparator.LE, _UPPER), (Comparator.GE, _LOWER)):
        for unit_regex, family, factor, base_unit in _UNIT_FAMILIES:
            pattern = rf"{phrase}\s*(?:about|around|approximately|roughly|~)?\s*{_NUMBER}\s*(?:{unit_regex})"
            match = re.search(pattern, lowered)
            if match:
                number = float(match.group(1).replace(",", ""))
                if match.group(2):
                    number *= _MULTIPLIERS[match.group(2)]
                return direction, number * factor, family, base_unit
    return None


_ERROR_CLAIM = re.compile(
    r"(?:at most|no more than|under|below|less than|fewer than|<=?)\s*(\d+(?:\.\d+)?)\s*%"
    r"[^.]{0,80}?(?:fail|error|5xx|unavailab)",
    re.IGNORECASE,
)
_POLICY = {
    "persistence_seconds": re.compile(r"at least (\d+) seconds; shorter excursions", re.I),
    "max_staleness_seconds": re.compile(r"more than (\d+) seconds older", re.I),
    "min_coverage": re.compile(r"at least (\d+)% of the window", re.I),
}
_STATUS_LABELS = ("status_code", "code", "status")


def parse_error_claim(text: str) -> float | None:
    """Upper bound on the failure share, e.g. "at most 1% ... fail" -> 0.01."""

    match = _ERROR_CLAIM.search(text)
    return float(match.group(1)) / 100 if match else None


_QUANTILE = re.compile(r"(?:p(\d{2})\b|(\d{2})(?:th)?[- ]percentile|(\d{2})% of requests)", re.I)


def parse_quantile(text: str) -> float | None:
    """'p95', '95th-percentile' or '95% of requests' -> 0.95."""

    match = _QUANTILE.search(text)
    if not match:
        return None
    return int(next(g for g in match.groups() if g)) / 100


def parse_policy(text: str) -> dict[str, Any]:
    found: dict[str, Any] = {}
    for key, pattern in _POLICY.items():
        match = pattern.search(text)
        if match:
            value = int(match.group(1))
            found[key] = value / 100 if key == "min_coverage" else value
    return found


def pick_metric(family: str, catalog: Sequence[Mapping[str, Any]]) -> Mapping[str, Any] | None:
    best, best_score = None, 0.0
    for entry in catalog:
        if str(entry.get("type", "")).lower() not in _FAMILY_TYPES[family]:
            continue
        name = str(entry["name"]).lower()
        score = float(sum(keyword in name for keyword in _FAMILY_KEYWORDS[family]))
        if family == "rate" and score and name.endswith(("_count", "_total")):
            score += 0.5  # an event counter, not a sum of observed values
        if score > best_score:
            best, best_score = entry, score
    return best


def translate_template(
    *,
    assumption_id: str,
    assumption_text: str,
    catalog: Sequence[Mapping[str, Any]],
    scope: Mapping[str, str],
    context: str = "",
) -> AssumptionCheckSpec | None:
    """Return a spec, or None when the template cannot interpret the assumption.

    The claim is parsed from the assumption text first, then from the operator
    context (which every method receives). Tolerances come from the stated policy.
    """

    policy = parse_policy(context)
    # Claims come only from the operator's statement, never from the policy block
    # (whose "at least 120 seconds" etc. are tolerances, not assumption bounds).
    operator = context.split("Monitoring policy", 1)[0]
    error_bound = parse_error_claim(assumption_text)
    if error_bound is None:
        error_bound = parse_error_claim(operator)
    if error_bound is not None:
        return _error_spec(assumption_id, assumption_text, catalog, scope, error_bound, policy)
    claim = parse_claim(assumption_text) or parse_claim(operator)
    if claim is None:
        return None
    comparator, threshold, family, unit = claim
    entry = pick_metric(family, catalog)
    if entry is None:
        return None
    metric_type = str(entry.get("type", "")).lower()
    name = str(entry["name"])
    labels = set(entry.get("labels", []))
    if not set(scope) <= labels:
        return None
    usable_scope = {k: v for k, v in scope.items() if k in labels}
    fields: dict[str, Any] = dict(
        spec_id=f"{assumption_id}:template",
        assumption_id=assumption_id,
        assumption_text=assumption_text,
        comparator=comparator,
        threshold=threshold,
        unit=unit,
        scope=usable_scope,
        global_scope=not usable_scope,
        origin=f"TEMPLATE_BASELINE:{TEMPLATE_VERSION}",
        interpretation_notes="template match; peak claims read as the evaluated step value",
        **policy,
    )
    if metric_type == "counter":
        fields.update(metric=name, aggregation=Aggregation.RATE_SUM)
    elif metric_type == "histogram":
        base = name[: -len("_bucket")] if name.endswith("_bucket") else name
        fields.update(metric=base, aggregation=Aggregation.HISTOGRAM_QUANTILE,
                      quantile=parse_quantile(assumption_text) or parse_quantile(operator) or 0.99)
    else:
        aggregation = Aggregation.GAUGE_SUM if family == "concurrency" else Aggregation.GAUGE_MAX
        fields.update(metric=name, aggregation=aggregation)
    try:
        return AssumptionCheckSpec(**fields)
    except SpecError:
        return None


def _error_spec(assumption_id, assumption_text, catalog, scope, bound, policy):
    for entry in catalog:
        labels = set(entry.get("labels", []))
        status = next((label for label in _STATUS_LABELS if label in labels), None)
        if str(entry.get("type", "")).lower() == "counter" and status and not str(entry["name"]).endswith("_sum"):
            if not set(scope) <= labels:
                continue
            usable_scope = {k: v for k, v in scope.items() if k in labels}
            try:
                return AssumptionCheckSpec(
                    spec_id=f"{assumption_id}:template",
                    assumption_id=assumption_id,
                    assumption_text=assumption_text,
                    metric=str(entry["name"]),
                    aggregation=Aggregation.ERROR_RATIO,
                    comparator=Comparator.LE,
                    threshold=bound,
                    unit="ratio",
                    scope=usable_scope,
                    global_scope=not usable_scope,
                    error_label=status,
                    error_regex="5..",
                    origin=f"TEMPLATE_BASELINE:{TEMPLATE_VERSION}",
                    interpretation_notes="template error-share match; 5xx responses count as errors",
                    **policy,
                )
            except SpecError:
                return None
    return None
