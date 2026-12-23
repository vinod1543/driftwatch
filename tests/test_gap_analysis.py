"""Functional verification only. These examples are not study measurements."""
import itertools
import unittest
from functools import lru_cache

from driftwatch.runtime.acs import AssumptionCheckSpec
from driftwatch.runtime.evaluator import evaluate
from driftwatch.runtime.gap_analysis import analyze_grid, explain
from driftwatch.runtime.recommend import recommend


def fill(trace, indices, sign):
    return "".join(sign if i in indices else x for i, x in enumerate(trace))


@lru_cache(None)
def oracle(trace, width):
    """Enumerate every binary completion, independent of the interval algorithm."""
    missing = [i for i, x in enumerate(trace) if x == "?"]
    answers = set()
    for signs in itertools.product("CB", repeat=len(missing)):
        row = list(trace)
        for i, sign in zip(missing, signs, strict=True):
            row[i] = sign
        answers.add("B" * width in "".join(row))
    return "UNRESOLVED" if len(answers) == 2 else ("FORCED" if True in answers else "EXCLUDED")


class Source:
    def __init__(self, trace, shift=0):
        self.trace, self.shift = trace, shift

    def describe(self):
        return "test"

    def series_exists(self, *args):
        return True

    def query_range(self, query, start, end, step):
        return [(start + i * step, start + i * step - self.shift if "timestamp(" in query
                 else 2 if sign == "B" else 0)
                for i, sign in enumerate(self.trace) if sign != "?"]


def check(trace, guarded=True, shift=0, **kw):
    spec = AssumptionCheckSpec(
        assumption_id="a", spec_id="s", assumption_text="Gauge at most one",
        metric="load", unit="jobs", comparator="<=", threshold=1,
        scope={"service": "a", "env": "test"}, aggregation="GAUGE_MAX",
        lookback_seconds=(len(trace) - 1) * 15, step_seconds=15, **kw)
    return evaluate(spec, Source(trace, shift), 1000, guard_gaps=guarded)


class TestGrid(unittest.TestCase):
    def test_exhaustive_minimality(self):
        for n in range(1, 7):
            for letters in itertools.product("BC?", repeat=n):
                trace = "".join(letters)
                for width in range(1, n + 2):
                    plan = analyze_grid(trace, width)
                    self.assertEqual(plan["breach"], oracle(trace, width))
                    for key, sign, target in [
                        ("if_all_breaching", "B", "FORCED"),
                        ("if_all_compliant", "C", "EXCLUDED"),
                        ("erase_to_unresolve", "?", "UNRESOLVED"),
                    ]:
                        options = [i for i, x in enumerate(trace) if (x == "?") != (sign == "?")]
                        actual = plan[key]
                        if actual is not None:
                            self.assertTrue(set(actual) <= set(options))
                            self.assertEqual(oracle(fill(trace, actual, sign), width), target)
                        limit = len(options) + 1 if actual is None else len(actual)
                        for k in range(limit):
                            for subset in itertools.combinations(options, k):
                                self.assertNotEqual(oracle(fill(trace, subset, sign), width), target)

    def test_one_missing_endpoint_can_change_the_answer(self):
        for trace in ["?"+ "B"*8 + "C"*32, "C"*32 + "B"*8 + "?", "C"*10+"?"+"B"*8+"C"*22]:
            self.assertEqual(check(trace, False).status.value, "SUPPORTED")
            verdict = check(trace)
            self.assertEqual(verdict.status.value, "UNCERTAIN")
            self.assertEqual(verdict.reason.value, "POSSIBLE_HIDDEN_BREACH")
            self.assertEqual(verdict.grid["if_all_breaching"], [trace.index("?")])
            self.assertIn("Minimum", recommend(verdict.to_dict(), {})[0]["action"])

    def test_same_coverage_different_placement(self):
        safe = check("B"*8+"C"*32+"?")
        self.assertEqual(safe.status.value, "SUPPORTED")
        self.assertEqual(safe.grid["erase_to_unresolve"], [8])
        self.assertIn("120 s", explain(safe.grid)[-1])

    def test_confirmed_breach_survives_outage(self):
        v = check("B"*9+"?"*32)
        self.assertEqual(v.status.value, "CONTRADICTED")
        self.assertTrue(v.stale and v.under_covered)
        self.assertEqual(len(v.grid["erase_to_unresolve"]), 1)

    def test_grid_cannot_override_quality(self):
        self.assertEqual(check("C"*10+"?"*4).reason.value, "INSUFFICIENT_COVERAGE")
        self.assertEqual(check("C"*36+"?"*5).reason.value, "STALE")
        self.assertEqual(check("C"*32+"B"*9, shift=28).status.value, "UNCERTAIN")
        self.assertEqual(check("C"*40+"?", persistence_seconds=0).status.value, "UNCERTAIN")
        self.assertEqual(check("B"*9+"C", persistence_seconds=121).status.value, "SUPPORTED")

    def test_bad_inputs(self):
        for trace, width in [("", 1), ("CC", 0), ("CX", 2), ("C", True)]:
            with self.assertRaises(ValueError):
                analyze_grid(trace, width)
