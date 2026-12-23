"""Budgeted historical reassessment. No writes to the monitoring stream."""

from __future__ import annotations

import time
from dataclasses import dataclass

from .acs import AssumptionCheckSpec
from .archive import Archive, ArchiveStop
from .evaluator import evaluate
from .promql import build_query, freshness_query

STRATEGIES = ("selective", "chronological", "nearest", "full")
EXPERIMENTAL_BATCH = "selective_batch"
EXPERIMENTAL_SPAN = "span"


@dataclass
class Replay:
    """A previously observed scope. The two series have independent gaps."""

    values: dict[float, float]
    stamps: dict[float, float]

    def describe(self):
        return "frozen-window"

    def series_exists(self, match, start, end):
        return True

    def query_range(self, query, start, end, step):
        return list((self.stamps if query.startswith("max(timestamp(") else self.values).items())


def freeze(spec: AssumptionCheckSpec, source, at: float) -> dict:
    capture = {}
    detail = evaluate(spec, source, at, guard_gaps=True, capture=capture).to_dict()
    if detail["status"] == "UNCERTAIN" and capture:
        detail["_snapshot"] = capture
    return detail


def choose(grid: dict, remaining: set[int], strategy: str) -> int:
    """Use only the current grid. Break ties by earliest offset."""
    trace = grid["trace"]
    if strategy == "chronological":
        return min(remaining)
    if strategy == "nearest":
        # Two sweeps find each gap's nearest known violation.
        distance = [len(trace)] * len(trace)
        for order in (range(len(trace)), reversed(range(len(trace)))):
            d = len(trace)
            for i in order:
                d = 0 if trace[i] == "B" else min(d + 1, len(trace))
                distance[i] = min(distance[i], d)
        return min(remaining, key=lambda i: (distance[i], i))
    if grid["breach"] != "UNRESOLVED":
        return max(remaining)  # newest first for coverage and freshness
    confirm = set(grid["if_all_breaching"])
    exclude = set(grid["if_all_compliant"])
    # Count how many still-possible breach intervals one compliant
    # observation would rule out. Difference array keeps this linear.
    width = grid["required_points"]
    hits = [0] * (len(trace) + 1)
    last_clear = -1
    for i, sign in enumerate(trace):
        if sign == "C":
            last_clear = i
        if i - last_clear >= width:
            hits[i - width + 1] += 1
            hits[i + 1] -= 1
    for i in range(1, len(trace)):
        hits[i] += hits[i - 1]
    return min(remaining, key=lambda i: (
        -(int(i in confirm) + int(i in exclude)), -hits[i], i
    ))


def batch_slots(grid: dict, remaining: set[int], min_coverage: float) -> list[int]:
    """Exploratory policy. Merge adjacent gaps only when one point cannot suffice.

    Any contradiction needs at least the minimum sign-confirming set. Support
    needs both a compliant hitting set and enough new points to pass coverage.
    These requirements may overlap. Raw timing can make either answer harder.
    """
    pivot = choose(grid, remaining, "selective")
    n = len(grid["trace"])
    accepted = n - grid["trace"].count("?")
    needed = 0
    while (accepted + needed) / n < min_coverage:
        needed += 1
    breach = grid["if_all_breaching"]
    clear = grid["if_all_compliant"]
    to_confirm = n + 1 if breach is None else len(breach)
    to_exclude = n + 1 if clear is None else max(needed, len(clear))
    count = max(1, min(to_confirm, to_exclude))
    first = last = pivot
    while last - first + 1 < count:
        if first - 1 in remaining:
            first -= 1
        elif last + 1 in remaining:
            last += 1
        else:
            break
    return list(range(first, last + 1))


def recover(spec: AssumptionCheckSpec, original: dict, archive: Archive,
            strategy: str = "selective", *, exact_mirror: bool = False) -> dict:
    """Re-run V3 after each read. Preserve every previously accepted observation."""
    snapshot = original.get("_snapshot")
    if (strategy not in (*STRATEGIES, EXPERIMENTAL_BATCH, EXPERIMENTAL_SPAN) or archive.calls or not snapshot
            or snapshot["spec"] != spec.to_dict() or original["status"] != "UNCERTAIN"):
        raise ValueError("An eligible frozen verdict and unused archive budget are required")
    start, at, step = original["window_start"], original["evaluated_at"], spec.step_seconds
    queries = build_query(spec), freshness_query(spec)
    source = Replay(dict(snapshot["values"]), dict(snapshot["stamps"]))
    current = evaluate(spec, source, at, guard_gaps=True).to_dict()
    for key in ("grid", "reason", "status", "evaluator_version", "query", "window_start",
                "spec_id", "assumption_id", "newest_sample_age_seconds", "sample_count"):
        if current.get(key) != original.get(key):
            raise ValueError("Frozen evidence does not reproduce the original assessment")
    trace = current["grid"]["trace"]
    remaining = {i for i, sign in enumerate(trace) if sign == "?"}
    # An exact replica cannot turn a known pre-window scrape into fresh data.
    # Only use this shortcut when the archive stores the same raw samples.
    if exact_mirror and source.stamps.get(start, start) < start:
        remaining.discard(0)
    log, accepted = [], []
    began = time.monotonic()
    stop = "CANDIDATES_EXHAUSTED"
    while remaining:
        if archive.calls + 2 > archive.max_calls or archive.bytes >= archive.max_bytes:
            stop = "BYTE_LIMIT" if archive.bytes >= archive.max_bytes else "CALL_LIMIT"
            break
        if strategy == "full":
            slots = sorted(remaining)
            left, right = start, at
        else:
            if strategy == EXPERIMENTAL_SPAN:
                slots = sorted(remaining)
            elif strategy == EXPERIMENTAL_BATCH:
                slots = batch_slots(current["grid"], remaining, spec.min_coverage)
            else:
                slots = [choose(current["grid"], remaining, strategy)]
            left = round(start + slots[0] * step, 3)
            right = round(start + slots[-1] * step, 3)
        remaining.difference_update(slots)
        record = dict(start=left, end=right, offset_seconds=round(left - start, 3), accepted=0)
        log.append(record)
        try:
            values, stamps = archive.pair(queries, left, right, step)
        except ArchiveStop as exc:
            stop = str(exc)
            break
        if strategy in ("full", EXPERIMENTAL_SPAN) and any(
            values.get(t, v) != v or stamps.get(t, source.stamps[t]) != source.stamps[t]
            for t, v in source.values.items()
        ):
            stop = "CONFLICT"
            break
        # Bound each insertion by its nearest already accepted scrapes.
        # A repeated scrape must never displace a later original observation.
        right_stamp = [float("inf")] * len(trace)
        upper = float("inf")
        for j in reversed(range(len(trace))):
            t = round(start + j * step, 3)
            right_stamp[j] = upper
            if t in source.values:
                upper = source.stamps[t]
        lower = -float("inf")
        for j in range(slots[-1] + 1):
            t = round(start + j * step, 3)
            if t in source.values:
                lower = source.stamps[t]
            elif slots[0] <= j and t in values and t in stamps:
                raw = stamps[t]
                if (start <= raw <= t and lower < raw < right_stamp[j]
                        and t - raw <= min(spec.max_staleness_seconds, 1.5 * step)):
                    source.values[t], source.stamps[t] = values[t], raw
                    lower = raw
                    accepted.append([t, values[t], raw])
                    record["accepted"] += 1
        if record["accepted"]:
            updated = evaluate(spec, source, at, guard_gaps=True).to_dict()
            new_trace = updated["grid"]["trace"]
            if (updated["sample_count"] != len(source.values)
                    or any(c != "?" and new_trace[j] != c for j, c in enumerate(trace))):
                raise ValueError("Archive would displace existing evidence")
            current, trace = updated, new_trace
            if current["status"] != "UNCERTAIN":
                stop = "RESOLVED"
                break
    return dict(policy="recovery-v1", strategy=strategy, exact_mirror=exact_mirror,
                archive_host=archive.endpoint.hostname,
                max_calls=archive.max_calls, max_bytes=archive.max_bytes, calls=archive.calls,
                body_bytes=archive.bytes, elapsed_ms=round(1000 * (time.monotonic() - began), 3),
                stop=stop, requests=log, recovered=accepted, status=current["status"],
                reason=current["reason"], coverage=current["coverage"], grid=current["grid"],
                longest_violation_seconds=current["longest_violation_seconds"])
