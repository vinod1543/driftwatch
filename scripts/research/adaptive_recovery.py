"""Budget-aware planning on accepted grid signs only. No labels or archive access."""

from __future__ import annotations

from dataclasses import dataclass

from scripts.research.recovery_range import plan_ranges


@dataclass(frozen=True)
class ByteModel:
    """Forecast for two compact JSON matrices. Estimates never authorize overspending."""

    overhead: int = 174
    per_slot: int = 60

    def __post_init__(self):
        if any(type(x) is not int or x < 1 for x in (self.overhead, self.per_slot)):
            raise ValueError("Use positive integer byte estimates")

    def cost(self, interval):
        return self.overhead + self.per_slot * (interval[1] - interval[0] + 1)


DEFAULT_MODEL = ByteModel()


def _pieces(points, pairs, model):
    # Each cut removes a known hole but adds an HTTP pair. Only take net savings.
    cuts = sorted(((points[i] - points[i-1] - 1, i) for i in range(1, len(points))),
                  reverse=True)[:pairs-1]
    boundaries = [0, *sorted(i for gap, i in cuts if gap * model.per_slot > model.overhead),
                  len(points)]
    return [(points[i], points[j-1]) for i, j in zip(boundaries, boundaries[1:], strict=False)]


def decide(current, eligible, spec, pairs, remaining_bytes, model=DEFAULT_MODEL):
    """Choose one paired query. Recalculate from scratch after each response."""
    grid = current["grid"]
    trace, width = grid["trace"], grid["required_points"]
    points = sorted(eligible)
    log = dict(pairs_left=pairs, bytes_left=remaining_bytes,
               pair_overhead=model.overhead, bytes_per_slot=model.per_slot,
               eligible=len(points), stale=current["stale"], options=[])

    def finish(goal, interval=None):
        return dict(log, goal=goal, interval=list(interval) if interval else None,
                    forecast=model.cost(interval) if interval else 0)

    if not points:
        return finish("CANDIDATES_EXHAUSTED")
    if pairs < 1:
        return finish("CALL_LIMIT")
    if remaining_bytes < model.overhead + model.per_slot:
        return finish("ESTIMATED_BYTE_LIMIT")

    last = len(trace)-1
    stale = current["stale"]
    plans = plan_ranges(trace[::-1] if stale else trace, width, spec.min_coverage,
                        [last-i for i in points] if stale else points)
    log["coverage_deficit"] = plans["coverage_deficit"]
    can_refresh = (current["window_start"] + points[-1]*spec.step_seconds
                   >= current["evaluated_at"] - spec.max_staleness_seconds)
    log["fresh_slot_possible"] = can_refresh
    affordable = {}
    for goal in ("all_signs", "both", "breach", "clear"):
        interval = plans[goal]
        if not interval:
            continue
        a, b = interval
        if stale:
            a, b = last-b, last-a
            if goal != "breach":
                if not can_refresh:
                    continue
                b = points[-1]
        inside = [i for i in points if a <= i <= b]
        parts = _pieces(inside, pairs, model)
        cost = sum(model.cost(p) for p in parts)
        log["options"].append(dict(goal=goal, ranges=parts, total=cost))
        if cost <= remaining_bytes:
            affordable[goal] = cost, parts

    # A solved sampled predicate can leave a raw-time check unresolved.
    if plans["breach"] == [] or plans["clear"] == []:
        if stale and plans["clear"] == [] and not can_refresh:
            return finish("NO_FRESH_SLOT")
        return finish("raw-time", (points[-1], points[-1]))
    if not log["options"]:
        return finish("NO_FEASIBLE_GRID_OUTCOME")
    if not affordable:
        return finish("ESTIMATED_BYTE_LIMIT")

    # Prefer arbitrary-sign protection, then both extremes. With spare pairs
    # a much cheaper single-outcome probe may terminate early. Reserve enough
    # bytes and calls to retrieve the original plan even if the probe misses.
    robust = next((k for k in ("all_signs", "both") if k in affordable), None)
    probes = [k for k in ("breach", "clear") if k in affordable]
    probe = min(probes, key=lambda k: affordable[k][0], default=None)
    goal = robust or probe
    if robust and probe:
        full_cost, full_parts = affordable[robust]
        probe_cost, probe_parts = affordable[probe]
        if (len(probe_parts) == 1 and pairs > len(full_parts)
                and full_cost + probe_cost <= remaining_bytes and probe_cost * 2 <= full_cost):
            goal = probe
    _, parts = affordable[goal]
    # Prefer a part that could finish a breach by itself, then a fresh tail.
    breach = plans["breach"]
    if breach and stale:
        breach = [last-breach[1], last-breach[0]]

    def priority(part):
        hits = bool(breach and part[0] <= breach[0] and part[1] >= breach[1])
        return (not hits, not (stale and part[1] == points[-1]), model.cost(part), part[0])

    return finish(goal, min(parts, key=priority))
