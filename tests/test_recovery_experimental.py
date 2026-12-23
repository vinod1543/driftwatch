"""Engineering tests for the opt-in runner and competing retrieval policies."""

import copy
import itertools
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from driftwatch.runtime.archive import Archive
from scripts.research.compare_recovery import prepare
from scripts.research.range_lab import failures, fixture, mirror, trial
from scripts.research.recovery_experimental import EXTRA, greedy_cover, minimax, partition, run
from scripts.research.recovery_range import plan_ranges


class ExperimentalTests(unittest.TestCase):
    def test_split_optimal_slot_cover(self):
        for size in range(1, 8):
            for points in itertools.combinations(range(7), size):
                for pairs in range(1, 4):
                    got = partition(points, pairs)
                    self.assertLessEqual(len(got), pairs)
                    self.assertTrue(all(any(a <= p <= b for a, b in got) for p in points))
                    cost = sum(b-a+1 for a, b in got)
                    possible = []
                    for count in range(min(pairs, size)):
                        for cuts in itertools.combinations(range(1, size), count):
                            left, right = (0, *cuts), (*cuts, size)
                            possible.append(sum(points[j-1]-points[i]+1
                                                for i, j in zip(left, right, strict=True)))
                    self.assertEqual(cost, min(possible))

    def test_exact_one_pair_matches_linear_solver(self):
        for chars in itertools.product("BC?x", repeat=4):
            trace = "".join(chars).replace("x", "?")
            eligible = {i for i, s in enumerate(chars) if s == "?"}
            for width in range(1, 5):
                plan = plan_ranges(trace, width, 0.75, eligible)["all_signs"]
                expected = math.inf if plan is None else (plan[1]-plan[0]+1 if plan else 0)
                cost, _ = minimax(trace, width, 0.75, eligible, 1)
                self.assertEqual(cost, expected, (chars, width))

    def test_minimax_and_greedy(self):
        self.assertEqual(minimax("?B?C?", 3, 0.8, {0, 2, 4}, 2)[0], 2)
        self.assertEqual(greedy_cover("?????", 3, [0, 1, 2, 3, 4]), 2)
        with self.assertRaises(ValueError):
            minimax("?"*7, 3, 1, set(range(7)), 3)

    def test_breach_and_support(self):
        for complete, label in (("CBBBC", "CONTRADICTED"), ("CCBCC", "SUPPORTED")):
            row, full = fixture("C?B?C", complete, 3, 1)
            case = prepare(row)
            with mirror(row, full) as (url, log):
                for method in EXTRA:
                    result = trial(row, case, url, method, 6, 4096, log)
                    self.assertEqual(result["status"], label, method)

    def test_partial_missing_then_no_feasible_outcome(self):
        row, full = fixture("C?B?C", "CCBCC", 3, 1)
        full["stamps"][3] = None
        with mirror(row, full) as (url, log):
            result = trial(row, prepare(row), url, "range_robust", 6, 4096, log)
        self.assertEqual(result["status"], "UNCERTAIN")
        self.assertEqual(result["accepted"], 1)
        self.assertEqual(result["calls"], 2)

    def test_replan_after_mixed_signs(self):
        row, full = fixture("C???C", "CCBBC", 2, 0.4)
        with mirror(row, full) as (url, log):
            result = trial(row, prepare(row), url, "range_both", 4, 4096, log)
            self.assertEqual(result["ranges"], [[1, 2], [3, 3]])
            self.assertEqual(result["status"], "CONTRADICTED")
            robust = trial(row, prepare(row), url, "range_robust", 2, 4096, log)
            self.assertEqual(robust["ranges"], [[1, 3]])
            self.assertEqual(robust["status"], "CONTRADICTED")

    def test_short_scrape_span_cannot_support_breach(self):
        row, full = fixture("CBB?C", "CBBBC", 3, 0.8)
        full["stamps"][3] -= 0.5
        with mirror(row, full) as (url, log):
            result = trial(row, prepare(row), url, "range_robust", 2, 4096, log)
        self.assertEqual(result["status"], "UNCERTAIN")
        self.assertEqual(result["accepted"], 1)

    def test_unpaired_stamp_conflict(self):
        row, full = fixture("C?B?C", "CCBCC", 3, 1)
        row["stamps"][1] = 4
        with mirror(row, full) as (url, log):
            result = trial(row, prepare(row), url, "range_robust", 2, 4096, log)
        self.assertEqual(result["stop"], "CONFLICT")
        self.assertEqual(result["accepted"], 0)

    def test_tampered_original_and_used_session(self):
        row, full = fixture("C?B?C", "CCBCC", 3, 1)
        spec, frozen, _ = prepare(row)
        with mirror(row, full) as (url, log):
            archive = Archive(url, max_calls=4, max_bytes=4096)
            invalid = copy.deepcopy(frozen)
            invalid["grid"]["trace"] = "CCCCC"
            with self.assertRaises(ValueError):
                run(spec, invalid, archive)
            self.assertFalse(log)
            run(spec, frozen, archive)
            with self.assertRaises(ValueError):
                run(spec, frozen, archive)

    def test_fault_matrix(self):
        self.assertEqual(len(failures()), 18)

    def test_stale_tail_tie_break_and_missing_newest(self):
        row, full = fixture("CCCCCCC???", "CCCCCCCCCC", 4, 0.8)
        case = prepare(row)
        with mirror(row, full) as (url, log):
            basic = trial(row, case, url, "range_robust", 2, 4096, log)
            fresh = trial(row, case, url, "range_fresh", 2, 4096, log)
        self.assertEqual(basic["status"], "UNCERTAIN")
        self.assertEqual(fresh["ranges"], [[9, 9]])
        self.assertEqual(fresh["status"], "SUPPORTED")
        full["stamps"][9] = None
        with mirror(row, full) as (url, log):
            no_scrape = trial(row, case, url, "range_fresh", 2, 4096, log)
        self.assertEqual(no_scrape["status"], "UNCERTAIN")

    def test_no_feasible_outcome_after_archive_miss(self):
        row, full = fixture("C?B?C?", "CCBCCC", 3, 0.8)
        with mirror(row, full, "empty") as (url, log):
            result = trial(row, prepare(row), url, "range_robust", 6, 4096, log)
        self.assertEqual(result["status"], "UNCERTAIN")
        self.assertEqual(result["stop"], "NO_FEASIBLE_GRID_OUTCOME")
        self.assertEqual(result["calls"], 2)

    def test_cli_and_recovery_ceiling(self):
        row, full = fixture("C?B?C", "CCBCC", 3, 1)
        with tempfile.TemporaryDirectory() as tmp, mirror(row, full) as (url, _):
            path = Path(tmp)/"case.jsonl"
            path.write_text(json.dumps(row), encoding="utf-8")
            data = subprocess.check_output([sys.executable, "-m",
                                            "scripts.research.recovery_experimental",
                                            str(path), "--id", "fixture", "--archive-url", url])
            self.assertEqual(json.loads(data)["status"], "SUPPORTED")
        for n in (4096, 4097):
            row, _ = fixture("C"+"?"*(n-1), "C"*n)
            self.assertEqual("_snapshot" in prepare(row)[1], n == 4096)
