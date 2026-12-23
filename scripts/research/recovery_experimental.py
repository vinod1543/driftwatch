"""Opt-in range recovery over a frozen DriftWatch V3 snapshot. No study registration."""

from __future__ import annotations

import argparse
import json
import math
import time
from functools import lru_cache
from itertools import product
from pathlib import Path

from driftwatch.runtime.archive import Archive, ArchiveStop
from driftwatch.runtime.evaluator import evaluate
from driftwatch.runtime.promql import build_query, freshness_query
from driftwatch.runtime.recovery import (
    EXPERIMENTAL_BATCH,
    EXPERIMENTAL_SPAN,
    STRATEGIES,
    Replay,
    recover,
)
from scripts.research.adaptive_recovery import DEFAULT_MODEL, ByteModel, decide
from scripts.research.compare_recovery import prepare, read_rows
from scripts.research.recovery_range import plan_ranges

FROZEN = (*STRATEGIES, EXPERIMENTAL_BATCH, EXPERIMENTAL_SPAN)
EXTRA = ("range_robust", "range_both", "coalesce", "split", "greedy_cover", "minimax",
         "range_fresh")


def partition(points, pairs):
    """Minimum total length cover by at most pairs disjoint intervals."""
    gaps = [(points[i] - points[i-1] - 1, i) for i in range(1, len(points))]
    cuts = sorted(i for gap, i in sorted(gaps, reverse=True)[:pairs-1] if gap)
    bounds = [0, *cuts, len(points)]
    return [(points[i], points[j-1]) for i, j in zip(bounds[:-1], bounds[1:], strict=True)]


def greedy_cover(trace, width, eligible):
    """Choose the gap hitting the most unblocked k-windows, earliest on ties."""
    changes = [0] * (len(trace) + 1)
    last = -1
    for i, sign in enumerate(trace):
        if sign == "C":
            last = i
        if i - last >= width:
            changes[i-width+1] += 1
            changes[i+1] -= 1
    for i in range(1, len(trace)):
        changes[i] += changes[i-1]
    return max(eligible, key=lambda i: (changes[i], -i))


def minimax(trace, width, coverage, eligible, pairs):
    """Exact worst-case sampled decision cost in grid slots for small windows."""
    if len(eligible) > 6 or len(trace) > 64:
        raise ValueError("Minimax supports at most 6 eligible gaps and 64 grid points")
    initial = "".join("x" if s == "?" and i not in eligible else s
                      for i, s in enumerate(trace))
    target = "B" * width

    @lru_cache(maxsize=None)
    def search(state, left):
        if target in state or (target not in state.replace("?", "B").replace("x", "B")
                               and (state.count("B")+state.count("C"))/len(state) >= coverage):
            return 0, None
        ids = [i for i, s in enumerate(state) if s == "?"]
        if not left or not ids:
            return math.inf, None
        best, action = math.inf, None
        for first, a in enumerate(ids):
            for last in range(first, len(ids)):
                b = ids[last]
                cost = b - a + 1
                if cost >= best:
                    break
                worst = 0
                for signs in product("BC", repeat=last-first+1):
                    nxt = list(state)
                    for i, sign in zip(ids[first:last+1], signs, strict=True):
                        nxt[i] = sign
                    worst = max(worst, search("".join(nxt), left-1)[0])
                    if cost + worst >= best:
                        break
                if cost + worst < best:
                    best, action = cost + worst, (a, b)
        return best, action

    try:
        return search(initial, pairs)
    finally:
        search.cache_clear()


def choose_interval(current, eligible, coverage, pairs, method):
    grid = current["grid"]
    trace, width = grid["trace"], grid["required_points"]
    points = sorted(eligible)
    if method == "coalesce":
        end = points[0]
        for i in points[1:]:
            if i - end > 2:
                break
            end = i
        return (points[0], end), "one-slot-hole"
    if method == "split":
        return partition(points, pairs)[0], "minimum-total-length"
    if method == "greedy_cover":
        i = greedy_cover(trace, width, eligible)
        return (i, i), "max-unblocked-windows"
    if method == "minimax":
        _, action = minimax(trace, width, coverage, eligible, pairs)
        if action:
            return action, "minimax"
    plans = plan_ranges(trace, width, coverage, eligible)
    goals = ("all_signs", "both") if method in ("range_robust", "range_fresh") else ("both",)
    for goal in (*goals, "breach", "clear"):
        if plans[goal]:
            if method == "range_fresh" and current["stale"] and goal != "breach":
                # Reverse the grid to break optimal-length ties toward the newest
                # eligible interval, then include the newest gap if necessary.
                # Only actual returned scrape times can satisfy freshness.
                last = len(trace) - 1
                newest = plan_ranges(trace[::-1], width, coverage,
                                     [last-i for i in points])[goal]
                return (last-newest[1], points[-1]), "fresh-" + goal
            return tuple(plans[goal]), goal
    # Sampled objective may already hold while elapsed-time or freshness fails.
    if plans["breach"] == [] or plans["clear"] == []:
        return (points[-1], points[-1]), "raw-time-fallback"
    return None, "no-feasible-sampled-outcome"


def _merge(source, values, stamps, times, slots, spec):
    """Stage a pair atomically. Never displace live evidence or reuse a scrape."""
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
    limit = min(spec.max_staleness_seconds, 1.5 * spec.step_seconds)
    added = []
    for i, t in enumerate(times):
        if t in source.values:
            lower = source.stamps[t]
        elif i in slots and t in values and t in stamps:
            raw = stamps[t]
            if (math.isfinite(values[t]) and times[0] <= raw <= t
                    and lower < raw < bounds[t] and t - raw <= limit):
                added.append([t, values[t], raw])
                lower = raw
    staged = Replay(source.values.copy(), source.stamps.copy())
    for t, v, raw in added:
        staged.values[t], staged.stamps[t] = v, raw
    return staged, added


def run(spec, frozen, archive, method="range_robust", *, exact_mirror=False,
        byte_model=DEFAULT_MODEL):
    """Use existing policies unchanged or opt into the separate experimental runner."""
    if method in FROZEN:
        return recover(spec, frozen, archive, method, exact_mirror=exact_mirror)
    snap = frozen.get("_snapshot")
    if (method not in (*EXTRA, "adaptive") or not snap or snap["spec"] != spec.to_dict()
            or frozen["status"] != "UNCERTAIN" or archive.calls or archive.bytes):
        raise ValueError("Expected an eligible frozen window and a fresh archive")
    began = time.perf_counter()
    source = Replay(dict(snap["values"]), dict(snap["stamps"]))
    if any(len(getattr(source, k)) != len(snap[k]) for k in ("values", "stamps")):
        raise ValueError("Duplicate snapshot times")
    at = frozen["evaluated_at"]
    current = evaluate(spec, source, at, guard_gaps=True).to_dict()
    # Original acquisition may have discarded points before freezing the accepted subset.
    if any(current[k] != frozen.get(k) for k in current if k not in ("source", "discarded_points")):
        raise ValueError("Frozen evidence does not reproduce the assessment")
    start, step = frozen["window_start"], spec.step_seconds
    trace = current["grid"]["trace"]
    times = [round(start + i * step, 3) for i in range(len(trace))]
    if (source.values.keys() - set(times) or source.stamps.keys() - set(times)
            or current["sample_count"] != len(source.values)):
        raise ValueError("Expected accepted observations on the millisecond grid")
    eligible = {i for i, s in enumerate(trace) if s == "?"}
    if exact_mirror and source.stamps.get(times[0], start) < start:
        eligible.discard(0)
    queries = build_query(spec), freshness_query(spec)
    requests, accepted, decisions = [], [], []
    stop = "CANDIDATES_EXHAUSTED"
    while eligible:
        pairs = (archive.max_calls - archive.calls) // 2
        if not pairs or archive.bytes >= archive.max_bytes:
            stop = "BYTE_LIMIT" if archive.bytes >= archive.max_bytes else "CALL_LIMIT"
            break
        if method == "adaptive":
            decision = decide(current, eligible, spec, pairs, archive.max_bytes-archive.bytes,
                              byte_model)
            decisions.append(decision)
            interval, goal = decision["interval"], decision["goal"]
            if interval is None:
                stop = goal
                break
        else:
            interval, goal = choose_interval(current, eligible, spec.min_coverage, pairs, method)
        if interval is None:
            stop = "NO_FEASIBLE_GRID_OUTCOME"
            break
        a, b = interval
        slots = eligible.intersection(range(a, b+1))
        if not slots:
            raise RuntimeError("Planner selected no eligible gap")
        eligible.difference_update(slots)
        entry = dict(start=times[a], end=times[b], offset_seconds=a*step, goal=goal, accepted=0)
        requests.append(entry)
        initial_bytes = archive.bytes
        try:
            values, stamps = archive.pair(queries, times[a], times[b], step)
            staged, added = _merge(source, values, stamps, times, slots, spec)
        except ArchiveStop as exc:
            stop = str(exc)
            break
        finally:
            if method == "adaptive":
                decision["charged_bytes"] = archive.bytes - initial_bytes
        if not added:
            continue
        updated = evaluate(spec, staged, at, guard_gaps=True).to_dict()
        new_trace = updated["grid"]["trace"]
        if (updated["sample_count"] != len(staged.values)
                or any(s != "?" and new_trace[i] != s for i, s in enumerate(trace))):
            raise ValueError("Archive would displace accepted observations")
        source, current, trace = staged, updated, new_trace
        entry["accepted"] = len(added)
        accepted.extend(added)
        if current["status"] != "UNCERTAIN":
            stop = "RESOLVED"
            break
    extra = dict(decisions=decisions) if method == "adaptive" else {}
    return dict(policy="adaptive-v1" if method == "adaptive" else "experimental-range-v1",
                strategy=method, exact_mirror=exact_mirror, **extra,
                archive_host=archive.endpoint.hostname, max_calls=archive.max_calls,
                max_bytes=archive.max_bytes, calls=archive.calls, body_bytes=archive.bytes,
                elapsed_ms=round(1000*(time.perf_counter()-began), 3), stop=stop,
                requests=requests, recovered=accepted, status=current["status"],
                reason=current["reason"], coverage=current["coverage"], grid=current["grid"],
                longest_violation_seconds=current["longest_violation_seconds"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("windows", type=Path, help="DriftWatch windows JSONL")
    parser.add_argument("--id", required=True)
    parser.add_argument("--archive-url", required=True)
    parser.add_argument("--method", choices=(*EXTRA, *FROZEN, "adaptive"), default="range_robust")
    parser.add_argument("--pair-overhead", type=int, default=174, help="Adaptive pair estimate")
    parser.add_argument("--slot-bytes", type=int, default=60, help="Adaptive bytes per grid slot")
    parser.add_argument("--max-calls", type=int, default=2)
    parser.add_argument("--max-bytes", type=int, default=4096)
    parser.add_argument("--exact-mirror", action="store_true")
    args = parser.parse_args()
    rows = read_rows(args.windows)
    if args.id not in rows:
        parser.error("Window ID absent")
    spec, frozen, _ = prepare(rows[args.id])
    if "_snapshot" not in frozen:
        parser.error("No eligible V3 snapshot. Recovery requires an uncertain window with "
                     "accepted data, at least one gap and at most 4096 slots.")
    archive = Archive(args.archive_url, max_calls=args.max_calls, max_bytes=args.max_bytes)
    print(json.dumps(run(spec, frozen, archive, args.method, exact_mirror=args.exact_mirror,
                         byte_model=ByteModel(args.pair_overhead, args.slot_bytes)),
                     allow_nan=False))


if __name__ == "__main__":
    main()
