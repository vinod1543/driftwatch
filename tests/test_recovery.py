"""Engineering fixtures only. No study observations or benchmark claims."""

import itertools
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from driftwatch.runtime.acs import AssumptionCheckSpec
from driftwatch.runtime.archive import Archive
from driftwatch.runtime.gap_analysis import analyze_grid
from driftwatch.runtime.recovery import (
    EXPERIMENTAL_BATCH,
    STRATEGIES,
    Replay,
    batch_slots,
    freeze,
    recover,
)


@contextmanager
def archive_server(point, *, warning=False, duplicate=False, status=200):
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            path = urlsplit(self.path)
            params = parse_qs(path.query)
            start, end, step = [float(params[k][0]) for k in ("start", "end", "step")]
            query = params["query"][0]
            values = []
            for i in range(round((end - start) / step) + 1):
                t = round(start + i * step, 3)
                v = point(t, query.startswith("max(timestamp("))
                if v is not None:
                    values.append([t, str(v)])
            rows = [{"metric": {}, "values": values * (2 if duplicate else 1)}] if values else []
            data = dict(status="success", data=dict(resultType="matrix", result=rows))
            if warning:
                data["warnings"] = ["partial data"]
            payload = json.dumps(data).encode()
            calls.append((query, start, end, len(payload)))
            self.send_response(status)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", calls
        finally:
            server.shutdown()
            thread.join()


def fixture(trace="?CCBB?CCC", width=3):
    spec = AssumptionCheckSpec(
        assumption_id="a", spec_id="s", assumption_text="Gauge at most one",
        metric="load", unit="jobs", comparator="<=", threshold=1,
        scope={"service": "a", "env": "test"}, aggregation="GAUGE_MAX",
        lookback_seconds=(len(trace) - 1) * 15, step_seconds=15, min_coverage=0.5,
        persistence_seconds=(width - 1) * 15)
    values = {1000 + i * 15: 2 if s == "B" else 0 for i, s in enumerate(trace) if s != "?"}
    return spec, Replay(values, {t: t for t in values}), 1000 + spec.lookback_seconds


def attempt(url, strategy="selective", *, limit=4096, calls=2, trace="?CCBB?CCC"):
    spec, source, at = fixture(trace)
    original = json.loads(json.dumps(freeze(spec, source, at)))
    before = json.dumps(original)
    result = recover(spec, original, Archive(url, max_calls=calls, max_bytes=limit), strategy)
    assert before == json.dumps(original)
    return result


class TestRecovery(unittest.TestCase):
    def test_comparison_cli_blind_inputs_and_disagreement(self):
        spec, source, _ = fixture()
        times = range(1000, 1121, 15)
        row = dict(id="fixture", spec=spec.to_dict(), start=1000,
                   values=[source.values.get(t) for t in times],
                   stamps=[t - 1000 if t in source.stamps else None for t in times])
        script = Path(__file__).resolve().parents[1] / "scripts/research/compare_recovery.py"
        with tempfile.TemporaryDirectory() as tmp, archive_server(
            lambda t, raw: t if raw else 2 if 1045 <= t <= 1075 else 0
        ) as (url, calls):
            windows, labels, out = (Path(tmp) / name for name in ("windows", "labels", "report"))
            windows.write_text(json.dumps(row), encoding="utf8")
            command = [sys.executable, str(script), str(windows)]
            check = subprocess.check_output([*command, "--check-only"])
            self.assertEqual(json.loads(check), {"windows": 1, "eligible": 1})
            self.assertFalse(calls)
            command.extend(["--references", str(labels), "--archive-url", url, "--out", str(out),
                            "--max-calls", "2", "--max-bytes", "4096"])
            labels.write_text("{}", encoding="utf8")
            invalid = subprocess.run(command, capture_output=True, check=False)
            self.assertNotEqual(invalid.returncode, 0)
            self.assertFalse(calls)
            labels.write_text(json.dumps(dict(id="fixture", telemetry="CONTRADICTED",
                                              ledger="SUPPORTED", recoverable=True)), encoding="utf8")
            summary = json.loads(subprocess.check_output(command))
            self.assertTrue(json.loads(out.read_text())["cases"][0]["reference_disagreement"])
            self.assertEqual(summary["selective"]["matches_recoverable"], 1)
            self.assertEqual(summary["selective"]["ledger_disagreements"], 1)
            self.assertEqual(summary["chronological"]["answered"], 0)
            # V2 accepts the two adjacent breaches as a transient excursion.
            self.assertEqual(summary["v2"]["false_support"], 1)
            self.assertEqual(summary["v3"]["calls"], 0)
            self.assertEqual(len(calls), 8)
            self.assertGreater(summary["full"]["body_bytes"], summary["selective"]["body_bytes"])

    def test_blind_selection_both_outcomes_and_cost(self):
        for value, expected in [(2, "CONTRADICTED"), (0, "SUPPORTED")]:
            with archive_server(lambda t, raw, value=value: t if raw else value) as (url, calls):
                r = attempt(url)
                self.assertEqual(r["status"], expected)
                self.assertEqual(r["calls"], 2)
                self.assertEqual(r["body_bytes"], sum(c[3] for c in calls))
                self.assertEqual([(c[1], c[2]) for c in calls], [(1075, 1075)] * 2)
                self.assertIn('service="a"', calls[0][0])
                self.assertIn("timestamp(", calls[1][0])
                self.assertEqual(attempt(url, "chronological")["status"], "UNCERTAIN")
                self.assertEqual(attempt(url, "nearest")["status"], expected)

    def test_equal_distance_and_two_independent_gaps(self):
        # Both gaps touch a breach. Only the later gap can complete four in a row.
        spec, source, at = fixture("B?CCBBB?C", width=4)
        frozen = freeze(spec, source, at)
        with archive_server(lambda t, raw: t if raw else 2) as (url, _):
            for method, answer, offset in (("selective", "CONTRADICTED", 105),
                                           ("nearest", "UNCERTAIN", 15)):
                r = recover(spec, frozen, Archive(url, max_calls=2, max_bytes=4096), method)
                self.assertEqual((r["status"], r["requests"][0]["offset_seconds"]), (answer, offset))
        # Conversely a full query can clear two separate risks within one pair.
        with archive_server(lambda t, raw: t if raw else 2 if t in (1000, 1015, 1075, 1090) else 0) as (url, _):
            self.assertEqual(attempt(url, "selective", trace="BB?CCBB?C")["status"], "UNCERTAIN")
            self.assertEqual(attempt(url, "full", trace="BB?CCBB?C")["status"], "SUPPORTED")

    def test_batching_only_for_adjacent_gaps_with_no_single_point_solution(self):
        spec, source, at = fixture("CCC????CCCC", width=4)
        spec = AssumptionCheckSpec.from_dict({**spec.to_dict(), "min_coverage": 0.8})
        frozen = freeze(spec, source, at)
        with archive_server(lambda t, raw: t if raw else 0) as (url, calls):
            r = recover(spec, frozen, Archive(url, max_calls=2, max_bytes=4096), EXPERIMENTAL_BATCH)
            self.assertEqual((r["status"], len(r["recovered"])), ("SUPPORTED", 2))
            self.assertEqual([end - start for _, start, end, _ in calls], [15, 15])
            self.assertEqual(attempt(url, EXPERIMENTAL_BATCH)["requests"][0]["accepted"], 1)
            self.assertEqual(attempt(url, EXPERIMENTAL_BATCH, trace="BB?CCBB?C")["status"], "UNCERTAIN")

    def test_batch_size_never_exceeds_smallest_possible_decisive_reveal(self):
        # Independent worst and best completions of every six-position trace.
        for signs in itertools.product("CB?", repeat=6):
            trace = "".join(signs)
            gaps = {i for i, sign in enumerate(signs) if sign == "?"}
            if not gaps:
                continue
            for width in (1, 3, 5):
                grid = analyze_grid(trace, width)
                for coverage in (0.5, 0.8, 1.0):
                    slots = batch_slots(grid, gaps, coverage)
                    self.assertTrue(set(slots) <= gaps)
                    self.assertEqual(slots, list(range(slots[0], slots[-1] + 1)))
                    for size in range(1, len(slots)):
                        for subset in itertools.combinations(gaps, size):
                            most = "".join("B" if j in subset else s for j, s in enumerate(signs))
                            least = "".join("C" if j in subset else s for j, s in enumerate(signs))
                            self.assertNotIn("B" * width, most)
                            if (6 - len(gaps) + size) / 6 >= coverage:
                                self.assertIn("B" * width, least.replace("?", "B"))

    def test_span_and_mirror_boundary_are_explicit(self):
        spec, source, at = fixture("CCC?C?CCC")
        spec = AssumptionCheckSpec.from_dict({**spec.to_dict(), "min_coverage": 0.8})
        source.stamps[1000] = 999
        original = freeze(spec, source, at)
        with archive_server(lambda t, raw: t if raw else 0) as (url, calls):
            result = recover(spec, original, Archive(url, max_calls=2, max_bytes=4096),
                             "span", exact_mirror=True)
            self.assertEqual((result["status"], len(result["recovered"])), ("SUPPORTED", 2))
            self.assertEqual([c[1:3] for c in calls], [(1045, 1075)] * 2)
            recover(spec, original, Archive(url, max_calls=2, max_bytes=4096), "chronological")
            self.assertEqual(calls[-1][1:3], (1000, 1000))
        with archive_server(lambda t, raw: t if raw else 2) as (url, _):
            result = recover(spec, original, Archive(url, max_calls=2, max_bytes=4096),
                             "span", exact_mirror=True)
            self.assertEqual(result["stop"], "CONFLICT")
            self.assertFalse(result["recovered"])

    def test_full_and_limit(self):
        with archive_server(lambda t, raw: t if raw else 2 if 1045 <= t <= 1075 else 0) as (url, calls):
            full = attempt(url, "full")
            self.assertEqual((full["status"], len(full["recovered"])), ("CONTRADICTED", 2))
            self.assertEqual(calls[0][1:3], (1000, 1120))
            for limit in (1, calls[0][3], full["body_bytes"] - 1):
                r = attempt(url, "full", limit=limit)
                self.assertEqual((r["stop"], r["body_bytes"], r["recovered"]), ("BYTE_LIMIT", limit, []))
            self.assertEqual(attempt(url, "full", limit=full["body_bytes"])["status"], "CONTRADICTED")
        with archive_server(lambda t, raw: t if raw else 2) as (url, _):
            self.assertEqual(attempt(url, "full")["stop"], "CONFLICT")

    def test_bad_or_missing_pairs(self):
        for raw in (None, 1060, 1076, 1015):
            with archive_server(lambda t, stamp, raw=raw: raw if stamp else 2) as (url, _):
                r = attempt(url)
                self.assertEqual((r["status"], r["recovered"], r["stop"]), ("UNCERTAIN", [], "CALL_LIMIT"))
        for kwargs in (dict(warning=True), dict(duplicate=True), dict(status=302)):
            with archive_server(lambda t, stamp: t, **kwargs) as (url, calls):
                r = attempt(url)
                self.assertEqual((r["status"], r["calls"], len(calls)), ("UNCERTAIN", 1, 1))
                self.assertIn(r["stop"], ("INVALID_RESPONSE", "HTTP_ERROR"))

    def test_repeat_cannot_evict_later_observation(self):
        spec, source, at = fixture()
        source.stamps[1090] = 1075
        with archive_server(lambda t, raw: t if raw else 2) as (url, _):
            r = recover(spec, freeze(spec, source, at), Archive(url, max_calls=2, max_bytes=1024))
            self.assertEqual((r["status"], r["recovered"]), ("UNCERTAIN", []))

    def test_adaptive_and_no_retry(self):
        with archive_server(lambda t, raw: t if raw else 0) as (url, calls):
            r = attempt(url, calls=6, trace="BB?CCBB?C")
            self.assertEqual((r["calls"], r["status"]), (4, "SUPPORTED"))
            self.assertEqual([c[1] for c in calls], [1030, 1030, 1105, 1105])
        with archive_server(lambda t, raw: None) as (url, calls):
            r = attempt(url, calls=6)
            self.assertEqual((r["calls"], r["status"], r["stop"]), (4, "UNCERTAIN", "CANDIDATES_EXHAUSTED"))

    def test_config_and_mismatched_snapshot(self):
        for url in ("file:///tmp", "http://user:pass@host", "http://live:80/", "http://host?q=1"):
            with self.assertRaises(ValueError):
                Archive(url, max_calls=2, max_bytes=100, live="http://live")
        spec, source, at = fixture()
        original = freeze(spec, source, at)
        original["grid"]["trace"] = "C"
        archive = Archive("http://localhost", max_calls=2, max_bytes=100)
        with self.assertRaises(ValueError):
            recover(spec, original, archive)
        self.assertEqual(archive.calls, 0)

    def test_small_grid_every_completion(self):
        # A separate direct substring oracle checks every definite answer
        # after a single read pair for ideal, jitter-free five-point gauges.
        for signs in itertools.product("CB?", repeat=5):
            trace = "".join(signs)
            spec, source, at = fixture(trace)
            frozen = freeze(spec, source, at)
            if "_snapshot" not in frozen:
                continue
            for completion in itertools.product("CB", repeat=trace.count("?")):
                fill = iter(completion)
                truth = "".join(next(fill) if c == "?" else c for c in trace)
                expected = "CONTRADICTED" if "BBB" in truth else "SUPPORTED"

                class MemoryArchive(Archive):
                    def pair(self, queries, start, end, step, truth=truth):
                        self.calls += 2
                        times = range(int(start), int(end) + 1, step)
                        return ({t: 2 if truth[(t - 1000) // step] == "B" else 0 for t in times},
                                {t: t for t in times})

                for policy in (*STRATEGIES, EXPERIMENTAL_BATCH):
                    archive = MemoryArchive("http://fixture", max_calls=2, max_bytes=100)
                    r = recover(spec, frozen, archive, policy)
                    self.assertIn(r["status"], (expected, "UNCERTAIN"), (trace, truth, policy))
                    if policy == "full":
                        self.assertEqual(r["status"], expected)
