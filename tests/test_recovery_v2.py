"""Focused checks for size forecasts, unavailable coverage and strict replay."""

import copy
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from driftwatch.runtime.archive import Archive
from scripts.research.adaptive_recovery import ByteModel
from scripts.research.adaptive_v2 import estimate, reserve_coverage, run_v2
from scripts.research.compare_recovery import prepare
from scripts.research.range_lab import fixture, mirror
from scripts.research.recovery_inference import check_evidence


class RecoveryV2Tests(unittest.TestCase):
    def test_forecast_from_live_integer_slots(self):
        row, full = fixture("CCC????CCC", "C"*10, 5, 1)
        grid = prepare(row)[1]["grid"]
        model = estimate(row, grid)
        self.assertEqual(model.cost((3, 6)), 362)
        original = copy.deepcopy(row)
        with mirror(row, full) as (url, log):
            low = run_v2(row, Archive(url, max_calls=6, max_bytes=400), slot_bytes=60)
            self.assertFalse(log)
            self.assertEqual(low["stop"], "ESTIMATED_BYTE_LIMIT")
            result = run_v2(row, Archive(url, max_calls=6, max_bytes=400))
        self.assertEqual(result["status"], "SUPPORTED")
        self.assertEqual(result["body_bytes"], 362)
        self.assertEqual(result["decisions"][0]["next_slot_bytes"], 47)
        self.assertEqual(row, original)

    def test_exact_minimum_extension_for_fixed_base(self):
        model = ByteModel(35, 5)
        for count in range(1, 7):
            for points in itertools.combinations(range(7), count):
                for left, right in itertools.combinations_with_replacement(points, 2):
                    for cap in (50, 70):
                        if model.cost((left, right)) > cap:
                            continue
                        n = sum(left <= i <= right for i in points)
                        choices = [(a, b) for a in points for b in points
                                   if a <= left <= right <= b and model.cost((a, b)) <= cap]
                        def objective(x, points=points, n=n):
                            got = sum(x[0] <= i <= x[1] for i in points)
                            return -min(n+2, got), model.cost(x), -x[1]
                        d = dict(interval=[left, right], goal="clear", coverage_deficit=n,
                                 pairs_left=1, bytes_left=cap)
                        reserve_coverage(d, set(points), model, 2)
                        self.assertEqual(tuple(d["interval"]), min(choices, key=objective))

    def test_lost_pairs_and_stamps(self):
        for loss in ("values", "stamps", "both"):
            row, full = fixture("C?C?C?C?C?", "C"*10, 4, 0.8)
            for k in (("values", "stamps") if loss == "both" else (loss,)):
                full[k][1] = full[k][3] = None
            with mirror(row, full) as (url, _):
                base = run_v2(row, Archive(url, max_calls=2, max_bytes=4096), reserve=0)
                result = run_v2(row, Archive(url, max_calls=2, max_bytes=4096))
            self.assertEqual(base["status"], "UNCERTAIN")
            self.assertEqual(result["status"], "SUPPORTED")
            self.assertEqual(result["status"], check_evidence(row, result))
            self.assertEqual(result["decisions"][0]["spare_slots"], 2)
            self.assertEqual(result["decisions"][0]["unusable_slots"], 2)
            self.assertNotIn("next_slot_bytes", result["decisions"][0])

    def test_sparse_pair_does_not_lower_the_next_estimate(self):
        row, full = fixture("C?C?C?C?C?", "C"*10, 4, 0.8)
        full["stamps"][3] = None
        with mirror(row, full) as (url, _):
            result = run_v2(row, Archive(url, max_calls=4, max_bytes=4096))
        self.assertEqual(result["status"], "SUPPORTED")
        a, b = result["decisions"]
        self.assertEqual(b["bytes_per_slot"], a["bytes_per_slot"])
        self.assertEqual(b["bytes_left"], 4096-a["charged_bytes"])
        self.assertEqual(b["eligible"], 2)

    def test_extended_range_rejects_conflict(self):
        row, full = fixture("C?C?C?C?C?", "C"*10, 4, 0.8)
        full["values"][8] = 2
        with mirror(row, full) as (url, _):
            result = run_v2(row, Archive(url, max_calls=2, max_bytes=4096))
        self.assertEqual(result["stop"], "CONFLICT")
        self.assertFalse(result["recovered"])

    def test_unaffordable_and_underestimated(self):
        row, full = fixture("CCC????CCC", "C"*10, 5, 1)
        with mirror(row, full) as (url, log):
            small = run_v2(row, Archive(url, max_calls=2, max_bytes=100))
            self.assertEqual(small["calls"], 0)
            self.assertFalse(log)
            optimistic = run_v2(row, Archive(url, max_calls=2, max_bytes=300), slot_bytes=20)
        self.assertEqual(optimistic["body_bytes"], 300)
        self.assertEqual(optimistic["stop"], "BYTE_LIMIT")
        self.assertFalse(optimistic["recovered"])
        self.assertEqual(optimistic["status"], "UNCERTAIN")

    def test_invalid_pairs_and_network_faults(self):
        for fault in ("malformed", "offline", "warning", "second_503", "disconnect", "empty",
                      "duplicate", "misaligned", "truncated", "future", "stale", "repeated",
                      "no_stamps", "delay", "timeout"):
            with self.subTest(fault=fault):
                row, full = fixture("C?B?C", "CCBCC", 3, 1)
                with mirror(row, full, fault) as (url, _):
                    result = run_v2(row, Archive(url, max_calls=2, max_bytes=4096))
                self.assertEqual(result["status"], "SUPPORTED" if fault == "delay" else "UNCERTAIN")
                self.assertEqual(len(result["recovered"]), 2 if fault == "delay" else 0)

    def test_scale_and_boundaries(self):
        for n in (1000, 2000, 4096):
            mid = n//2
            trace = "C?"*(n//2)
            for breach in (True, False):
                live = trace[:mid]+"B?BB"+trace[mid+4:] if breach else trace
                actual = "C"*mid+"BBBB"+"C"*(n-mid-4) if breach else "C"*n
                row, full = fixture(live, actual)
                with mirror(row, full) as (url, _):
                    r = run_v2(row, Archive(url, max_calls=2, max_bytes=4096))
                self.assertEqual(r["status"], "CONTRADICTED" if breach else "UNCERTAIN")
                self.assertEqual(r["body_bytes"], 221 if breach else 0)

    def test_cli(self):
        row, full = fixture("CCC????CCC", "C"*10, 5, 1)
        with tempfile.TemporaryDirectory() as d, mirror(row, full) as (url, _):
            path = Path(d)/"w.jsonl"
            path.write_text(json.dumps(row), encoding="utf8")
            result = subprocess.check_output([sys.executable, "-m", "scripts.research.adaptive_v2",
                                              str(path), "--id", "fixture", "--archive-url", url,
                                              "--max-bytes", "400"])
            self.assertEqual(json.loads(result)["policy"], "adaptive-v2")
