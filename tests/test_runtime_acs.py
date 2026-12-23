"""Engineering tests for the runtime ACS pipeline.

All series below are hand-built test inputs for checking evaluator semantics.
They are not research observations and are never reported as results.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from driftwatch.domain import AggregateStatus
from driftwatch.runtime import (
    Aggregation,
    AssumptionCheckSpec,
    Comparator,
    QueryError,
    ReasonCode,
    SpecError,
    build_query,
    evaluate,
)
from driftwatch.runtime.llm import Completion, Message, ReplayClient, _append_recording
from driftwatch.runtime.template_baseline import parse_claim, translate_template
from driftwatch.runtime.translator import TranslationStatus, extract_json, translate

T = 1_000_000.0
CATALOG = [
    {"name": "http_requests_total", "type": "counter", "help": "HTTP requests", "labels": ["service", "env", "route"]},
    {"name": "http_request_duration_seconds", "type": "histogram", "help": "latency", "labels": ["service", "env", "le"]},
    {"name": "db_connections_active", "type": "gauge", "help": "open connections", "labels": ["service", "env"]},
]


def spec(**overrides):
    fields = dict(
        spec_id="s1",
        assumption_id="a1",
        assumption_text="Orders service peak load stays below 100 requests per second.",
        metric="http_requests_total",
        aggregation=Aggregation.RATE_SUM,
        comparator=Comparator.LE,
        threshold=100,
        unit="requests/s",
        scope={"service": "orders", "env": "prod"},
        lookback_seconds=600,
        step_seconds=15,
        persistence_seconds=120,
        min_coverage=0.8,
        max_staleness_seconds=60,
    )
    fields.update(overrides)
    return AssumptionCheckSpec(**fields)


class FakeSource:
    """Test double implementing MetricsSource."""

    def __init__(self, samples, *, exists=True, fail=False):
        self.samples, self.exists, self.fail = samples, exists, fail
        self.queries = []

    def describe(self):
        return "fake"

    def series_exists(self, match, start, end):
        if self.fail:
            raise QueryError("backend down")
        return self.exists

    def query_range(self, query, start, end, step):
        self.queries.append(query)
        if query.startswith("max(timestamp("):
            return [(ts, ts) for ts, _ in self.samples]  # raw scrape times
        return self.samples


def series(value_fn, *, start=T - 600, end=T, step=15):
    out, ts = [], start
    while ts <= end:
        value = value_fn(ts)
        if value is not None:
            out.append((ts, value))
        ts += step
    return out


class SpecTests(unittest.TestCase):
    def test_round_trip(self):
        original = spec()
        again = AssumptionCheckSpec.from_dict(json.loads(original.to_json()))
        self.assertEqual(original, again)

    def test_rejects_unsafe_or_incomplete_specs(self):
        with self.assertRaises(SpecError):
            spec(metric='x"} or vector(1)')
        with self.assertRaises(SpecError):
            spec(scope={})
        with self.assertRaises(SpecError):
            spec(scope={"__name__": "x"})
        with self.assertRaises(SpecError):
            spec(aggregation="HISTOGRAM_QUANTILE", metric="http_request_duration_seconds")
        with self.assertRaises(SpecError):
            spec(persistence_seconds=10_000)
        with self.assertRaises(SpecError):
            AssumptionCheckSpec.from_dict({**spec().to_dict(), "surprise": 1})

    def test_query_escapes_label_values(self):
        query = build_query(spec(scope={"service": 'a"b'}))
        self.assertEqual(query, 'sum(rate(http_requests_total{service="a\\"b"}[60s]))')
        hq = build_query(
            spec(
                metric="http_request_duration_seconds",
                aggregation=Aggregation.HISTOGRAM_QUANTILE,
                quantile=0.99,
            )
        )
        self.assertTrue(hq.startswith("histogram_quantile(0.99, sum by (le) (rate("))


class ErrorRatioTests(unittest.TestCase):
    def ratio_spec(self, **kw):
        base = dict(aggregation=Aggregation.ERROR_RATIO, metric="request_duration_seconds_count",
                    threshold=0.01, unit="ratio", error_label="status_code", error_regex="5..")
        base.update(kw)
        return spec(**base)

    def test_query_keeps_zero_when_no_errors(self):
        query = build_query(self.ratio_spec())
        self.assertIn('status_code=~"5.."', query)
        self.assertIn("* 0", query)
        self.assertTrue(query.endswith('/ sum(rate(request_duration_seconds_count{env="prod",service="orders"}[60s]))'))

    def test_validation(self):
        with self.assertRaises(SpecError):
            self.ratio_spec(error_regex='5.."}or vector(1)#')
        with self.assertRaises(SpecError):
            self.ratio_spec(threshold=5)
        with self.assertRaises(SpecError):
            self.ratio_spec(error_label="service")
        with self.assertRaises(SpecError):
            spec(error_label="status_code", error_regex="5..")

    def test_sustained_error_ratio_contradicts(self):
        verdict = evaluate(self.ratio_spec(), FakeSource(series(lambda ts: 0.2 if ts > T - 300 else 0.0)), T)
        self.assertEqual(verdict.status, AggregateStatus.CONTRADICTED)


class EvaluatorTests(unittest.TestCase):
    def check(self, samples, **kw):
        source_kw = {k: kw.pop(k) for k in ("exists", "fail") if k in kw}
        return evaluate(spec(**kw), FakeSource(samples, **source_kw), T)

    def test_within_bound(self):
        verdict = self.check(series(lambda ts: 80.0))
        self.assertEqual((verdict.status, verdict.reason), (AggregateStatus.SUPPORTED, ReasonCode.WITHIN_BOUND))
        self.assertEqual(verdict.coverage, 1.0)

    def test_sustained_violation_contradicts(self):
        verdict = self.check(series(lambda ts: 150.0 if ts >= T - 300 else 80.0))
        self.assertEqual(verdict.status, AggregateStatus.CONTRADICTED)
        self.assertEqual(verdict.reason, ReasonCode.VIOLATION_PERSISTED)
        self.assertGreaterEqual(verdict.longest_violation_seconds, 120)

    def test_brief_excursion_is_tolerated(self):
        verdict = self.check(series(lambda ts: 150.0 if T - 300 <= ts < T - 255 else 80.0))
        self.assertEqual(verdict.status, AggregateStatus.SUPPORTED)
        self.assertEqual(verdict.reason, ReasonCode.TRANSIENT_EXCURSIONS_ONLY)

    def test_gap_breaks_a_violation_run(self):
        def value(ts):
            if T - 300 <= ts < T - 225 or T - 195 <= ts < T - 120:
                return 150.0
            if T - 225 <= ts < T - 195:
                return None  # missing scrapes split the run
            return 80.0

        verdict = self.check(series(value))
        self.assertEqual(verdict.reason, ReasonCode.GAP_DURING_BREACH)
        legacy = evaluate(spec(), FakeSource(series(value)), T, legacy_v1=True)
        self.assertEqual(legacy.status, AggregateStatus.SUPPORTED)

    def test_stale_data_abstains(self):
        verdict = self.check(series(lambda ts: 80.0 if ts <= T - 200 else None))
        self.assertEqual((verdict.status, verdict.reason), (AggregateStatus.UNCERTAIN, ReasonCode.STALE))

    def test_stale_but_valid_counterexample_still_contradicts(self):
        verdict = self.check(series(lambda ts: 150.0 if ts <= T - 200 else None))
        self.assertEqual(verdict.status, AggregateStatus.CONTRADICTED)
        self.assertTrue(verdict.stale)

    def test_low_coverage_abstains(self):
        verdict = self.check(series(lambda ts: 80.0 if int(ts) % 45 == 0 or ts >= T - 30 else None))
        self.assertEqual(verdict.reason, ReasonCode.INSUFFICIENT_COVERAGE)

    def test_missing_scope_and_no_data_and_failure(self):
        self.assertEqual(self.check([], exists=False).reason, ReasonCode.SCOPE_NOT_OBSERVED)
        self.assertEqual(self.check([]).reason, ReasonCode.NO_DATA)
        self.assertEqual(self.check([], fail=True).reason, ReasonCode.QUERY_FAILED)

    def test_freshness_uses_raw_scrapes_not_derived_series(self):
        class SmearingSource(FakeSource):
            def query_range(self, query, start, end, step):
                if query.startswith("max(timestamp("):
                    return [(ts, ts) for ts, _ in self.samples if ts <= T - 120]
                return self.samples

        verdict = evaluate(spec(), SmearingSource(series(lambda ts: 80.0)), T)
        self.assertEqual(verdict.reason, ReasonCode.STALE)
        self.assertEqual(verdict.newest_sample_age_seconds, 120)

    def test_nan_and_out_of_window_samples_ignored(self):
        samples = [(T - 5000, 999.0)] + series(lambda ts: float("nan") if ts < T - 60 else 80.0)
        verdict = self.check(samples)
        self.assertEqual(verdict.reason, ReasonCode.INSUFFICIENT_COVERAGE)
        self.assertEqual(verdict.observed_max, 80.0)

    def test_lower_bound_comparator(self):
        verdict = self.check(series(lambda ts: 5.0), comparator=Comparator.GE, threshold=10)
        self.assertEqual(verdict.status, AggregateStatus.CONTRADICTED)

    def test_zero_persistence_any_violation_contradicts(self):
        verdict = self.check(series(lambda ts: 101.0 if ts == T - 300 else 80.0), persistence_seconds=0)
        self.assertEqual(verdict.status, AggregateStatus.CONTRADICTED)


class TemplateBaselineTests(unittest.TestCase):
    def test_parses_units(self):
        self.assertEqual(parse_claim("at most 6,000 requests per minute")[:2], (Comparator.LE, 100.0))
        self.assertEqual(parse_claim("p99 latency under 250 ms")[1], 0.25)
        self.assertEqual(parse_claim("payloads below 2 MB")[1], 2e6)
        self.assertIsNone(parse_claim("the team knows Java well"))

    def test_translates_with_operator_scope(self):
        result = translate_template(
            assumption_id="a1",
            assumption_text="We expect fewer than 100 requests per second.",
            catalog=CATALOG,
            scope={"service": "orders", "env": "prod"},
        )
        self.assertEqual(result.metric, "http_requests_total")
        self.assertEqual(result.scope, {"service": "orders", "env": "prod"})

    def test_never_broaden_a_requested_scope(self):
        for text in ("Under 100 requests per second", "At most 1% of requests fail"):
            result = translate_template(
                assumption_id="a", assumption_text=text,
                catalog=[dict(CATALOG[0], labels=["status_code", "service"])],
                scope={"service": "orders", "env": "prod"})
            self.assertIsNone(result)


class TemplatePolicyTests(unittest.TestCase):
    def test_policy_numbers_are_not_claims(self):
        from driftwatch.experiment.policy import policy_text

        scope = "This assumption concerns the 'front-end' service in the 'prod' environment."
        spec_none = translate_template(assumption_id="a", assumption_text="There are no real users yet.",
                                       catalog=CATALOG, scope={"service": "front-end"},
                                       context=scope + "\n\n" + policy_text())
        self.assertIsNone(spec_none)
        spec = translate_template(assumption_id="a", assumption_text="There are no real users yet.",
                                  catalog=CATALOG, scope={"service": "front-end"},
                                  context=scope + " It holds while it receives at most 100 requests per second."
                                  + "\n\n" + policy_text())
        self.assertEqual((spec.threshold, spec.persistence_seconds), (100.0, 120))


class ScriptedClient:
    """Test double returning fixed replies in order; models no provider behaviour."""

    model = "scripted"

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def complete(self, messages, *, temperature=0.0):
        self.calls.append(messages)
        return Completion(self.replies.pop(0), self.model, f"h{len(self.calls)}", 0.0, {})


GOOD = {
    "checkable": True,
    "spec": {
        "metric": "http_requests_total",
        "aggregation": "RATE_SUM",
        "quantile": None,
        "comparator": "<=",
        "threshold": 100,
        "unit": "requests/s",
        "scope": {"service": "orders", "env": "prod"},
        "global_scope": False,
        "rate_window_seconds": 60,
        "lookback_seconds": 900,
        "step_seconds": 15,
        "persistence_seconds": 120,
        "min_coverage": 0.8,
        "max_staleness_seconds": 60,
        "interpretation_notes": "peak read as 1-minute rate",
    },
}


class TranslatorTests(unittest.TestCase):
    def run_translate(self, replies, **kw):
        client = ScriptedClient(replies)
        result = translate(
            client, assumption_id="a1", assumption_text="below 100 rps", catalog=CATALOG, **kw
        )
        return result, client

    def test_valid_spec_in_code_fence(self):
        result, _ = self.run_translate(["```json\n" + json.dumps(GOOD) + "\n```"])
        self.assertEqual(result.status, TranslationStatus.SPEC)
        self.assertEqual(result.spec.origin, "LLM:scripted")

    def test_not_checkable(self):
        result, _ = self.run_translate([json.dumps({"checkable": False, "reason": "cost"})])
        self.assertEqual(result.status, TranslationStatus.NOT_CHECKABLE)

    def test_repair_on_catalog_violation(self):
        bad = json.loads(json.dumps(GOOD))
        bad["spec"]["scope"] = {"region": "eu"}
        result, client = self.run_translate([json.dumps(bad), json.dumps(GOOD)])
        self.assertEqual(result.status, TranslationStatus.SPEC)
        self.assertEqual(result.attempts, 2)
        self.assertIn("region", client.calls[1][-1].content)

    def test_no_repair_ablation_reports_invalid(self):
        bad = json.loads(json.dumps(GOOD))
        bad["spec"]["aggregation"] = "GAUGE_MAX"
        result, _ = self.run_translate([json.dumps(bad)], max_repairs=0)
        self.assertEqual(result.status, TranslationStatus.INVALID)
        self.assertTrue(any("does not suit" in e for e in result.errors))

    def test_garbage_reply(self):
        result, _ = self.run_translate(["I cannot", "still no"])
        self.assertEqual(result.status, TranslationStatus.INVALID)

    def test_extract_json_ignores_prose(self):
        self.assertEqual(extract_json('Sure! {"checkable": false} hope it helps'), {"checkable": False})


class ReplayTests(unittest.TestCase):
    def test_recording_round_trip_and_miss(self):
        from driftwatch.runtime.llm import LLMError, request_hash

        messages = [Message("user", "hi")]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rec.jsonl"
            digest = request_hash("m", messages, 0.0)
            _append_recording(path, "m", 0.0, messages, Completion("ok", "m-1", digest, 0.5, {}))
            client = ReplayClient(path, "m")
            self.assertEqual(client.complete(messages).text, "ok")
            self.assertTrue(client.complete(messages).replayed)
            with self.assertRaises(LLMError):
                client.complete([Message("user", "other")])


if __name__ == "__main__":
    unittest.main()


class FallbackTests(unittest.TestCase):
    def test_falls_through_to_next_provider(self):
        from driftwatch.runtime.llm import FallbackClient, LLMError

        class Down:
            model = "down"

            def complete(self, messages, *, temperature=0.0):
                raise LLMError("HTTP 429 from provider")

        class Up:
            model = "up"

            def complete(self, messages, *, temperature=0.0):
                return Completion("ok", "up", "h", 0.0, {})

        self.assertEqual(FallbackClient([Down(), Up()]).complete([Message("user", "x")]).model, "up")
        with self.assertRaises(LLMError):
            FallbackClient([Down()]).complete([Message("user", "x")])


class RecommendTests(unittest.TestCase):
    def test_every_reason_gets_a_grounded_recommendation(self):
        from driftwatch.runtime.recommend import recommend

        s = spec().to_dict()
        for reason in ReasonCode:
            verdict = {"reason": reason.value, "observed_max": 250.0, "observed_min": 40.0, "coverage": 0.5,
                       "newest_sample_age_seconds": 300.0, "longest_violation_seconds": 300.0,
                       "violation_runs": [[T - 300, T]], "window_start": T - 600, "evaluated_at": T,
                       "query": "q"}
            recs = recommend(verdict, s, adr_title="ADR-7")
            self.assertEqual(len(recs) >= 1, True, reason)
            text = " ".join(r["title"] + " " + r["action"] for r in recs).lower()
            self.assertNotIn("decision is wrong", text)
            self.assertEqual(recs[0]["evidence"]["query"], "q")
        broken = recommend({"reason": "VIOLATION_PERSISTED", "observed_max": 250.0,
                            "longest_violation_seconds": 300.0, "violation_runs": [[T - 300, T]]}, s,
                           adr_title="ADR-7")
        self.assertIn("Review the decision in 'ADR-7'", broken[0]["action"])


class ReviewRegressionTests(unittest.TestCase):
    def test_repeated_scrapes_cannot_establish_persistence(self):
        class Outage(FakeSource):
            def query_range(self, query, start, end, step):
                if query.startswith("max(timestamp("):
                    return [(t, min(t, T - 570)) for t, _ in self.samples]
                return self.samples

        source = Outage(series(lambda ts: 130))
        v = evaluate(spec(rate_window_seconds=300), source, T)
        self.assertEqual(v.reason, ReasonCode.STALE)
        self.assertEqual(v.longest_violation_seconds, 30)
        self.assertEqual(v.discarded_points, 38)
        self.assertEqual(evaluate(spec(), source, T, legacy_v1=True).reason, ReasonCode.VIOLATION_PERSISTED)

    def test_two_points_one_minute_apart_do_not_make_two_minutes(self):
        s = spec(step_seconds=60)
        source = FakeSource([(T-60, 200), (T, 200)])
        self.assertEqual(evaluate(s, source, T).reason, ReasonCode.INSUFFICIENT_COVERAGE)
        source = FakeSource([(T-120, 200), (T-60, 200), (T, 200)])
        self.assertEqual(evaluate(s, source, T).reason, ReasonCode.VIOLATION_PERSISTED)

    def test_grounding_rejects_units_and_uses_policy(self):
        from driftwatch.runtime.grounding import ground_limit

        draft = spec(rate_window_seconds=300, step_seconds=60)
        check, _ = ground_limit(draft, "At most 100 RPS", "")
        self.assertEqual((check.rate_window_seconds, check.step_seconds), (60, 15))
        for text in ["Under 100 users per hour", "Under 100 seconds", "At least 100 RPS",
                     "Below 100 RPS for 10 minutes", "Under 100 RPS and under 20 RPS"]:
            with self.assertRaises(ValueError):
                ground_limit(draft, text, "")
        latency = spec(metric="request_seconds", aggregation="HISTOGRAM_QUANTILE",
                       unit="seconds", threshold=.25, quantile=.95)
        self.assertEqual(ground_limit(latency, "p95 below 250 ms", "")[0].threshold, .25)
        with self.assertRaises(ValueError):
            ground_limit(latency, "p99 below 250 ms", "")

    def test_latency_harness_does_not_shorten_persistence(self):
        from driftwatch.experiment.methods import Case, Template

        result = Template(FakeSource([]), []).assess(
            None, {"spec": spec().to_dict()}, Case("test", "early", T - 40, T))
        self.assertEqual(result.status, "UNCERTAIN")
        self.assertIn("persistence", result.reason)

    def test_infinite_quantile_is_a_breach_not_missing_data(self):
        verdict = evaluate(spec(), FakeSource(series(lambda ts: float("inf"))), T)
        self.assertEqual(verdict.status, AggregateStatus.CONTRADICTED)

    def test_freshness_unknown_fails_closed(self):
        class NoTimestamps(FakeSource):
            def query_range(self, query, start, end, step):
                if query.startswith("max(timestamp("):
                    raise QueryError("down")
                return self.samples

        verdict = evaluate(spec(), NoTimestamps(series(lambda ts: 80.0)), T)
        self.assertEqual((verdict.reason, verdict.newest_sample_age_seconds), (ReasonCode.STALE, None))

    def test_error_label_must_exist_on_metric(self):
        from driftwatch.runtime.translator import validate_against_catalog

        bad = spec(aggregation=Aggregation.ERROR_RATIO, threshold=0.01, unit="ratio",
                   error_label="status", error_regex="5..")
        self.assertTrue(any("error label" in e for e in validate_against_catalog(bad, CATALOG)))

    def test_trailing_newline_and_huge_windows_rejected(self):
        with self.assertRaises(SpecError):
            spec(metric="http_requests_total\n")
        with self.assertRaises(SpecError):
            spec(lookback_seconds=10**9)
        with self.assertRaises(SpecError):
            spec(min_coverage="0.9")


class PrivateModeTests(unittest.TestCase):
    def test_private_mode_uses_only_local_model(self):
        import os
        from unittest import mock

        from driftwatch.runtime.llm import data_flow, product_client_from_env

        env = {"DRIFTWATCH_PRIVATE_MODE": "true", "DRIFTWATCH_LLM_PROVIDER": "gemini",
               "DRIFTWATCH_LLM_MODEL": "cloud-model", "DRIFTWATCH_LLM_API_KEY": "k",
               "DRIFTWATCH_LLM_FALLBACKS": "groq:x", "GROQ_API_KEY": "g"}
        with mock.patch.dict(os.environ, env, clear=False):
            client = product_client_from_env()
            self.assertEqual([c.model for c in client.clients], ["llama3.1:8b"])
            self.assertIn("127.0.0.1:11434", client.clients[0].base_url)
            flow = data_flow()
            self.assertTrue(flow["private_mode"])
            self.assertTrue(any("runtime metric values" in x for x in flow["never_sent_to_llm"]))


class ForecastTests(unittest.TestCase):
    class Hourly(FakeSource):
        def __init__(self, daily):  # daily peak value per day index
            self.daily = daily

        def query_range(self, query, start, end, step):
            out = []
            for i in range(int((end - start) // 3600) + 1):
                ts = start + i * 3600
                day = int((ts - start) // 86400)
                out.append((ts, self.daily(day) if (i % 24) == 12 else self.daily(day) * 0.5))
            return out

    def test_rising_trend_warns_with_eta(self):
        from driftwatch.runtime.forecast import forecast

        # Daily peak 40, 45, 50, ... (+5/day) against a bound of 100.
        result = forecast(spec(), self.Hourly(lambda d: 40 + 5 * d), T, days=10)
        self.assertEqual(result["status"], "TRENDING_TO_BREACH")
        self.assertAlmostEqual(result["slope_per_day"], 5.0, places=3)
        self.assertAlmostEqual(result["eta_days"], (100 - 85) / 5, places=1)  # last day 9 -> 85

    def test_flat_or_far_or_noisy_does_not_warn(self):
        from driftwatch.runtime.forecast import forecast

        self.assertEqual(forecast(spec(), self.Hourly(lambda d: 60.0), T, days=10)["status"], "STABLE")
        slow = forecast(spec(), self.Hourly(lambda d: 10 + 0.5 * d), T, days=10)  # ~170 days away
        self.assertEqual(slow["status"], "STABLE")
        noisy = forecast(spec(), self.Hourly(lambda d: [20, 90, 15, 85, 25, 95, 10, 80, 30, 92][d % 10]), T, days=10)
        self.assertEqual(noisy["status"], "STABLE")
        short = forecast(spec(), self.Hourly(lambda d: 50.0), T, days=3)
        self.assertEqual(short["status"], "INSUFFICIENT_HISTORY")
        self.assertEqual(short["daily"], [{"day": d, "value": 50.0} for d in range(3)])
        self.assertNotIn("eta_days", short)

    def test_warning_reaches_recommendations(self):
        from driftwatch.runtime.recommend import recommend

        recs = recommend({"reason": "WITHIN_BOUND", "observed_min": 40, "observed_max": 85,
                          "forecast": {"status": "TRENDING_TO_BREACH", "eta_days": 3.0, "slope_per_day": 5.0,
                                       "r2": 0.99}}, spec().to_dict(), adr_title="ADR-9")
        self.assertEqual(recs[0]["kind"], "EARLY_WARNING")
        self.assertIn("about 3 days", recs[0]["title"])
        self.assertIn("projection, not an observed violation", recs[0]["action"])
