"""One paired range for an uncertain snapshot. No writes to live evidence."""

from __future__ import annotations

import math
import time
from bisect import bisect_left, bisect_right

from .archive import ArchiveStop
from .evaluator import evaluate
from .promql import build_query, freshness_query
from .recovery import Replay


def plan(trace, width, coverage, stale, capacity):
    """Cover all gaps in every possible sustained run, plus freshness and coverage.

    A compliant point cuts the window. Shorter segments cannot persist even
    with perfect timing. In a longer segment a gap outside the shortest
    sampled witness can still decide whether enough raw time has elapsed.
    """
    gaps = [i for i, s in enumerate(trace) if s == "?"]
    if not gaps or width < 1 or capacity < 1:
        raise ValueError("Expected gaps, positive width and room for a sample")
    n = len(trace)
    needed = 0
    while needed < len(gaps) and (n-len(gaps)+needed)/n < coverage:
        needed += 1
    required = []
    # Each possible witness contributes its first and last missing index.
    # Ends are monotone. This also allows a bounded fallback when the
    # conservative interval is too large for the estimated response budget.
    first, last = [], []
    left = 0
    for right, sign in enumerate(trace + "C"):
        if sign != "C":
            continue
        if right-left >= width:
            lo, hi = bisect_left(gaps, left), bisect_left(gaps, right)
            required.extend(gaps[lo:hi])
            for i in range(left, right-width+1):
                a, b = bisect_left(gaps, i), bisect_left(gaps, i+width)
                if a < b:
                    first.append(gaps[a])
                    last.append(gaps[b-1])
        left = right+1
    if stale:
        required.append(gaps[-1])
    best = None
    fallback = None
    for j, a in enumerate(gaps):
        # For a given left boundary, take the earliest possible right edge.
        k = j + max(1, needed) - 1
        if k < len(gaps) and (not required or a <= required[0]):
            b = max(gaps[k], required[-1] if required else a)
            key = (b-a+1, -b, a)
            if best is None or key < best:
                best = key
        # Count complete and intersected candidate windows. Restrict endpoints
        # to gaps and never inspect a missing value or a hidden timestamp.
        end = bisect_right(gaps, a+capacity-1)-1
        b = gaps[end]
        complete = max(0, bisect_right(last, b)-bisect_left(first, a))
        hit = bisect_right(first, b)-bisect_left(last, a)
        rank = (complete, hit, int(stale and b == gaps[-1]), end-j, a-b, b)
        if fallback is None or rank > fallback[0]:
            fallback = rank, a, b
    if best and best[0] <= capacity:
        return best[2], -best[1], "timed_range"
    return fallback[1], fallback[2], "partial_range"


def timed_recover(spec, original, archive):
    """Attempt one values/timestamps pair. The evaluator alone decides status."""
    snap = original.get("_snapshot")
    if (not snap or snap["spec"] != spec.to_dict() or original["status"] != "UNCERTAIN"
            or archive.calls or archive.bytes):
        raise ValueError("Expected an uncertain snapshot and unused archive")
    began = time.monotonic()
    source = Replay(dict(snap["values"]), dict(snap["stamps"]))
    at, start, step = original["evaluated_at"], original["window_start"], spec.step_seconds
    current = evaluate(spec, source, at, guard_gaps=True).to_dict()
    for key in ("grid", "reason", "status", "evaluator_version", "query", "window_start",
                "spec_id", "assumption_id", "newest_sample_age_seconds", "sample_count"):
        if current.get(key) != original.get(key):
            raise ValueError("Frozen evidence does not reproduce the original assessment")
    grid = current["grid"]
    trace = grid["trace"]
    times = [round(start+i*step, 3) for i in range(len(trace))]
    # Approximate a compact JSON response pair. The actual limit is enforced
    # by Archive, including on incomplete, oversized and malformed replies.
    widths = sorted(12 + 2*len(str(float(t))) + len(str(v)) + len(str(source.stamps[t]))
                    for t, v in source.values.items())
    capacity = max(1, (archive.max_bytes-174)//widths[len(widths)//2])
    a, b, goal = plan(trace, grid["required_points"], spec.min_coverage,
                      current["stale"], capacity)
    record = dict(start=times[a], end=times[b], offset_seconds=a*step, accepted=0, goal=goal)
    accepted = []
    stop = "ONE_RANGE"
    try:
        values, stamps = archive.pair((build_query(spec), freshness_query(spec)),
                                      times[a], times[b], step)
        for old, incoming in ((source.values, values), (source.stamps, stamps)):
            if any(t in old and old[t] != v for t, v in incoming.items()):
                raise ArchiveStop("CONFLICT")
        upper = math.inf
        bounds = {}
        for t in reversed(times):
            if t in source.values:
                upper = source.stamps[t]
            else:
                bounds[t] = upper
        lower = -math.inf
        for i, t in enumerate(times):
            if t in source.values:
                lower = source.stamps[t]
            elif a <= i <= b and t in values and t in stamps:
                raw = stamps[t]
                if (math.isfinite(values[t]) and start <= raw <= t and lower < raw < bounds[t]
                        and t-raw <= min(spec.max_staleness_seconds, 1.5*step)):
                    accepted.append([t, values[t], raw])
                    source.values[t], source.stamps[t] = values[t], raw
                    lower = raw
        if accepted:
            record["accepted"] = len(accepted)
            current = evaluate(spec, source, at, guard_gaps=True).to_dict()
            if (current["sample_count"] != len(source.values)
                    or any(s != "?" and current["grid"]["trace"][i] != s
                           for i, s in enumerate(trace))):
                raise ValueError("Archive would displace original evidence")
            if current["status"] != "UNCERTAIN":
                stop = "RESOLVED"
    except ArchiveStop as exc:
        stop = str(exc)
    return dict(policy="timed-range-v1", strategy="timed_range", exact_mirror=False,
                archive_host=archive.endpoint.hostname, max_calls=archive.max_calls,
                max_bytes=archive.max_bytes, calls=archive.calls, body_bytes=archive.bytes,
                elapsed_ms=round(1000*(time.monotonic()-began), 3), stop=stop,
                requests=[record], recovered=accepted, status=current["status"],
                reason=current["reason"], coverage=current["coverage"], grid=current["grid"],
                longest_violation_seconds=current["longest_violation_seconds"])
