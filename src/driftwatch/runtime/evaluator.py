"""Deterministic evaluation of an ACS against a metrics source, with abstention.

Decision procedure (``acs-eval-v1``), applied in this order:

1. Query or scope lookup fails             -> UNCERTAIN / QUERY_FAILED
2. No series for the declared scope within ``scope_history_seconds`` before the
   evaluation time (the scope was never observed)  -> UNCERTAIN / SCOPE_NOT_OBSERVED
3. The scope existed, but no usable samples fall in the evaluation window
   (e.g. a telemetry outage)               -> UNCERTAIN / NO_DATA
4. A violation persists >= persistence     -> CONTRADICTED / VIOLATION_PERSISTED
   (a valid counterexample inside the window stands even if coverage is partial
   or the newest sample is stale; the verdict records those flags.)
5. Newest raw scrape older than max staleness -> UNCERTAIN / STALE
   (measured with ``max(timestamp(<scope selector>))``, falling back to the
   newest derived sample only if that query fails)
6. Coverage below min_coverage             -> UNCERTAIN / INSUFFICIENT_COVERAGE
7. Otherwise                               -> SUPPORTED / WITHIN_BOUND, or
   SUPPORTED / TRANSIENT_EXCURSIONS_ONLY when shorter violations occurred.

A run of violating samples is continuous only while consecutive timestamps are
at most 1.5 steps apart; each sample represents one step, so a run's duration is
``last - first + step``. With ``persistence_seconds == 0`` any violating sample
contradicts.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Protocol, Sequence

from ..domain import AggregateStatus
from .acs import AssumptionCheckSpec
from .promql import build_query, freshness_query, scope_match

EVALUATOR_VERSION = "acs-eval-v1"
DEFAULT_SCOPE_HISTORY_SECONDS = 7 * 24 * 3600


class ReasonCode(str, Enum):
    WITHIN_BOUND = "WITHIN_BOUND"
    TRANSIENT_EXCURSIONS_ONLY = "TRANSIENT_EXCURSIONS_ONLY"
    VIOLATION_PERSISTED = "VIOLATION_PERSISTED"
    QUERY_FAILED = "QUERY_FAILED"
    SCOPE_NOT_OBSERVED = "SCOPE_NOT_OBSERVED"
    NO_DATA = "NO_DATA"
    STALE = "STALE"
    INSUFFICIENT_COVERAGE = "INSUFFICIENT_COVERAGE"


class QueryError(RuntimeError):
    """A metrics backend could not answer a query."""


class MetricsSource(Protocol):
    """Read-only access to time-series evidence."""

    def series_exists(self, match: str, start: float, end: float) -> bool: ...

    def query_range(
        self, query: str, start: float, end: float, step: int
    ) -> Sequence[tuple[float, float]]: ...

    def describe(self) -> str: ...


@dataclass(frozen=True)
class Verdict:
    spec_id: str
    assumption_id: str
    status: AggregateStatus
    reason: ReasonCode
    evaluated_at: float
    window_start: float
    query: str
    source: str
    sample_count: int = 0
    expected_samples: int = 0
    coverage: float = 0.0
    newest_sample_age_seconds: float | None = None
    observed_min: float | None = None
    observed_max: float | None = None
    longest_violation_seconds: float = 0.0
    violation_runs: tuple[tuple[float, float], ...] = field(default_factory=tuple)
    stale: bool = False
    under_covered: bool = False
    detail: str = ""
    evaluator_version: str = EVALUATOR_VERSION

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        data["reason"] = self.reason.value
        data["violation_runs"] = [list(run) for run in self.violation_runs]
        return data


def evaluate(
    spec: AssumptionCheckSpec,
    source: MetricsSource,
    at: float,
    *,
    scope_history_seconds: int = DEFAULT_SCOPE_HISTORY_SECONDS,
) -> Verdict:
    """Evaluate ``spec`` using evidence in ``[at - lookback, at]`` only."""

    start = at - spec.lookback_seconds
    query = build_query(spec)
    base = dict(
        spec_id=spec.spec_id,
        assumption_id=spec.assumption_id,
        evaluated_at=at,
        window_start=start,
        query=query,
        source=source.describe(),
    )

    def uncertain(reason: ReasonCode, **extra: Any) -> Verdict:
        return Verdict(status=AggregateStatus.UNCERTAIN, reason=reason, **base, **extra)

    try:
        history_start = at - max(scope_history_seconds, spec.lookback_seconds)
        if not source.series_exists(scope_match(spec), history_start, at):
            return uncertain(ReasonCode.SCOPE_NOT_OBSERVED, detail=scope_match(spec))
        raw = source.query_range(query, start, at, spec.step_seconds)
    except QueryError as exc:
        return uncertain(ReasonCode.QUERY_FAILED, detail=str(exc)[:500])

    samples = sorted(
        (float(ts), float(value))
        for ts, value in raw
        if start <= float(ts) <= at and not math.isnan(float(value))
    )
    expected = spec.lookback_seconds // spec.step_seconds + 1
    if not samples:
        return uncertain(ReasonCode.NO_DATA, expected_samples=expected)

    values = [value for _, value in samples]
    coverage = min(1.0, len(samples) / expected)
    # Freshness comes from raw scrape timestamps, not the derived series: rate()
    # and similar functions keep producing values for one range window after
    # the last real scrape, which would hide an outage.
    try:
        raw_times = source.query_range(freshness_query(spec), start, at, spec.step_seconds)
        newest_raw = max((float(v) for _, v in raw_times if math.isfinite(float(v))), default=None)
    except QueryError:
        newest_raw = None
    # Fail closed: without raw scrape timestamps freshness is unknown, so the
    # evidence is treated as stale (a derived series can hide an outage).
    newest_age = at - newest_raw if newest_raw is not None else None  # None = unknown
    stale = newest_age is None or newest_age > spec.max_staleness_seconds
    under_covered = coverage < spec.min_coverage
    runs = _violation_runs(spec, samples)
    longest = max((end - begin + spec.step_seconds for begin, end in runs), default=0.0)
    measured = dict(
        sample_count=len(samples),
        expected_samples=expected,
        coverage=round(coverage, 6),
        newest_sample_age_seconds=newest_age,
        observed_min=min(values),
        observed_max=max(values),
        longest_violation_seconds=longest,
        violation_runs=tuple(runs),
        stale=stale,
        under_covered=under_covered,
    )

    persisted = bool(runs) and (
        spec.persistence_seconds == 0 or longest >= spec.persistence_seconds
    )
    if persisted:
        return Verdict(
            status=AggregateStatus.CONTRADICTED,
            reason=ReasonCode.VIOLATION_PERSISTED,
            **base,
            **measured,
        )
    if stale:
        return uncertain(ReasonCode.STALE, **measured)
    if under_covered:
        return uncertain(ReasonCode.INSUFFICIENT_COVERAGE, **measured)
    reason = ReasonCode.TRANSIENT_EXCURSIONS_ONLY if runs else ReasonCode.WITHIN_BOUND
    return Verdict(status=AggregateStatus.SUPPORTED, reason=reason, **base, **measured)


def _violation_runs(
    spec: AssumptionCheckSpec, samples: list[tuple[float, float]]
) -> list[tuple[float, float]]:
    runs: list[tuple[float, float]] = []
    run_start: float | None = None
    previous: float | None = None
    max_gap = spec.step_seconds * 1.5
    for ts, value in samples:
        violating = not spec.comparator.holds(value, float(spec.threshold))
        contiguous = previous is not None and ts - previous <= max_gap
        if violating:
            if run_start is None or not contiguous:
                if run_start is not None and previous is not None:
                    runs.append((run_start, previous))
                run_start = ts
        elif run_start is not None and previous is not None:
            runs.append((run_start, previous))
            run_start = None
        previous = ts
    if run_start is not None and previous is not None:
        runs.append((run_start, previous))
    return runs
