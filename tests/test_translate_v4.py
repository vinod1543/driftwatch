"""Engineering tests for translate-v4 and the frozen translate-v3 (no network, scripted clients).

The v3 hashes below were computed from the translate-v3 code BEFORE translate-v4 was
added. If any of them changes, translate-v3 has changed and recorded runs (replayed by
request hash) are no longer reproducible.
"""

import hashlib
import json
import unittest

from driftwatch.experiment.methods import (
    ALL_METHODS,
    V4_METHODS,
    DriftWatch,
    DriftWatchV4,
    Item,
    ProviderUnavailable,
)
from driftwatch.runtime import translator as t
from driftwatch.runtime.llm import Completion, LLMError, request_hash

CATALOG = [
    {"name": "request_duration_seconds", "type": "histogram", "help": "Request latency",
     "labels": ["service", "env", "status_code"]},
    {"name": "request_duration_seconds_count", "type": "counter", "help": "Request count",
     "labels": ["service", "env", "status_code"]},
    {"name": "process_resident_memory_bytes", "type": "gauge", "help": "RSS", "labels": ["service", "env"]},
]
CONTEXT = "Scope: service=orders, env=prod. It holds while the 5xx share stays at most 1%."
TEXT = "Orders should rarely fail."

V3_SYSTEM_PROMPT_SHA256 = "fa597e2ab62b3e1917388727ecbed9fa4bda7a26b8b349c9177ee1e1012cf058"
V3_BUILD_MESSAGES_SHA256 = "c57129b0b313a39c2b817e02e00ae4c6651e6bb93033977a98cc993c6040b2d4"
V3_REQUEST_HASHES = (  # first call and repair call of the scripted flow in test_v3_repair_flow
    "de719cdf0edcda97b4dc6617bea674c0b16b8221e1af89ba888a8c6ec5d7a897",
    "3ae72bc4329d772a1675bd16315d1e4711c94e742bee99754c0a8fe1568ee714",
)
V3_REPAIR_TEXT = (
    "The reply was rejected:\n- aggregation ERROR_RATIO does not suit histogram metric "
    "'request_duration_seconds'; use one of ['HISTOGRAM_QUANTILE']\nReturn one corrected JSON object only."
)


def spec_reply(metric="request_duration_seconds", aggregation="ERROR_RATIO", **overrides):
    spec = {"metric": metric, "aggregation": aggregation, "quantile": None, "error_label": "status_code",
            "error_regex": "5..", "comparator": "<=", "threshold": 0.01, "unit": "ratio",
            "scope": {"service": "orders", "env": "prod"}, "global_scope": False,
            "rate_window_seconds": 60, "lookback_seconds": 900, "step_seconds": 15,
            "persistence_seconds": 120, "min_coverage": 0.8, "max_staleness_seconds": 60,
            "interpretation_notes": "x"}
    spec.update(overrides)
    return json.dumps({"checkable": True, "spec": spec})


def messages_sha256(messages):
    return hashlib.sha256(json.dumps([[m.role, m.content] for m in messages]).encode("utf-8")).hexdigest()


class Scripted:
    """Test double: fixed replies in order, real request hashes; models no provider behaviour."""

    model = "scripted"

    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

    def complete(self, messages, *, temperature=0.0):
        self.calls.append((messages, temperature))
        return Completion(self.replies.pop(0), self.model, request_hash(self.model, messages, temperature), 0.0, {})


class FrozenV3Tests(unittest.TestCase):
    def test_v3_prompt_and_messages_unchanged(self):
        self.assertEqual(t.PROMPT_VERSION, "translate-v3")
        self.assertEqual(hashlib.sha256(t.SYSTEM_PROMPT.encode("utf-8")).hexdigest(), V3_SYSTEM_PROMPT_SHA256)
        self.assertEqual(messages_sha256(t.build_messages(TEXT, CATALOG, CONTEXT)), V3_BUILD_MESSAGES_SHA256)
        explicit = t.build_messages(TEXT, CATALOG, CONTEXT, version=t.PROMPT_VERSION)
        self.assertEqual(messages_sha256(explicit), V3_BUILD_MESSAGES_SHA256)

    def test_v3_repair_flow_request_hashes_unchanged(self):
        client = Scripted([spec_reply(), spec_reply()])
        result = t.translate(client, assumption_id="a1", assumption_text=TEXT, catalog=CATALOG, context=CONTEXT)
        self.assertEqual(result.status, t.TranslationStatus.INVALID)
        self.assertEqual(tuple(c.request_hash for c in result.completions), V3_REQUEST_HASHES)
        self.assertEqual(client.calls[1][0][-1].content, V3_REPAIR_TEXT)
        self.assertEqual(result.to_dict()["prompt_version"], "translate-v3")

    def test_driftwatch_v3_records_v3(self):
        state = DriftWatch(None, CATALOG, Scripted(['{"checkable": false, "reason": "cost"}'])).interpret(
            Item("a1", TEXT, "orders", "prod", CONTEXT))
        self.assertEqual(state["prompt_version"], "translate-v3")

    def test_default_method_list_excludes_v4(self):
        self.assertNotIn("driftwatch-v4", ALL_METHODS)
        self.assertEqual(list(ALL_METHODS), ["driftwatch", "driftwatch-no-fresh", "driftwatch-no-scope",
                                             "driftwatch-no-persist", "template", "llm-promql", "llm-direct"])
        self.assertIs(V4_METHODS["driftwatch-v4"], DriftWatchV4)


class TranslateV4Tests(unittest.TestCase):
    def run_v4(self, replies, **kw):
        client = Scripted(replies)
        result = t.translate_v4(client, assumption_id="a1", assumption_text=TEXT, catalog=CATALOG,
                                context=CONTEXT, **kw)
        return result, client

    def test_v4_prompt_contains_new_rules(self):
        messages = t.build_messages(TEXT, CATALOG, CONTEXT, version=t.TRANSLATE_V4_VERSION)
        system = messages[0].content
        self.assertEqual(system, t.SYSTEM_PROMPT_V4)
        self.assertNotEqual(system, t.SYSTEM_PROMPT)
        self.assertIn("takes precedence over vague or qualitative wording", system)
        self.assertIn("Do not answer checkable=false merely", system)
        self.assertIn("counter <name>_count", system)
        self.assertIn("never the histogram base name", system)
        self.assertIn("HISTOGRAM_QUANTILE on the histogram base name", system)
        # the user message is shared with v3
        self.assertEqual(messages[1], t.build_messages(TEXT, CATALOG, CONTEXT)[1])

    def test_unknown_version_rejected(self):
        with self.assertRaises(ValueError):
            t.build_messages(TEXT, CATALOG, CONTEXT, version="translate-v9")

    def test_repair_names_count_counter_for_error_ratio_and_rate_sum(self):
        rate = {"error_label": None, "error_regex": None, "threshold": 100, "unit": "requests/s"}
        for aggregation, extra in (("ERROR_RATIO", {}), ("RATE_SUM", rate)):
            with self.subTest(aggregation=aggregation):
                good = spec_reply(metric="request_duration_seconds_count", aggregation=aggregation, **extra)
                result, client = self.run_v4([spec_reply(aggregation=aggregation, **extra), good])
                self.assertEqual(result.status, t.TranslationStatus.SPEC)
                self.assertEqual(result.attempts, 2)
                repair = client.calls[1][0][-1].content
                self.assertIn("does not suit histogram metric 'request_duration_seconds'", repair)
                self.assertIn("use its counter 'request_duration_seconds_count'", repair)
                self.assertIn("labels: service, env, status_code", repair)
                self.assertIn(f"catalogue metrics that suit {aggregation}: request_duration_seconds_count [counter]",
                              repair)
                self.assertNotIn("process_resident_memory_bytes", repair)

    def test_repair_lists_suitable_metrics_for_unknown_metric(self):
        _, client = self.run_v4([spec_reply(metric="http_errors_total"), spec_reply(metric="nope")])
        repair = client.calls[1][0][-1].content
        self.assertIn("'http_errors_total' is not in the catalogue", repair)
        self.assertIn("catalogue metrics that suit ERROR_RATIO: request_duration_seconds_count [counter]", repair)

    def test_no_hints_when_metric_suits_aggregation(self):
        bad_label = spec_reply(metric="request_duration_seconds_count", scope={"region": "eu"})
        _, client = self.run_v4([bad_label, spec_reply(metric="request_duration_seconds_count")])
        repair = client.calls[1][0][-1].content
        self.assertIn("label 'region' is not available", repair)
        self.assertNotIn("catalogue metrics that suit", repair)

    def test_checkable_false_still_accepted(self):
        result, client = self.run_v4(['{"checkable": false, "reason": "cost"}'])
        self.assertEqual(result.status, t.TranslationStatus.NOT_CHECKABLE)
        self.assertEqual((result.reason, result.attempts, len(client.calls)), ("cost", 1, 1))
        self.assertEqual(result.to_dict()["prompt_version"], "translate-v4")

    def test_temperature_zero_and_at_most_one_repair(self):
        result, client = self.run_v4(["no json", "still no json", "never asked"])
        self.assertEqual(result.status, t.TranslationStatus.INVALID)
        self.assertEqual((result.attempts, len(client.calls)), (2, 2))
        self.assertTrue(all(temp == 0.0 for _, temp in client.calls))
        self.assertEqual(result.prompt_version, "translate-v4")

    def test_v4_request_hashes_differ_from_v3(self):
        v3 = t.translate(Scripted([spec_reply(), spec_reply()]), assumption_id="a1", assumption_text=TEXT,
                         catalog=CATALOG, context=CONTEXT)
        v4, _ = self.run_v4([spec_reply(), spec_reply()])
        self.assertTrue(set(c.request_hash for c in v3.completions).isdisjoint(
            c.request_hash for c in v4.completions))


class DriftWatchV4Tests(unittest.TestCase):
    def item(self):
        return Item("a1", TEXT, "orders", "prod", CONTEXT)

    def test_interpret_uses_v4_and_own_interpretation_key(self):
        client = Scripted([spec_reply(metric="request_duration_seconds_count")])
        method = DriftWatchV4(None, CATALOG, client)
        state = method.prepare(self.item())
        self.assertEqual((state["status"], state["prompt_version"]), ("SPEC", "translate-v4"))
        self.assertEqual(client.calls[0][0][0].content, t.SYSTEM_PROMPT_V4)
        self.assertEqual((method.name, getattr(method, "interpretation_key", method.name)),
                         ("driftwatch-v4", "driftwatch-v4"))

    def test_provider_outage_raises_provider_unavailable(self):
        class Down:
            model = "down"

            def complete(self, messages, **kwargs):
                raise LLMError("HTTP 429 from provider")

        with self.assertRaises(ProviderUnavailable):
            DriftWatchV4(None, CATALOG, Down()).prepare(self.item())


if __name__ == "__main__":
    unittest.main()
