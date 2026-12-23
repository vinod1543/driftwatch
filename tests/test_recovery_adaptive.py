"""Check budget selection, conservative stops and evidence integrity without live services."""

import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from driftwatch.runtime.archive import Archive
from scripts.research.adaptive_recovery import DEFAULT_MODEL, ByteModel, _pieces, decide
from scripts.research.compare_recovery import prepare
from scripts.research.range_lab import fixture, mirror, trial
from scripts.research.recovery_experimental import run


class AdaptiveRecoveryTests(unittest.TestCase):
    def test_piece_cost_is_optimal_for_selected_points(self):
        for size in range(1, 8):
            for points in itertools.combinations(range(7), size):
                for pairs in range(1, 4):
                    pieces = _pieces(points, pairs, DEFAULT_MODEL)
                    self.assertLessEqual(len(pieces), pairs)
                    self.assertTrue(all(any(a <= p <= b for a, b in pieces) for p in points))
                    costs = []
                    for ncuts in range(min(pairs, size)):
                        for cuts in itertools.combinations(range(1, size), ncuts):
                            costs.append(sum(DEFAULT_MODEL.cost((points[i], points[j-1]))
                                             for i, j in zip((0, *cuts), (*cuts, size), strict=True)))
                    self.assertEqual(sum(map(DEFAULT_MODEL.cost, pieces)), min(costs))

    def test_budget_changes_action_and_reuses_real_remaining_bytes(self):
        row, full = fixture("CBB?BB?BB?B", "CBBBBBBBBBB", 4, 0.7)
        case = prepare(row)
        with mirror(row, full) as (url, log):
            one = trial(row, case, url, "adaptive", 2, 4096, log)
            two = trial(row, case, url, "adaptive", 6, 4096, log)
            tiny = trial(row, case, url, "adaptive", 2, 400, log)
        self.assertEqual(one["ranges"], [[3, 9]])
        self.assertEqual(two["ranges"], [[3, 3]])
        self.assertEqual(tiny["ranges"], [[3, 3]])
        self.assertEqual(tiny["status"], "CONTRADICTED")
        row, full = fixture("CBB?BB?BB?B", "CBBCBBCBBCB", 4, 0.7)
        with mirror(row, full) as (url, log):
            retry = trial(row, prepare(row), url, "adaptive", 6, 4096, log)
        a, b = retry["decisions"][:2]
        self.assertEqual(b["bytes_left"], 4096-a["charged_bytes"])
        self.assertEqual(b["pairs_left"], 2)
        self.assertEqual(retry["status"], "SUPPORTED")

    def test_split_avoids_wide_known_region(self):
        row, full = fixture("C?CCCCCCCC?C", "C"*12, 4, 1)
        with mirror(row, full) as (url, log):
            record = trial(row, prepare(row), url, "adaptive", 4, 480, log)
        self.assertEqual(record["ranges"], [[1, 1], [10, 10]])
        self.assertEqual(record["status"], "SUPPORTED")

    def test_estimated_cost_is_not_a_guarantee(self):
        row, full = fixture("C?B?C", "CCBCC", 3, 1)
        spec, frozen, _ = prepare(row)
        with mirror(row, full) as (url, log):
            cautious = run(spec, frozen, Archive(url, max_calls=2, max_bytes=320), "adaptive")
            self.assertEqual(cautious["stop"], "ESTIMATED_BYTE_LIMIT")
            self.assertEqual(len(log), 0)
            optimistic = run(spec, frozen, Archive(url, max_calls=2, max_bytes=200),
                             "adaptive", byte_model=ByteModel(10, 10))
            self.assertEqual(optimistic["stop"], "BYTE_LIMIT")
            self.assertEqual(optimistic["body_bytes"], 200)
            self.assertFalse(optimistic["recovered"])
            self.assertEqual(optimistic["status"], "UNCERTAIN")

    def test_stale_tail_and_impossible_refresh(self):
        row, full = fixture("CCCCCCC???", "C"*10, 4, 0.8)
        spec, frozen, _ = prepare(row)
        self.assertEqual(decide(frozen, {7}, spec, 1, 4096)["goal"], "NO_FEASIBLE_GRID_OUTCOME")
        with mirror(row, full) as (url, log):
            value = trial(row, prepare(row), url, "adaptive", 2, 4096, log)
        self.assertEqual(value["ranges"], [[9, 9]])
        self.assertEqual(value["status"], "SUPPORTED")

    def test_no_read_when_too_small(self):
        row, full = fixture("C?B?C", "CCBCC", 3, 1)
        with mirror(row, full) as (url, log):
            record = trial(row, prepare(row), url, "adaptive", 3, 1, log)
        self.assertEqual(record["stop"], "ESTIMATED_BYTE_LIMIT")
        self.assertEqual(record["body_bytes"], 0)
        self.assertEqual(record["calls"], 0)

    def test_conflicts_and_temporal_failures(self):
        for fault in ("offline", "second_503", "warning", "malformed", "truncated", "duplicate",
                      "misaligned", "empty", "no_stamps", "future", "stale", "repeated",
                      "value_conflict", "stamp_conflict", "disconnect", "delay", "timeout"):
            with self.subTest(fault=fault):
                row, full = fixture("C?B?C", "CCBCC", 3, 1)
                if fault == "value_conflict":
                    full["values"][2] = 0
                if fault == "stamp_conflict":
                    full["stamps"][2] -= 1
                with mirror(row, full, fault) as (url, log):
                    r = trial(row, prepare(row), url, "adaptive", 2, 4096, log)
                self.assertEqual(r["status"], "SUPPORTED" if fault == "delay" else "UNCERTAIN")
                self.assertEqual(r["accepted"], 2 if fault == "delay" else 0)
                if "conflict" in fault:
                    self.assertEqual(r["stop"], "CONFLICT")
                if fault == "timeout":
                    self.assertEqual(r["stop"], "UNAVAILABLE")

    def test_cli_reports_decisions(self):
        row, full = fixture("C?B?C", "CCBCC", 3, 1)
        with tempfile.TemporaryDirectory() as tmp, mirror(row, full) as (url, _):
            path = Path(tmp)/"case.jsonl"
            path.write_text(json.dumps(row), encoding="utf-8")
            result = subprocess.check_output([sys.executable, "-m",
                                              "scripts.research.recovery_experimental",
                                              str(path), "--id", "fixture", "--archive-url", url,
                                              "--method", "adaptive", "--slot-bytes", "55"])
        report = json.loads(result)
        self.assertEqual(report["policy"], "adaptive-v1")
        self.assertEqual(report["decisions"][0]["forecast"], 174+3*55)
        self.assertEqual(report["status"], "SUPPORTED")

    def test_bad_byte_model(self):
        for value in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                ByteModel(value, 60)
