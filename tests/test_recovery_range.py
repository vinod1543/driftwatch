"""Independent exhaustive grid oracle. Engineering checks only."""

import itertools
import math
import unittest

from scripts.research.recovery_range import plan_ranges


def decides_every_assignment(before, segment, after, width, coverage):
    for signs in itertools.product("BC", repeat=segment.count("?")):
        fills = iter(signs)
        returned = "".join(next(fills) if s == "?" else s for s in segment)
        grid = before + returned + after
        if "B" * width in grid:
            continue
        if "B" * width in grid.replace("?", "B").replace("x", "B"):
            return False
        if (grid.count("B") + grid.count("C")) / len(grid) < coverage:
            return False
    return True


def oracle(grid, width, coverage):
    # x = a gap the archive cannot fill. Try even endpoints on known positions.
    n = len(grid)
    result = dict.fromkeys(("breach", "clear", "both", "all_signs"))
    for length in range(n + 1):
        for left in range(n - length + 1 if length else 1):
            right = left + length
            before, segment, after = grid[:left], grid[left:right], grid[right:]
            worst = before + segment.replace("?", "B") + after
            best = before + segment.replace("?", "C") + after
            breach = "B" * width in worst
            clear = ("B" * width not in best.replace("?", "B").replace("x", "B")
                     and (best.count("B") + best.count("C")) / n >= coverage)
            for key, possible in (("breach", breach), ("clear", clear), ("both", breach and clear)):
                if possible and result[key] is None:
                    result[key] = [left, right - 1] if length else []
            if result["all_signs"] is None and decides_every_assignment(
                before, segment, after, width, coverage
            ):
                result["all_signs"] = [left, right - 1] if length else []
    return result


class RangeTests(unittest.TestCase):
    def test_exhaustive(self):
        for n in range(1, 7):
            for symbols in itertools.product("BC?x", repeat=n):
                grid = "".join(symbols)
                trace = grid.replace("x", "?")
                remaining = [i for i, sign in enumerate(grid) if sign == "?"]
                for width in range(1, n + 2):
                    for coverage in (0, 0.8, 1):
                        actual = plan_ranges(trace, width, coverage, remaining)
                        expected = oracle(grid, width, coverage)
                        self.assertEqual({k: actual[k] for k in expected}, expected,
                                         (grid, width, coverage))

    def test_scattered_coverage(self):
        plan = plan_ranges("?B?C?", 3, 0.8)
        self.assertEqual(plan["both"], [0, 2])
        self.assertEqual(plan["coverage_deficit"], 2)
        self.assertEqual(plan_ranges("?B?C?", 3, 0.8, [2, 4])["clear"], [2, 4])
        self.assertIsNone(plan_ranges("?B?C?", 3, 0.8, [2, 4])["breach"])

    def test_empty_and_unreachable(self):
        self.assertEqual(plan_ranges("BBB?", 3, 1)["breach"], [])
        self.assertEqual(plan_ranges("C?", 3, 0.5, [])["clear"], [])
        self.assertIsNone(plan_ranges("C?", 3, 1, [])["clear"])
        self.assertEqual(plan_ranges("?" * 100, 101, 0.07)["coverage_deficit"], 7)

    def test_both_can_require_a_longer_range(self):
        # Two separated witnesses, each can be blocked by one C.
        plan = plan_ranges("B?CB?", 2, 0)
        self.assertEqual(plan["breach"], [1, 1])
        self.assertEqual(plan["both"], [1, 4])

    def test_uniform_answers_can_hide_mixed_uncertainty(self):
        plan = plan_ranges("???", 2, 0)
        self.assertEqual(plan["both"], [0, 1])
        self.assertEqual(plan["all_signs"], [0, 2])
        self.assertIsNone(plan_ranges("???", 2, 0, [0, 1])["all_signs"])
        # The last ? is redundant. The middle gap alone settles the predicate.
        self.assertEqual(plan_ranges("B??", 2, 0, [1])["all_signs"], [1, 1])

    def test_invalid_inputs(self):
        for value in (-0.1, 1.1, math.nan, math.inf, False, "0.8"):
            with self.assertRaises(ValueError):
                plan_ranges("?", 2, value)
        for points in ([True], [-1], [1], [2], [0, 0], [0.0]):
            with self.assertRaises(ValueError):
                plan_ranges("?B", 1, 0, points)
        for trace, width in (("", 1), ("X", 2), ("?", 0), ("?", True), ("?", 2.1)):
            with self.assertRaises(ValueError):
                plan_ranges(trace, width, 0)


if __name__ == "__main__":
    unittest.main()
