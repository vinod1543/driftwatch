"""Engineering test: runner + template method + scoring on a hand-built run directory.

The run directory and metric samples are constructed test inputs, not observations.
"""

import gzip
import json
import tempfile
import unittest
from pathlib import Path

from driftwatch.experiment.methods import Template
from driftwatch.experiment.runner import Run, run_benchmark
from driftwatch.experiment.score import summarise

START = 1_800_000_000
CATALOG = [{"name": "request_duration_seconds_count", "type": "counter", "help": "requests",
            "labels": ["env", "service"]}]


class RateSource:
    """Serves a constant rate (and fresh raw scrapes) for any query."""

    def __init__(self, rate):
        self.rate = rate

    def describe(self):
        return "fake"

    def series_exists(self, match, start, end):
        return True

    def query_range(self, query, start, end, step):
        points = range(int(start), int(end) + 1, step)
        if query.startswith("max(timestamp("):
            return [(t, float(t)) for t in points]
        return [(t, self.rate) for t in points]


def make_run(root: Path, rate: int) -> Run:
    run_dir = root / f"run-{rate}"
    run_dir.mkdir()
    spec = {"scenario_id": f"s-{rate}", "family": "THROUGHPUT", "window_seconds": 600, "telemetry_actions": [],
            "loads": [{"name": "fe", "scopes": [{"service": "front-end", "env": "prod"}], "phases": []}]}
    (run_dir / "manifest.json").write_text(json.dumps({
        "run_id": f"run-{rate}", "scenario": spec, "load_started_unix": START,
        "load_finished_unix": START + 600, "k6_exit_codes": {"fe": 0}}))
    (run_dir / "actions.json").write_text("[]")
    lines = [f"{(START + i) * 1000 + 10 + k},5.0,200" for i in range(600) for k in range(rate)]
    with gzip.open(run_dir / "ledger-fe.csv.gz", "wt") as handle:
        handle.write("unix_ms,duration_ms,status\n" + "\n".join(lines) + "\n")
    return Run(run_dir)


class RunnerTests(unittest.TestCase):
    def test_template_end_to_end(self):
        item = {"assumption_id": "a1", "text": "We expect fewer than 100 requests per second.",
                "service": "front-end", "env": "prod", "context": "", "testbed_threshold": 100,
                "upper": True, "family": "THROUGHPUT"}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = []
            for rate in (50, 200):
                run = make_run(root, rate)
                out = root / f"out-{rate}"
                run_benchmark(items=[item], runs=[run], methods=[Template(RateSource(rate), CATALOG)],
                              scopes_by_target={}, out_dir=out, log=lambda *_: None)
                rows += [json.loads(line) for line in (out / "results.jsonl").open()]
                # Resuming must not duplicate work.
                run_benchmark(items=[item], runs=[run], methods=[Template(RateSource(rate), CATALOG)],
                              scopes_by_target={}, out_dir=out, log=lambda *_: None)
                self.assertEqual(len((out / "results.jsonl").read_text().splitlines()), 1)
        by_rate = {r["scenario_id"]: r for r in rows}
        self.assertEqual(by_rate["s-50"]["truth"]["warranted_status"], "SUPPORTED")
        self.assertEqual(by_rate["s-50"]["status"], "SUPPORTED")
        self.assertEqual(by_rate["s-200"]["truth"]["warranted_status"], "CONTRADICTED")
        self.assertEqual(by_rate["s-200"]["status"], "CONTRADICTED")
        summary = summarise(rows)
        self.assertEqual((summary["coverage"], summary["decisive_error"]), (1.0, 0.0))

    def test_zero_decisive_is_undefined_not_zero(self):
        rows = [{"assumption_id": "a", "status": "UNCERTAIN",
                 "truth": {"warranted_status": "SUPPORTED", "scenario_truth": "HOLDS"}}]
        self.assertIsNone(summarise(rows)["decisive_error"])


if __name__ == "__main__":
    unittest.main()


class ScoreV2Tests(unittest.TestCase):
    @staticmethod
    def row(aid, status, warranted, reason="X"):
        return {"assumption_id": aid, "run_id": "r1", "status": status, "reason": reason,
                "truth": {"warranted_status": warranted, "scenario_truth": "HOLDS"}}

    def test_abstaining_everywhere_is_penalised(self):
        lazy = [self.row(a, "UNCERTAIN", w) for a in "abc" for w in ("SUPPORTED", "CONTRADICTED")]
        summary = summarise(lazy)
        self.assertIsNone(summary["decisive_error"])
        self.assertEqual(summary["unwarranted_abstention"], 1.0)

    def test_failures_are_separated_from_abstention(self):
        rows = [self.row("a", "UNCERTAIN", "UNCERTAIN", "NO_SPEC:INVALID"),
                self.row("b", "UNCERTAIN", "UNCERTAIN", "STALE")]
        summary = summarise(rows)
        # a tool failure is not an evidence-based abstention (code review fix 6)
        self.assertEqual((summary["failure_rate"], summary["abstention_recall"]), (0.5, 0.5))

    def test_paired_difference(self):
        from driftwatch.experiment.score import paired_difference

        good = [self.row(a, "SUPPORTED", "SUPPORTED") for a in "abcd"]
        bad = [self.row(a, "CONTRADICTED", "SUPPORTED") for a in "abcd"]
        point, low, high = paired_difference(good, bad, "decisive_error")
        self.assertEqual((point, low, high), (-1.0, -1.0, -1.0))


class LLMBaselineTests(unittest.TestCase):
    """Engineering tests of the LLM baselines with a scripted client (no network)."""

    class Scripted:
        model = "scripted"

        def __init__(self, reply):
            self.reply, self.calls = reply, 0

        def complete(self, messages, *, temperature=0.0):
            from driftwatch.runtime.llm import Completion

            self.calls += 1
            return Completion(self.reply, "scripted", f"h{self.calls}", 0.0, {"total_tokens": 10})

    class Source(RateSource):
        def query_range_by_series(self, query, start, end, step):
            return [({"service": "front-end", "env": "prod"}, self.query_range(query, start, end, step))]

    def item(self):
        from driftwatch.experiment.methods import Item

        return Item("a1", "Traffic stays low.", "front-end", "prod", "bound: at most 100 requests/s")

    def case(self):
        from driftwatch.experiment.methods import Case

        return Case("r", "s", float(START), float(START + 600))

    def test_alert_rule_respects_for_duration(self):
        from driftwatch.experiment.methods import LLMPromQL

        reply = '{"promql": "sum(rate(x[1m]))", "comparator": "<=", "threshold": 100, "for_seconds": 120}'
        for rate, expected in ((50.0, "SUPPORTED"), (250.0, "CONTRADICTED")):
            method = LLMPromQL(self.Source(rate), CATALOG, self.Scripted(reply))
            state = method.prepare(self.item())
            self.assertEqual(state["usage"], {"total_tokens": 10})
            self.assertEqual(method.assess(self.item(), state, self.case()).status, expected)

    def test_alert_rule_invalid_output_is_a_failure(self):
        from driftwatch.experiment.methods import LLMPromQL

        method = LLMPromQL(self.Source(50.0), CATALOG, self.Scripted("no json here"))
        state = method.prepare(self.item())
        self.assertEqual(method.assess(self.item(), state, self.case()).reason, "NO_SPEC:INVALID")

    def test_provider_outage_is_not_a_method_result(self):
        from driftwatch.experiment.methods import (
            DriftWatch,
            LLMDirect,
            LLMPromQL,
            ProviderUnavailable,
        )
        from driftwatch.runtime.llm import LLMError

        class Down:
            def complete(self, messages, **kwargs):
                raise LLMError("HTTP 429 from provider")

        for method, call in (
            (LLMPromQL(self.Source(50.0), CATALOG, Down()), lambda m: m.prepare(self.item())),
            (DriftWatch(self.Source(50.0), CATALOG, Down()), lambda m: m.prepare(self.item())),
            (LLMDirect(self.Source(50.0), CATALOG, Down()), lambda m: m.assess(self.item(), {}, self.case())),
        ):
            with self.assertRaises(ProviderUnavailable):
                call(method)

    def test_direct_judge_sees_evidence_and_validates_status(self):
        from driftwatch.experiment.methods import LLMDirect

        client = self.Scripted('{"status": "CONTRADICTED", "reason": "rate above bound"}')
        method = LLMDirect(self.Source(250.0), CATALOG, client)
        self.assertIn("service=front-end", method.evidence(self.case()))
        self.assertEqual(method.assess(self.item(), {}, self.case()).status, "CONTRADICTED")
        bad = LLMDirect(self.Source(250.0), CATALOG, self.Scripted('{"status": "MAYBE"}'))
        self.assertEqual(bad.assess(self.item(), {}, self.case()).reason, "LLM_FAILED")
