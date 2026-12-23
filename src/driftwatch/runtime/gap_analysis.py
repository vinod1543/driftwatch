"""Exact sensitivity of one sampled persistence predicate to missing values.

The alphabet represents accepted derived points, after raw time checks.
No interpolation or imputation. The model allows each unknown point to take
either sign independently. All positions in a plan have to take the stated
sign. A plan is neither a prediction nor a guarantee of retrievability.
"""

from __future__ import annotations

from typing import Any


def _fewest(trace: str, width: int, target: str, forbidden: str) -> list[int] | None:
    """Fewest target positions in any width-sized interval avoiding forbidden."""
    best, start = width + 1, None
    count = blockers = 0
    for i, sign in enumerate(trace):
        count += sign == target
        blockers += sign == forbidden
        if i >= width:
            count -= trace[i - width] == target
            blockers -= trace[i - width] == forbidden
        if i + 1 >= width and not blockers and count < best:
            best, start = count, i + 1 - width
    if start is None:
        return None
    return [j for j in range(start, start + width) if trace[j] == target]


def _hit(trace: str, width: int, target: str, blocker: str) -> list[int] | None:
    """Pierce all unblocked intervals at allowed points, in right-end order.

    On the first uncovered interval any solution must pick an eligible point.
    Replacing it with the rightmost one preserves coverage of later intervals.
    """
    last, eligible = -1, -1
    chosen = []
    for i, sign in enumerate(trace):
        if sign == target:
            eligible = i
        if sign == blocker:
            last = i
        if i - last >= width:
            if eligible <= i - width:
                return None
            last = eligible
            chosen.append(last)
    return chosen


def analyze_grid(trace: str, width: int) -> dict[str, Any]:
    """Return zero-based positions. C = compliant, B = breach, ? = unknown.

    Empty plan means established. None means impossible given known points.
    Loss means converting observed points to unknown, holding all others fixed.
    """
    if type(width) is not int or width < 1 or not trace or set(trace) - set("CB?"):
        raise ValueError("Expected a positive width and nonempty C/B/? trace")
    breach = _fewest(trace, width, "?", "C")
    clear = _hit(trace, width, "?", "C")
    if breach == []:
        status = "FORCED"
        # One erased breach point per disjoint confirmed interval suffices.
        loss = _hit(trace.replace("?", "C"), width, "B", "C")
    elif clear == []:
        status = "EXCLUDED"
        loss = _fewest(trace, width, "C", "")
    else:
        status, loss = "UNRESOLVED", []
    return dict(
        model="sample-grid-v1", trace=trace, required_points=width, breach=status,
        if_all_breaching=breach, if_all_compliant=clear, erase_to_unresolve=loss,
    )


def explain(plan: dict[str, Any]) -> list[str]:
    """Translate index sets into offsets without claiming a raw time verdict."""
    def offsets(indices: list[int]) -> str:
        shown = ", ".join(str(i * plan["step_seconds"]) for i in indices[:12])
        return shown + (", ..." if len(indices) > 12 else "")

    lines = [
        f"Sampled breach: {plan['breach'].lower()} at {plan['required_points']} consecutive points.",
        "Offsets are seconds from the window start. Raw timing and coverage still apply.",
    ]
    if plan["breach"] == "UNRESOLVED":
        for key, sign, outcome in [
            ("if_all_breaching", "over the limit in the violating direction", "confirm"),
            ("if_all_compliant", "within the limit", "exclude"),
        ]:
            ids = plan[key]
            lines.append(f"Minimum to {outcome} a sampled breach if all are {sign}: "
                         f"{len(ids)} point(s) at {offsets(ids)} s.")
    elif plan["erase_to_unresolve"]:
        ids = plan["erase_to_unresolve"]
        lines.append(f"Smallest loss that makes the sampled breach uncertain: "
                     f"{len(ids)} point(s) at {offsets(ids)} s.")
    return lines
