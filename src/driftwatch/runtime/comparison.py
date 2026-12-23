"""Controlled lower-is-better comparisons on paired, independently keyed workloads."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from statistics import fmean
from typing import Sequence


@dataclass(frozen=True)
class Observation:
    block: str
    workload: str
    exposure: int
    value: float
    response_digest: str


def compare_reduction(
    before: Sequence[Observation], after: Sequence[Observation], *, expected_blocks: int,
    minimum_reduction: float, seed: int = 20261214,
) -> dict:
    """Estimate mean fractional reduction over matched blocks, not individual requests.

    Input values must be totals at equal exposure. The caller verifies successful
    responses and supplies digests over the ordered request keys and payloads.
    """
    if type(expected_blocks) is not int or not 0 <= minimum_reduction <= 1 or expected_blocks < 2:
        raise ValueError("Require a fractional target and at least two paired blocks")

    def uncertain(reason):
        return {"status": "UNCERTAIN", "reason": reason, "expected_blocks": expected_blocks}

    arms = [{r.block: r for r in rows} for rows in (before, after)]
    if (any(len(arm) != expected_blocks for arm in (*arms, before, after))
            or arms[0].keys() != arms[1].keys()):
        return uncertain("UNPAIRED_BLOCKS")
    effects = []
    for block in sorted(arms[0]):
        a, b = arms[0][block], arms[1][block]
        if (not block or not a.workload or a.workload != b.workload
                or type(a.exposure) is not int or type(b.exposure) is not int or a.exposure <= 0
                or a.exposure != b.exposure):
            return uncertain("WORKLOAD_MISMATCH")
        if not a.response_digest or a.response_digest != b.response_digest:
            return uncertain("RESPONSE_MISMATCH")
        if not all(math.isfinite(x) and x >= 0 for x in (a.value, b.value)) or a.value == 0:
            return uncertain("UNUSABLE_MEASUREMENT")
        effect = 1 - b.value / a.value
        if not math.isfinite(effect):
            return uncertain("UNUSABLE_MEASUREMENT")
        effects.append(effect)
    rng = random.Random(seed)
    distribution = sorted(fmean(rng.choices(effects, k=len(effects))) for _ in range(5000))
    low, high = distribution[125], distribution[4874]
    if low >= minimum_reduction:
        status, reason = "SUPPORTED", "REDUCTION_CONFIRMED"
    elif high < minimum_reduction:
        status, reason = "CONTRADICTED", "BELOW_REQUIRED_REDUCTION"
    else:
        status, reason = "UNCERTAIN", "INTERVAL_CROSSES_TARGET"
    return dict(status=status, reason=reason, target=minimum_reduction, blocks=len(effects),
                mean_reduction=fmean(effects), interval95=[low, high], seed=seed,
                constant_effect=len(set(effects)) == 1, block_reductions=effects)
