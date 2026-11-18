"""Assumption Check Specification (ACS): an executable, scope-aware runtime check.

An ACS binds one natural-language ADR assumption to a measurable runtime claim.
Every field that changes the meaning of the check is explicit, so a verdict can be
reconstructed from the spec, the metric samples and the evaluation time alone.

The schema is versioned. Changing semantics requires a new ``ACS_SCHEMA_VERSION``.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Mapping

ACS_SCHEMA_VERSION = "acs-v1"

_METRIC_NAME = re.compile(r"^[a-zA-Z_:][a-zA-Z0-9_:]*$")
_LABEL_NAME = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")
_MAX_LABEL_VALUE = 200
MAX_WINDOW_SECONDS = 7 * 24 * 3600
MIN_STEP_SECONDS = 5
_ERROR_REGEX = re.compile(r"^[0-9A-Za-z.|*+?()\[\]^$-]{1,40}$")


class SpecError(ValueError):
    """Raised when an ACS is structurally or semantically invalid."""


class Aggregation(str, Enum):
    """How raw series become one value per evaluation step.

    RATE_SUM   sum over all in-scope series of per-second rate of a counter.
    GAUGE_SUM  sum over all in-scope series of a gauge (e.g. total connections).
    GAUGE_MAX  maximum over all in-scope series of a gauge (e.g. worst replica).
    HISTOGRAM_QUANTILE  quantile ``quantile`` of a Prometheus histogram.
    ERROR_RATIO  rate of in-scope counter series whose ``error_label`` matches
                 ``error_regex`` divided by the rate of all in-scope series
                 (0 when there are requests but no errors).
    """

    RATE_SUM = "RATE_SUM"
    GAUGE_SUM = "GAUGE_SUM"
    GAUGE_MAX = "GAUGE_MAX"
    HISTOGRAM_QUANTILE = "HISTOGRAM_QUANTILE"
    ERROR_RATIO = "ERROR_RATIO"


class Comparator(str, Enum):
    """The relation the assumption claims holds between the value and threshold."""

    LE = "<="
    LT = "<"
    GE = ">="
    GT = ">"

    def holds(self, value: float, threshold: float) -> bool:
        if self is Comparator.LE:
            return value <= threshold
        if self is Comparator.LT:
            return value < threshold
        if self is Comparator.GE:
            return value >= threshold
        return value > threshold


@dataclass(frozen=True)
class AssumptionCheckSpec:
    """One executable interpretation of one assumption version.

    Attributes:
        spec_id: stable identifier of this interpretation.
        assumption_id: identifier of the source assumption.
        assumption_text: verbatim source passage the spec interprets.
        metric: Prometheus metric name (for histograms, the base name without _bucket).
        aggregation: how in-scope series are combined per step.
        comparator / threshold / unit: the claim, e.g. ``<= 100 requests/s``.
        scope: label matchers that define the population (service, environment...).
            An empty scope is permitted only when explicitly declared global.
        rate_window_seconds: range used inside rate()/histogram rate.
        lookback_seconds: evaluation window ending at the assessment time.
        step_seconds: resolution of the evaluated series.
        persistence_seconds: a violation must hold continuously at least this long
            to contradict the assumption; shorter excursions are tolerated.
        min_coverage: minimum fraction of expected steps that must have a sample.
        max_staleness_seconds: newest sample must be at most this old at evaluation.
        quantile: required for HISTOGRAM_QUANTILE, in (0, 1).
        global_scope: True only when the assumption is genuinely system-wide.
        interpretation_notes: how ambiguous wording was resolved.
        origin: who produced the spec (e.g. HUMAN, LLM:<model>, TEMPLATE_BASELINE).
    """

    spec_id: str
    assumption_id: str
    assumption_text: str
    metric: str
    aggregation: Aggregation
    comparator: Comparator
    threshold: float
    unit: str
    scope: Mapping[str, str] = field(default_factory=dict)
    rate_window_seconds: int = 60
    lookback_seconds: int = 900
    step_seconds: int = 15
    persistence_seconds: int = 120
    min_coverage: float = 0.8
    max_staleness_seconds: int = 60
    quantile: float | None = None
    error_label: str | None = None
    error_regex: str | None = None
    global_scope: bool = False
    interpretation_notes: str = ""
    origin: str = "UNSPECIFIED"
    schema_version: str = ACS_SCHEMA_VERSION

    def __post_init__(self) -> None:
        # Coerce enums from strings so JSON round-trips are lossless.
        if not isinstance(self.aggregation, Aggregation):
            object.__setattr__(self, "aggregation", _enum(Aggregation, self.aggregation))
        if not isinstance(self.comparator, Comparator):
            object.__setattr__(self, "comparator", _enum(Comparator, self.comparator))
        object.__setattr__(self, "scope", dict(self.scope))
        self.validate()

    def validate(self) -> None:
        for name in ("spec_id", "assumption_id", "assumption_text", "unit", "origin"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise SpecError(f"{name} must be a non-empty string")
        if self.schema_version != ACS_SCHEMA_VERSION:
            raise SpecError(f"unsupported schema_version {self.schema_version!r}")
        if not isinstance(self.metric, str) or not _METRIC_NAME.fullmatch(self.metric):
            raise SpecError(f"invalid metric name {self.metric!r}")
        if self.aggregation is Aggregation.HISTOGRAM_QUANTILE and self.metric.endswith(
            "_bucket"
        ):
            raise SpecError("histogram metric must be the base name without _bucket")
        if isinstance(self.threshold, bool) or not isinstance(self.threshold, (int, float)):
            raise SpecError("threshold must be a number")
        if not math.isfinite(float(self.threshold)):
            raise SpecError("threshold must be finite")
        for key, value in self.scope.items():
            if not isinstance(key, str) or not _LABEL_NAME.fullmatch(key) or key.startswith("__"):
                raise SpecError(f"invalid scope label name {key!r}")
            if not isinstance(value, str) or not value or len(value) > _MAX_LABEL_VALUE:
                raise SpecError(f"invalid scope value for {key!r}")
            if any(ch in value for ch in "\n\r"):
                raise SpecError(f"scope value for {key!r} contains a line break")
        if not self.scope and not self.global_scope:
            raise SpecError("scope is empty; set global_scope=True only for system-wide claims")
        for name in (
            "rate_window_seconds",
            "lookback_seconds",
            "step_seconds",
            "max_staleness_seconds",
        ):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise SpecError(f"{name} must be a positive integer")
        if (
            isinstance(self.persistence_seconds, bool)
            or not isinstance(self.persistence_seconds, int)
            or self.persistence_seconds < 0
        ):
            raise SpecError("persistence_seconds must be a non-negative integer")
        for name in ("rate_window_seconds", "lookback_seconds", "persistence_seconds", "max_staleness_seconds"):
            if getattr(self, name) > MAX_WINDOW_SECONDS:
                raise SpecError(f"{name} exceeds {MAX_WINDOW_SECONDS} seconds")
        if self.step_seconds < MIN_STEP_SECONDS:
            raise SpecError(f"step_seconds must be at least {MIN_STEP_SECONDS}")
        for name in ("min_coverage", "quantile"):
            value = getattr(self, name)
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))):
                raise SpecError(f"{name} must be a number")
        if self.step_seconds > self.lookback_seconds:
            raise SpecError("step_seconds cannot exceed lookback_seconds")
        if self.persistence_seconds > self.lookback_seconds:
            raise SpecError("persistence_seconds cannot exceed lookback_seconds")
        if not (0.0 < float(self.min_coverage) <= 1.0):
            raise SpecError("min_coverage must be in (0, 1]")
        if self.aggregation is Aggregation.HISTOGRAM_QUANTILE:
            if self.quantile is None or not (0.0 < float(self.quantile) < 1.0):
                raise SpecError("HISTOGRAM_QUANTILE requires quantile in (0, 1)")
        elif self.quantile is not None:
            raise SpecError("quantile is only valid for HISTOGRAM_QUANTILE")
        if self.aggregation is Aggregation.ERROR_RATIO:
            if not isinstance(self.error_label, str) or not _LABEL_NAME.fullmatch(self.error_label):
                raise SpecError("ERROR_RATIO requires a valid error_label")
            if self.error_label in self.scope:
                raise SpecError("error_label must not also be a scope label")
            if not isinstance(self.error_regex, str) or not _ERROR_REGEX.fullmatch(self.error_regex):
                raise SpecError("ERROR_RATIO requires a simple error_regex (e.g. 5..)")
            if not (0.0 <= float(self.threshold) <= 1.0):
                raise SpecError("ERROR_RATIO threshold is a fraction in [0, 1]")
        elif self.error_label is not None or self.error_regex is not None:
            raise SpecError("error_label/error_regex are only valid for ERROR_RATIO")

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["aggregation"] = self.aggregation.value
        data["comparator"] = self.comparator.value
        return data

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AssumptionCheckSpec":
        if not isinstance(data, Mapping):
            raise SpecError("spec must be a JSON object")
        allowed = set(cls.__dataclass_fields__)
        unknown = set(data) - allowed
        if unknown:
            raise SpecError(f"unknown spec fields: {sorted(unknown)}")
        try:
            return cls(**dict(data))
        except TypeError as exc:  # missing required fields
            raise SpecError(str(exc)) from exc


def _enum(enum_type: type[Enum], value: Any) -> Any:
    try:
        return enum_type(value)
    except ValueError as exc:
        allowed = ", ".join(item.value for item in enum_type)  # type: ignore[attr-defined]
        raise SpecError(f"{value!r} is not one of: {allowed}") from exc
