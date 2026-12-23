"""Deterministic evaluation of an ACS against a metrics source, with abstention.

Decision procedure (``acs-eval-v2``), applied in this order:

1. Query or scope lookup fails             -> UNCERTAIN / QUERY_FAILED
2. No series for the declared scope within ``scope_history_seconds`` before the
   evaluation time (the scope was never observed)  -> UNCERTAIN / SCOPE_NOT_OBSERVED
3. The scope existed, but no usable samples fall in the evaluation window
   (e.g. a telemetry outage)               -> UNCERTAIN / NO_DATA
4. A violation persists >= persistence     -> CONTRADICTED / VIOLATION_PERSISTED
   (a valid counterexample inside the window stands even if coverage is partial
   or the newest sample is stale; the verdict records those flags.)
5. Newest raw scrape older than max staleness -> UNCERTAIN / STALE
   (measured with ``max(timestamp(<scope selector>))``, failing closed)
6. Coverage below min_coverage             -> UNCERTAIN / INSUFFICIENT_COVERAGE
7. Otherwise                               -> SUPPORTED / WITHIN_BOUND, or
   SUPPORTED / TRANSIENT_EXCURSIONS_ONLY when shorter violations occurred.

V2 pairs each derived point with a fresh, advancing scrape. Measure elapsed
time between observations, breaking runs at gaps in either clock. Never
extrapolate an extra step. V1 remains available for the frozen study only.

The application opts into V3. It additionally vetoes support when a
completion of the sampled grid can hide a persistent breach. V1/V2 replay
callers retain their original policies.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Protocol, Sequence

from ..domain import AggregateStatus
from .acs import AssumptionCheckSpec
from .gap_analysis import analyze_grid
from .promql import build_query, freshness_query, scope_match

EVALUATOR_VERSION = "acs-eval-v2"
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
    GAP_DURING_BREACH = "GAP_DURING_BREACH"
    POSSIBLE_HIDDEN_BREACH = "POSSIBLE_HIDDEN_BREACH"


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
    discarded_points: int = 0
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
    grid: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        if self.grid is None:
            data.pop("grid")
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
    legacy_v1: bool = False,
    guard_gaps: bool = False,
    capture: dict[str, Any] | None = None,
) -> Verdict:
    """Evaluate ``spec`` using evidence in ``[at - lookback, at]`` only."""

    if capture is not None:
        capture.clear()
    if guard_gaps and legacy_v1:
        raise ValueError("The grid guard requires advancing raw timestamps")
    start = at - spec.lookback_seconds
    query = build_query(spec)
    base = dict(
        spec_id=spec.spec_id,
        assumption_id=spec.assumption_id,
        evaluated_at=at,
        window_start=start,
        query=query,
        source=source.describe(),
        evaluator_version=("acs-eval-v3" if guard_gaps else
                           "acs-eval-v1" if legacy_v1 else EVALUATOR_VERSION),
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
    if guard_gaps:
        samples = [(t, v) for t, v in samples if math.isfinite(v)]
        # Prometheus serializes seconds to millisecond precision. Reject
        # duplicates or off-grid points instead of silently picking a sign.
        def aligned(points):
            seen = set()
            for t, _ in points:
                i = round((t - start) / spec.step_seconds)
                if (i in seen or not 0 <= i < expected
                        or abs(t - (start + i * spec.step_seconds)) > 0.001):
                    return False
                seen.add(i)
            return True

        if not aligned(samples):
            return uncertain(ReasonCode.QUERY_FAILED, detail="Duplicate or off-grid values")
    if not samples:
        return uncertain(ReasonCode.NO_DATA, expected_samples=expected)

    # Freshness comes from raw scrape timestamps, not the derived series: rate()
    # and similar functions keep producing values for one range window after
    # the last real scrape, which would hide an outage.
    try:
        raw_times = source.query_range(freshness_query(spec), start, at, spec.step_seconds)
        if guard_gaps and not aligned(raw_times):
            return uncertain(ReasonCode.QUERY_FAILED, detail="Duplicate or off-grid timestamps")
        scrapes = {
            float(t): float(v) for t, v in raw_times
            if start <= float(t) <= at and math.isfinite(float(v)) and float(v) <= float(t)
        }
    except QueryError as exc:
        if not legacy_v1:
            return uncertain(ReasonCode.STALE, expected_samples=expected, stale=True,
                             detail=f"Scrape timestamps unavailable: {exc}"[:500])
        scrapes = {}
    newest_raw = max(scrapes.values(), default=None)
    # Fail closed: without raw scrape timestamps freshness is unknown, so the
    # evidence is treated as stale (a derived series can hide an outage).
    newest_age = at - newest_raw if newest_raw is not None else None  # None = unknown
    stale = newest_age is None or newest_age > spec.max_staleness_seconds
    discarded = 0
    if not legacy_v1:
        supported = []
        last_raw = -math.inf
        for ts, value in samples:
            stamp = scrapes.get(ts)
            if (stamp is None or stamp < start or stamp <= last_raw
                    or ts - stamp > min(spec.max_staleness_seconds, 1.5 * spec.step_seconds)):
                continue
            supported.append((ts, value))
            last_raw = stamp
        discarded = len(samples) - len(supported)
        samples = supported
        if not samples:
            return uncertain(ReasonCode.STALE if stale else ReasonCode.INSUFFICIENT_COVERAGE,
                             expected_samples=expected, newest_sample_age_seconds=newest_age,
                             discarded_points=discarded, stale=stale, under_covered=True)
    if guard_gaps:
        trace = ["?"] * expected
        for ts, value in samples:
            i = round((ts - start) / spec.step_seconds)
            trace[i] = "C" if spec.comparator.holds(value, float(spec.threshold)) else "B"
        width = 1 + math.ceil(spec.persistence_seconds / spec.step_seconds)
        base["grid"] = dict(analyze_grid("".join(trace), width), step_seconds=spec.step_seconds)
        if capture is not None and "?" in trace and expected <= 4096:
            # Only accepted values can be replayed. Retain independent raw
            # timestamps too, since even an unpaired scrape affects freshness.
            capture.update(spec=spec.to_dict(), values=samples, stamps=sorted(scrapes.items()))
    values = [value for _, value in samples]
    coverage = min(1.0, len(samples) / expected)
    under_covered = coverage < spec.min_coverage
    runs = _violation_runs(spec, samples, None if legacy_v1 else scrapes)
    longest = max((end - begin + (spec.step_seconds if legacy_v1 else 0)
                   for begin, end in runs), default=0.0)
    measured = dict(
        sample_count=len(samples),
        discarded_points=discarded,
        expected_samples=expected,
        coverage=round(coverage, 6),
        newest_sample_age_seconds=newest_age,
        observed_min=min(values) if math.isfinite(min(values)) else None,
        observed_max=max(values) if math.isfinite(max(values)) else None,
        longest_violation_seconds=longest,
        violation_runs=tuple(runs),
        stale=stale,
        under_covered=under_covered,
    )

    persisted = bool(runs) and (
        spec.persistence_seconds == 0 or longest >= spec.persistence_seconds
    )
    if guard_gaps and persisted and base["grid"]["breach"] != "FORCED":
        return uncertain(ReasonCode.GAP_DURING_BREACH, **measured)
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
    if guard_gaps and base["grid"]["breach"] != "EXCLUDED":
        reason = (ReasonCode.POSSIBLE_HIDDEN_BREACH if base["grid"]["breach"] == "UNRESOLVED"
                  else ReasonCode.GAP_DURING_BREACH)
        return uncertain(reason, **measured)
    if not legacy_v1 and runs:
        # Neither assume a recovery nor count time across a missing interval.
        # If uninterrupted, the observed excursion could have lasted long
        # enough to matter. A compliant observation closes the uncertainty.
        first = None
        for ts, value in samples:
            if spec.comparator.holds(value, float(spec.threshold)):
                first = None
            else:
                first = ts if first is None else first
                if ts - first >= spec.persistence_seconds:
                    return uncertain(ReasonCode.GAP_DURING_BREACH, **measured)
    reason = ReasonCode.TRANSIENT_EXCURSIONS_ONLY if runs else ReasonCode.WITHIN_BOUND
    return Verdict(status=AggregateStatus.SUPPORTED, reason=reason, **base, **measured)


def _violation_runs(
    spec: AssumptionCheckSpec, samples: list[tuple[float, float]], scrapes: dict[float, float] | None
) -> list[tuple[float, float]]:
    runs: list[tuple[float, float]] = []
    run_start: float | None = None
    previous: float | None = None
    max_gap = spec.step_seconds * 1.5

    def record(first: float, last: float) -> None:
        # Use the shorter span so neither timestamp jitter nor a repeated
        # range-vector estimate can manufacture persistence.
        if scrapes is not None:
            last = min(last, first + (scrapes[last] - scrapes[first]))
        runs.append((first, last))

    for ts, value in samples:
        violating = not spec.comparator.holds(value, float(spec.threshold))
        contiguous = previous is not None and ts - previous <= max_gap
        if scrapes is not None and previous is not None:
            contiguous = contiguous and scrapes[ts] - scrapes[previous] <= max_gap
        if violating:
            if run_start is None or not contiguous:
                if run_start is not None and previous is not None:
                    record(run_start, previous)
                run_start = ts
        elif run_start is not None and previous is not None:
            record(run_start, previous)
            run_start = None
        previous = ts
    if run_start is not None and previous is not None:
        record(run_start, previous)
    return runs
