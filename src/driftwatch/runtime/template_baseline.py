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

TEMPLATE_VERSION = "template-v1"

_UPPER = r"(?:at most|no more than|not (?:exceed|more than)|up to|maximum of|max(?:imum)?|under|below|less than|fewer than|lower than|within|<=|<|does not exceed|won't exceed|will not exceed)"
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
            pattern = rf"{phrase}\s*(?:about|around|approximately|roughly|~)?\s*{_NUMBER}\s*{unit_regex}"
            match = re.search(pattern, lowered)
            if match:
                number = float(match.group(1).replace(",", ""))
                if match.group(2):
                    number *= _MULTIPLIERS[match.group(2)]
                return direction, number * factor, family, base_unit
    return None


def pick_metric(family: str, catalog: Sequence[Mapping[str, Any]]) -> Mapping[str, Any] | None:
    best, best_score = None, 0
    for entry in catalog:
        if str(entry.get("type", "")).lower() not in _FAMILY_TYPES[family]:
            continue
        name = str(entry["name"]).lower()
        score = sum(keyword in name for keyword in _FAMILY_KEYWORDS[family])
        if score > best_score:
            best, best_score = entry, score
    return best


def translate_template(
    *,
    assumption_id: str,
    assumption_text: str,
    catalog: Sequence[Mapping[str, Any]],
    scope: Mapping[str, str],
) -> AssumptionCheckSpec | None:
    """Return a spec, or None when the template cannot interpret the assumption."""

    claim = parse_claim(assumption_text)
    if claim is None:
        return None
    comparator, threshold, family, unit = claim
    entry = pick_metric(family, catalog)
    if entry is None:
        return None
    metric_type = str(entry.get("type", "")).lower()
    name = str(entry["name"])
    labels = set(entry.get("labels", []))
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
    )
    if metric_type == "counter":
        fields.update(metric=name, aggregation=Aggregation.RATE_SUM)
    elif metric_type == "histogram":
        base = name[: -len("_bucket")] if name.endswith("_bucket") else name
        fields.update(metric=base, aggregation=Aggregation.HISTOGRAM_QUANTILE, quantile=0.99)
    else:
        aggregation = Aggregation.GAUGE_SUM if family == "concurrency" else Aggregation.GAUGE_MAX
        fields.update(metric=name, aggregation=aggregation)
    try:
        return AssumptionCheckSpec(**fields)
    except SpecError:
        return None
