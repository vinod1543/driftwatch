"""Reference outcomes for a benchmark case, independent of every evaluated method.

Two references are derived per case (see the research strategy, section 3):

``scenario_truth``  what actually happened, from the load generator's own
    completed-request records. Computed under three readings of a rate bound
    (10 s, 60 s and 300 s rolling means). HOLDS or VIOLATED only
    when all readings agree; otherwise AMBIGUOUS (reported, not scored).

``warranted_status``  what the evidence that existed justified, from the truth
    and the controller's telemetry-availability log, using fixed reference
    tolerances (``REFERENCE``). Scenarios are designed so these tolerances are not
    close to deciding any case.

Version ``truth-v3`` (protocol-v4: each reading applies the policy persistence rule;
counts by request start time; shortest reading 10 s).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence

TRUTH_VERSION = "truth-v3"
READINGS = (10, 60, 300)  # rolling-mean widths in seconds (protocol-v3)
from .policy import REFERENCE  # noqa: E402  (shared with every method)


@dataclass(frozen=True)
class CaseTruth:
    scenario_truth: str  # HOLDS | VIOLATED | AMBIGUOUS
    warranted_status: str  # SUPPORTED | CONTRADICTED | UNCERTAIN | AMBIGUOUS
    readings: dict[int, bool]  # reading -> violated?
    observable_fraction: float
    unobserved_at_end_seconds: float
    observable_violation_seconds: int
    truth_version: str = TRUTH_VERSION


def rolling_violation(counts: Sequence[float], width: int, threshold: float, upper: bool) -> list[bool]:
    """Per-second flags: rolling mean over ``width`` seconds breaches the bound."""

    flags, total = [], 0.0
    for i, value in enumerate(counts):
        total += value
        if i >= width:
            total -= counts[i - width]
        if i + 1 < width:
            flags.append(False)
            continue
        mean = total / width
        flags.append(mean > threshold if upper else mean < threshold)
    return flags


def longest_run(flags: Iterable[bool]) -> int:
    best = current = 0
    for flag in flags:
        current = current + 1 if flag else 0
        best = max(best, current)
    return best


def derive(
    *,
    counts: Sequence[float],
    window_start: int,
    threshold: float,
    upper: bool,
    unobserved: Sequence[tuple[float, float]] = (),
    reference: Mapping[str, float] = REFERENCE,
) -> CaseTruth:
    """Derive both references for a window of per-second in-scope request counts.

    ``counts[i]`` is the number of completed in-scope requests in second
    ``window_start + i``. ``unobserved`` lists [start, end) unix intervals in which
    the in-scope telemetry target was withdrawn.
    """

    n = len(counts)
    if n == 0:
        raise ValueError("empty truth window")
    readings = {}
    persist = reference["persistence_seconds"]
    for width in READINGS:
        # The policy's persistence rule is part of the claim: a reading counts as a
        # violation only if it breaches continuously for >= persistence seconds.
        readings[width] = longest_run(rolling_violation(counts, width, threshold, upper)) >= persist
    breach = rolling_violation(counts, 60, threshold, upper)
    return _decide(readings, breach, n, window_start, unobserved, reference)


def _decide(
    readings: dict[int, bool],
    breach: Sequence[bool],
    n: int,
    window_start: int,
    unobserved: Sequence[tuple[float, float]],
    reference: Mapping[str, float],
) -> CaseTruth:
    """Shared rule: truth from agreement of readings; warranted status from what was observable."""

    if all(readings.values()):
        truth = "VIOLATED"
    elif not any(readings.values()):
        truth = "HOLDS"
    else:
        truth = "AMBIGUOUS"

    observed = [True] * n
    for begin, end in unobserved:
        for i in range(max(0, int(begin) - window_start), min(n, int(end) - window_start)):
            observed[i] = False
    observable_fraction = sum(observed) / n
    trailing = 0
    for flag in reversed(observed):
        if flag:
            break
        trailing += 1

    # A violation is observable where the 60 s reading breaches while telemetry exists.
    observable_violation = longest_run(b and o for b, o in zip(breach, observed, strict=True))

    if truth == "AMBIGUOUS":
        warranted = "AMBIGUOUS"
    elif truth == "VIOLATED" and observable_violation >= reference["persistence_seconds"]:
        warranted = "CONTRADICTED"
    elif (
        trailing > reference["max_staleness_seconds"]
        or observable_fraction < reference["min_coverage"]
        or truth == "VIOLATED"
    ):
        warranted = "UNCERTAIN"
    else:
        warranted = "SUPPORTED"
    return CaseTruth(
        scenario_truth=truth,
        warranted_status=warranted,
        readings=readings,
        observable_fraction=round(observable_fraction, 4),
        unobserved_at_end_seconds=float(trailing),
        observable_violation_seconds=observable_violation,
    )


RATIO_WIDTHS = (10, 60, 300)


def rolling_ratio_violation(
    errors: Sequence[float], totals: Sequence[float], width: int, threshold: float
) -> list[bool]:
    """Per-second flags: error share over the last ``width`` seconds exceeds the bound."""

    flags, err_sum, tot_sum = [], 0.0, 0.0
    for i, (e, t) in enumerate(zip(errors, totals, strict=True)):
        err_sum, tot_sum = err_sum + e, tot_sum + t
        if i >= width:
            err_sum -= errors[i - width]
            tot_sum -= totals[i - width]
        flags.append(i + 1 >= width and tot_sum > 0 and err_sum / tot_sum > threshold)
    return flags


def derive_ratio(
    *,
    server_errors: Sequence[float],
    all_failures: Sequence[float],
    totals: Sequence[float],
    window_start: int,
    threshold: float,
    unobserved: Sequence[tuple[float, float]] = (),
    reference: Mapping[str, float] = REFERENCE,
) -> CaseTruth:
    """References for an upper bound on the failure share (e.g. "errors stay under 1%").

    Readings cross two failure definitions (HTTP 5xx only; 5xx plus no-response) with
    three widths (10/60/300 s); keys are encoded as width (5xx) and -width (all).
    """

    n = len(totals)
    if n == 0:
        raise ValueError("empty truth window")
    readings: dict[int, bool] = {}
    persist = reference["persistence_seconds"]
    for width in RATIO_WIDTHS:
        readings[width] = longest_run(rolling_ratio_violation(server_errors, totals, width, threshold)) >= persist
        readings[-width] = longest_run(rolling_ratio_violation(all_failures, totals, width, threshold)) >= persist
    breach = rolling_ratio_violation(server_errors, totals, 60, threshold)
    return _decide(readings, breach, n, window_start, unobserved, reference)


LATENCY_READINGS = ((0.95, 10), (0.95, 60), (0.95, 300), (0.99, 10), (0.99, 60), (0.99, 300))


def _quantile(sorted_values: Sequence[float], q: float) -> float:
    index = min(len(sorted_values) - 1, max(0, int(round(q * (len(sorted_values) - 1)))))
    return sorted_values[index]


def rolling_quantile_violation(
    durations: Sequence[Sequence[float]], width: int, q: float, threshold: float
) -> list[bool]:
    """Per-second flags: the q-quantile of request durations over the last ``width`` s exceeds the bound."""

    flags = []
    for i in range(len(durations)):
        if i + 1 < width:
            flags.append(False)
            continue
        window = sorted(d for second in durations[i + 1 - width : i + 1] for d in second)
        flags.append(bool(window) and _quantile(window, q) > threshold)
    return flags


def derive_latency(
    *,
    durations: Sequence[Sequence[float]],
    window_start: int,
    threshold: float,
    unobserved: Sequence[tuple[float, float]] = (),
    reference: Mapping[str, float] = REFERENCE,
) -> CaseTruth:
    """References for an upper bound on response time (seconds), e.g. "responses under 1 s".

    ``durations[i]`` lists the response times (seconds) of requests SENT in second
    ``window_start + i``, from the load generator's own records. Readings cross the
    95th/99th percentile with 10/60/300 s windows; keys encode q*100 and width.
    """

    persist = reference["persistence_seconds"]
    readings: dict[int, bool] = {}
    for q, width in LATENCY_READINGS:
        flags = rolling_quantile_violation(durations, width, q, threshold)
        readings[int(q * 100) * 1000 + width] = longest_run(flags) >= persist
    breach = rolling_quantile_violation(durations, 60, 0.95, threshold)
    return _decide(readings, breach, len(durations), window_start, unobserved, reference)
