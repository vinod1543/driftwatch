import copy
import itertools
import unittest

from driftwatch.runtime.archive import Archive
from driftwatch.runtime.timed_range import plan, timed_recover
from scripts.research.compare_recovery import prepare
from scripts.research.range_lab import fixture, mirror
from scripts.research.recovery_inference import check_evidence


class TimedRangeTests(unittest.TestCase):
    def test_shortest_conservative_hull(self):
        for symbols in itertools.product("BC?", repeat=6):
            trace = "".join(symbols)
            gaps = [i for i, s in enumerate(trace) if s == "?"]
            if not gaps:
                continue
            for width in (1, 3, 6):
                for stale in (False, True):
                    needed = {gaps[-1]} if stale else set()
                    for i in range(7-width):
                        if "C" not in trace[i:i+width]:
                            needed.update(j for j in gaps if i <= j < i+width)
                    for coverage in (.5, .8, 1):
                        a, b, goal = plan(trace, width, coverage, stale, 6)
                        candidates = [(y-x+1, -y, x) for x in gaps for y in gaps
                                      if x <= y and all(x <= j <= y for j in needed)
                                      and (6-sum(j < x or j > y for j in gaps))/6 >= coverage]
                        self.assertEqual((b-a+1, -b, a), min(candidates))
                        self.assertEqual(goal, "timed_range")
                        x, y, _ = plan(trace, width, coverage, stale, 2)
                        self.assertTrue(x in gaps and y in gaps and 0 <= y-x < 2)

    def test_raw_time_needs_an_extra_gap_and_ignores_distant_gaps(self):
        row, full = fixture("?CC?BB?BBB?CC?", "CCCBBBBBBBCCCC", 6, .75)
        row["stamps"][9] = full["stamps"][9] = 44.8
        spec, original, _ = prepare(row)
        saved = copy.deepcopy(original)
        with mirror(row, full) as (url, log):
            result = timed_recover(spec, original, Archive(url, max_bytes=4096, max_calls=2))
            self.assertEqual(len(log), 2)
            self.assertEqual(result["requests"][0]["offset_seconds"], 15)
            self.assertEqual(result["requests"][0]["end"], row["start"]+50)
            self.assertEqual(result["status"], "CONTRADICTED")
            self.assertEqual(check_evidence(row, result), "CONTRADICTED")
            self.assertEqual(original, saved)

    def test_partial_pair_and_conflict_abstain(self):
        row, full = fixture("C?BBB?C", "CBBBBBC", 4, 1)
        spec, original, _ = prepare(row)
        for cap, stop in [(100, "BYTE_LIMIT"), (4096, "CONFLICT")]:
            if stop == "CONFLICT":
                full["values"][2] = 0
            with mirror(row, full) as (url, _):
                result = timed_recover(spec, original, Archive(url, max_bytes=cap, max_calls=2))
                self.assertEqual(result["stop"], stop)
                self.assertEqual(result["status"], "UNCERTAIN")
                self.assertEqual(result["recovered"], [])
                self.assertLessEqual(result["body_bytes"], cap)

    def test_tampered_snapshot_rejected_before_io(self):
        row, _ = fixture("C?BBB?C", "CBBBBBC", 4, 1)
        spec, original, _ = prepare(row)
        original["sample_count"] += 1
        archive = Archive("http://localhost", max_bytes=1024, max_calls=2)
        with self.assertRaises(ValueError):
            timed_recover(spec, original, archive)
        self.assertEqual(archive.calls, 0)
