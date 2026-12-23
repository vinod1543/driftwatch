"""Independent evidence checks and paired summaries for the replication operator.

No imports from the monitoring engine. This checks sufficient evidence for a
definite label. It makes no claim that human labels or blocks are independent.
"""

import math
import operator
from collections import Counter
from fractions import Fraction
from statistics import median

PRIMARY = ("selective_batch", "span")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_evidence(case, outcome):
    """Return a warranted label using just live readings and bought observations."""
    spec = case["spec"]
    start = case["start"]
    step, duration = spec["step_seconds"], spec["persistence_seconds"]
    stale = spec["max_staleness_seconds"]
    condition = {"<=": operator.le, ">=": operator.ge, "<": operator.lt, ">": operator.gt}[spec["comparator"]]
    n = len(case["values"])
    end = start + spec["lookback_seconds"]
    points, valid_times = {}, {}
    last = -math.inf
    for i, (value, raw) in enumerate(zip(case["values"], case["stamps"], strict=True)):
        t = start + step * i
        if raw is None or start + raw > t:
            continue
        valid_times[i] = start + raw
        if (value is not None and start <= start + raw and last < start + raw
                and t - (start + raw) <= min(stale, step * 1.5)):
            points[i] = (value, start + raw)
            last = start + raw
    reads = outcome.get("requests", [])
    recovered = outcome.get("recovered", [])
    require(sum(q["accepted"] for q in reads) == len(recovered), "Missing acceptance log")
    require(len(reads) <= outcome["calls"] <= 2 * len(reads), "Inconsistent request count")
    for t, value, stamp in recovered:
        i = round((t-start) / step)
        require(0 <= i < n and i not in points and abs(t-start-i*step) < 0.001, "Invalid replacement")
        require(start <= stamp <= t and t-stamp <= min(stale, step * 1.5), "Stale recovery")
        require(any(q["start"] <= t <= q["end"] and q["accepted"] for q in reads), "Unread evidence")
        points[i], valid_times[i] = (value, stamp), stamp
    require(len(points) > 0, "No usable original observations")
    times = [points[i][1] for i in sorted(points)]
    require(all(x < y for x, y in zip(times, times[1:], strict=False)), "Scrape reused or reordered")
    # A compliant point blocks all breach intervals containing it. Unknown
    # values can all be breaching in the sampled completion model.
    possible = 0
    hidden = False
    first = None
    for i in range(n):
        if i in points and condition(points[i][0], spec["threshold"]):
            possible, first = 0, None
            continue
        possible += 1
        hidden |= (possible - 1) * step >= duration
        if i not in points:
            first = None
            continue
        if first is None or points[i][1] - points[i-1][1] > step * 1.5:
            first = i
        if (i-first) * step >= duration and points[i][1] - points[first][1] >= duration:
            return "CONTRADICTED"
    if hidden or len(points) / n < spec["min_coverage"] or end - max(valid_times.values()) > stale:
        return "UNCERTAIN"
    return "SUPPORTED"


def _cdf(n, k, p):
    return math.fsum(math.comb(n, j) * p**j * (1-p)**(n-j) for j in range(k+1))


def _invert(n, k, target):
    lo, hi = 0.0, 1.0
    for _ in range(65):
        mid = (lo + hi) / 2
        if _cdf(n, k, mid) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def exact_sign(differences):
    """Conditional two-sided test and equal-tailed Clopper-Pearson interval."""
    wins = sum(d > 0 for d in differences)
    losses = sum(d < 0 for d in differences)
    n = wins + losses
    require(len(differences) <= 500, "This implementation supports at most 500 blocks")
    result = dict(wins=wins, losses=losses, ties=len(differences)-n,
                  median_gain=float(median(differences)) if differences else None,
                  conditional_win_rate=None, exact_p=None, conditional_win_ci95=None)
    if n:
        result.update(
            conditional_win_rate=wins / n,
            exact_p=min(1.0, 2 * _cdf(n, min(wins, losses), 0.5)),
            conditional_win_ci95=[
                _invert(n, wins-1, 0.975) if wins else 0,
                _invert(n, wins, 0.025) if losses else 1,
            ],
        )
    return result


def agreement(left, right, field):
    n = len(left)
    require(n and left.keys() == right.keys(), "Reviewer sets differ")
    a, b = (Counter(row[field] for row in rows.values()) for rows in (left, right))
    observed = sum(left[k][field] == right[k][field] for k in left) / n
    expected = sum(a[x] * b[x] for x in a) / (n*n)
    return dict(n=n, observed=observed, kappa=(observed-expected)/(1-expected) if expected < 1 else None)


def aggregate(plan, trials, refs):
    """All scheduled attempts stay in the denominator. Equal block and budget weights."""
    primary, comparator = PRIMARY
    by_block, by_budget = {}, {}
    planned = {c["id"]: c["block"] for c in plan["cases"]}
    require(trials.keys() == refs.keys() == planned.keys(), "Missing cases")
    for block in sorted(set(planned.values())):
        ids = [i for i in planned if planned[i] == block]
        scores = Counter()
        for i in ids:
            require(len(trials[i]) == len(plan["budgets"]), "Missing budgets")
            ref = refs[i]
            for b, methods in enumerate(trials[i]):
                require(set(methods) == set(plan["methods"]), "Missing method")
                entries = by_budget.setdefault(str(b), {})
                for method, r in methods.items():
                    label = r["status"]
                    definite = label != "UNCERTAIN"
                    justified = definite and label == r["warranted"]
                    eligible = any(v["calls"] for v in methods.values())
                    correct = eligible and justified and ref["telemetry"] == label and ref["recoverable"] == "YES"
                    stats = entries.setdefault(method, Counter())
                    stats.update(attempts=1, eligible=int(eligible), resolved=int(correct),
                                 abstained=int(not definite),
                                 recoverable=int(eligible and ref["recoverable"] == "YES"),
                                 unsupported=int(definite and not justified),
                                 false_support=int(label == "SUPPORTED" and ref["telemetry"] == "CONTRADICTED"),
                                 false_contradiction=int(label == "CONTRADICTED" and ref["telemetry"] == "SUPPORTED"),
                                 definite_without_reference=int(definite and ref["telemetry"] == "UNCERTAIN"),
                                 definite_irrecoverable=int(definite and ref["recoverable"] != "YES"),
                                 withheld_irrecoverable=int(not definite and ref["recoverable"] == "NO"),
                                 ledger_conflict=int(definite and ref["ledger"] not in (label, "UNCERTAIN")),
                                 calls=r["calls"], body_bytes=r["body_bytes"])
                    scores[method] += int(correct)
        denominator = len(ids) * len(plan["budgets"])
        by_block[block] = dict(windows=len(ids), opportunities=denominator,
                               resolved={m: scores[m] for m in plan["methods"]},
                               gain=float(Fraction(scores[primary]-scores[comparator], denominator)))
    test = exact_sign([v["gain"] for v in by_block.values()])
    return dict(blocks=by_block, budgets=by_budget, test=test,
                reference_disagreements=[k for k, r in refs.items() if r["ledger"] != r["telemetry"]],
                caveat="Conditional on independent sampling and genuine reviews. Verify these externally.")
