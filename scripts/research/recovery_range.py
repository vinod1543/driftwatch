"""Offline conditional range planning for DriftWatch sampled grids. No archive I/O."""

from __future__ import annotations

import argparse
import json
from collections import deque
from collections.abc import Iterable


def _coverage_deficit(total: int, accepted: int, minimum: float) -> int:
    # Match the evaluator's division, including 7 / 100 == 0.07.
    extra = 0
    while (accepted + extra) / total < minimum:
        extra += 1
    return extra


def _essential_bounds(
    trace: str, width: int, available: list[bool]
) -> tuple[int, int] | None:
    """Hull of gaps in inclusion-minimal breach witnesses, or None if blocked.

    Caller handles an already forced breach. (-1, -1) means no witness.
    """
    n = len(trace)
    ends = [n] * n
    missing: deque[int] = deque()
    inaccessible = [0]
    last_clear = -1
    for i, sign in enumerate(trace):
        inaccessible.append(inaccessible[-1] + int(sign == "?" and not available[i]))
        if sign == "C":
            last_clear = i
        if sign == "?":
            missing.append(i)
        if missing and missing[0] <= i - width:
            missing.popleft()
        if i - last_clear >= width and missing:
            ends[missing[0]] = min(ends[missing[0]], missing[-1])

    left = right = -1
    smallest = n
    for i in reversed(range(n)):
        if ends[i] < smallest:
            smallest = ends[i]
            if inaccessible[smallest + 1] != inaccessible[i]:
                return None
            left, right = i, max(smallest, right)
    return left, right


def plan_ranges(
    trace: str, width: int, min_coverage: float, remaining: Iterable[int] | None = None
) -> dict:
    """Shortest inclusive range per conditional goal. [] needs no read, None is infeasible.

    B/C are already accepted. Only remaining ? positions can be recovered.
    'both' must allow either outcome under its own uniform sign assignment.
    'all_signs' must decide even for arbitrary mixed returns. Every eligible
    gap in the range must return an accepted sign. Length includes known points.
    """
    if not isinstance(trace, str) or not trace or set(trace) - set("CB?"):
        raise ValueError("Expected a nonempty B/C/? grid")
    if type(width) is not int or width < 1:
        raise ValueError("Width must be a positive integer")
    if type(min_coverage) not in (float, int) or not 0 <= min_coverage <= 1:
        raise ValueError("Expected coverage between 0 and 1")
    n = len(trace)
    available = [s == "?" for s in trace]
    if remaining is not None:
        available = [False] * n
        for i in remaining:
            if type(i) is not int or not 0 <= i < n or trace[i] != "?" or available[i]:
                raise ValueError("Remaining positions must be distinct in-range unknowns")
            available[i] = True

    points = [i for i, ok in enumerate(available) if ok]
    accepted = n - trace.count("?")
    deficit = _coverage_deficit(n, accepted, min_coverage)
    # For each possible first missing position, store the earliest last
    # missing position of a breach witness. n is an unreachable sentinel.
    ends = [n] * n
    active: deque[int] = deque()
    blockers = unavailable = 0
    forced = False
    last_start, first_end = n, -1
    can_clear = True
    for i, sign in enumerate(trace):
        blockers += sign == "C"
        unavailable += sign == "?" and not available[i]
        if available[i]:
            active.append(i)
        if i >= width:
            old = i - width
            blockers -= trace[old] == "C"
            unavailable -= trace[old] == "?" and not available[old]
            if available[old]:
                active.popleft()
        if i + 1 < width or blockers:
            continue
        if not active:
            can_clear = False
            forced |= unavailable == 0
        else:
            last_start = min(last_start, active[-1])
            first_end = max(first_end, active[0])
            if not unavailable:
                ends[active[0]] = min(ends[active[0]], active[-1])

    # For a chosen left endpoint, any witness starting at or after it works.
    for i in range(n - 2, -1, -1):
        ends[i] = min(ends[i], ends[i + 1])

    hull = None if forced else _essential_bounds(trace, width, available)
    best: dict[str, tuple[int, int, int]] = {}

    def consider(goal: str, left: int, right: int) -> None:
        if right < n:
            choice = (right - left + 1, left, right)
            if goal not in best or choice < best[goal]:
                best[goal] = choice

    for rank, left in enumerate(points):
        breach_end = ends[left]
        clear_end = n
        last_rank = rank + max(1, deficit) - 1
        if can_clear and left <= last_start and last_rank < len(points):
            clear_end = max(points[last_rank], first_end)
        consider("breach", left, breach_end)
        consider("clear", left, clear_end)
        consider("both", left, max(breach_end, clear_end))
        if hull is not None and (hull[0] == -1 or left <= hull[0]):
            consider("all_signs", left, max(hull[1], clear_end))

    def interval(goal: str) -> list[int] | None:
        return list(best[goal][1:]) if goal in best else None

    already_clear = can_clear and first_end == -1 and deficit == 0
    return {
        "model": "conditional-grid-range-v1",
        "coverage_deficit": deficit,
        "breach": [] if forced else interval("breach"),
        "clear": [] if already_clear else interval("clear"),
        "both": interval("both"),
        "all_signs": [] if forced or already_clear else interval("all_signs"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", help="Accepted violating B, compliant C and missing ?")
    parser.add_argument("width", type=int, help="Required consecutive grid positions")
    parser.add_argument("min_coverage", type=float)
    parser.add_argument("--remaining", type=int, nargs="*", help="Eligible zero-based gap indices")
    args = parser.parse_args()
    try:
        result = plan_ranges(args.trace, args.width, args.min_coverage, args.remaining)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
