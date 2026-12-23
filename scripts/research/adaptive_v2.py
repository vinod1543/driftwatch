"""Opt-in second version. Keep v1, its recordings and the independent kit frozen."""

from __future__ import annotations

import argparse
import json
import math
import statistics
import time
from pathlib import Path

from driftwatch.runtime.archive import Archive, ArchiveStop
from driftwatch.runtime.evaluator import evaluate
from driftwatch.runtime.promql import build_query, freshness_query
from driftwatch.runtime.recovery import Replay
from scripts.research.adaptive_recovery import ByteModel, decide
from scripts.research.compare_recovery import prepare, read_rows
from scripts.research.recovery_experimental import _merge


def estimate(row, grid, overhead=174):
    """Estimate compact JSON pair size using only accepted live observations.

    Each [time,"value"], contributes six punctuation bytes including the comma.
    Matrix framing includes the correction for the last comma in each series.
    """
    start, step = row["start"], grid["step_seconds"]
    widths = []
    for i, sign in enumerate(grid["trace"]):
        if sign == "?":
            continue
        timestamp = float(round(start + step*i, 3))
        raw = start + row["stamps"][i]
        widths.append(12 + 2*len(str(timestamp)) + len(str(row["values"][i])) + len(str(raw)))
    return ByteModel(overhead, statistics.median_high(widths) if widths else 60)


def reserve_coverage(decision, eligible, model, reserve):
    """Protect the selected range against lost coverage on the last affordable pair.

    Consider supersets only. For each extra point count the cheapest contiguous
    extension must end at eligible points. Sliding left tests all such extensions.
    This protects the count, not the signs, scrape timing or availability.
    """
    interval = decision["interval"]
    deficit = decision.get("coverage_deficit", 0)
    if (not interval or not reserve or deficit <= 0
            or decision["goal"] not in ("all_signs", "both", "clear")):
        return
    left, right = interval
    limit = decision["bytes_left"]
    if (decision["pairs_left"] > 1
            and limit - model.cost(interval) >= model.overhead + model.per_slot):
        return
    points = sorted(eligible)
    i, j = points.index(left), points.index(right)
    count = j-i+1
    if count < deficit:  # one piece of a multi-range action
        return
    best = (left, right)
    for size in range(min(len(points), deficit+reserve), count, -1):
        first = max(0, j-size+1)
        last = min(i, len(points)-size)
        options = [(points[k], points[k+size-1]) for k in range(first, last+1)]
        feasible = [x for x in options if model.cost(x) <= limit]
        if feasible:
            best = min(feasible, key=lambda x: (model.cost(x), -x[1]))
            break
    decision.update(original_interval=list(interval), interval=list(best),
                    forecast=model.cost(best), spare_slots=sum(best[0] <= p <= best[1]
                                                             for p in points)-deficit)


def run_v2(row, archive, *, exact_mirror=False, reserve=2, overhead=174, slot_bytes=None):
    """Read an approved observation row and return a separately auditable reassessment."""
    if type(reserve) is not int or not 0 <= reserve <= 8:
        raise ValueError("Use 0 through 8 spare coverage slots")
    spec, frozen, _ = prepare(row)
    snapshot = frozen.get("_snapshot")
    if not snapshot or archive.calls or archive.bytes:
        raise ValueError("A recoverable, uncertain window and unused archive are required")
    began = time.perf_counter()
    current = frozen
    source = Replay(dict(snapshot["values"]), dict(snapshot["stamps"]))
    trace = current["grid"]["trace"]
    step, start = spec.step_seconds, row["start"]
    times = [round(start+i*step, 3) for i in range(len(trace))]
    eligible = {i for i, s in enumerate(trace) if s == "?"}
    if exact_mirror and source.stamps.get(start, start) < start:
        eligible.discard(0)
    model = (estimate(row, current["grid"], overhead) if slot_bytes is None
             else ByteModel(overhead, slot_bytes))
    queries = build_query(spec), freshness_query(spec)
    decisions, requests, accepted = [], [], []
    stop = "CANDIDATES_EXHAUSTED"
    while eligible:
        pairs = (archive.max_calls-archive.calls)//2
        budget = archive.max_bytes-archive.bytes
        if not pairs or not budget:
            stop = "BYTE_LIMIT" if not budget else "CALL_LIMIT"
            break
        choice = decide(current, eligible, spec, pairs, budget, model)
        reserve_coverage(choice, eligible, model, reserve)
        decisions.append(choice)
        if choice["interval"] is None:
            stop = choice["goal"]
            break
        a, b = choice["interval"]
        slots = eligible.intersection(range(a, b+1))
        if not slots or choice["forecast"] > budget:
            raise RuntimeError("Invalid adaptive action")
        eligible.difference_update(slots)
        entry = dict(start=times[a], end=times[b], offset_seconds=a*step,
                     goal=choice["goal"], accepted=0)
        requests.append(entry)
        before = archive.bytes
        try:
            values, stamps = archive.pair(queries, times[a], times[b], step)
            staged, added = _merge(source, values, stamps, times, slots, spec)
        except ArchiveStop as exc:
            stop = str(exc)
            break
        finally:
            choice["charged_bytes"] = archive.bytes-before
        choice["unusable_slots"] = len(slots)-len(added)
        length = b-a+1
        # Sparse or invalid replies would bias the next size forecast downwards.
        if (slot_bytes is None and len(values) == len(stamps) == length
                and len(added) == len(slots)):
            observed = max(1, math.ceil((choice["charged_bytes"]-overhead)/length))
            model = ByteModel(overhead, math.ceil((model.per_slot+observed)/2))
            choice["next_slot_bytes"] = model.per_slot
        if not added:
            continue
        updated = evaluate(spec, staged, frozen["evaluated_at"], guard_gaps=True).to_dict()
        new_trace = updated["grid"]["trace"]
        if (updated["sample_count"] != len(staged.values)
                or any(s != "?" and new_trace[i] != s for i, s in enumerate(trace))):
            raise ValueError("Archive would displace original evidence")
        source, current, trace = staged, updated, new_trace
        entry["accepted"] = len(added)
        accepted.extend(added)
        if current["status"] != "UNCERTAIN":
            stop = "RESOLVED"
            break
    return dict(policy="adaptive-v2", strategy="adaptive_v2", exact_mirror=exact_mirror,
                archive_host=archive.endpoint.hostname, max_calls=archive.max_calls,
                max_bytes=archive.max_bytes, calls=archive.calls, body_bytes=archive.bytes,
                elapsed_ms=round(1000*(time.perf_counter()-began), 3), stop=stop,
                requests=requests, decisions=decisions, recovered=accepted, status=current["status"],
                reason=current["reason"], coverage=current["coverage"], grid=current["grid"],
                longest_violation_seconds=current["longest_violation_seconds"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("windows", type=Path)
    parser.add_argument("--id", required=True)
    parser.add_argument("--archive-url", required=True)
    parser.add_argument("--max-calls", type=int, default=2)
    parser.add_argument("--max-bytes", type=int, default=4096)
    parser.add_argument("--reserve", type=int, default=2, choices=range(9))
    parser.add_argument("--pair-overhead", type=int, default=174)
    parser.add_argument("--slot-bytes", type=int, help="Override automatic calibration")
    parser.add_argument("--exact-mirror", action="store_true")
    args = parser.parse_args()
    row = read_rows(args.windows).get(args.id)
    if row is None:
        parser.error("Unknown observation ID")
    archive = Archive(args.archive_url, max_calls=args.max_calls, max_bytes=args.max_bytes)
    result = run_v2(row, archive, exact_mirror=args.exact_mirror, reserve=args.reserve,
                    overhead=args.pair_overhead, slot_bytes=args.slot_bytes)
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
