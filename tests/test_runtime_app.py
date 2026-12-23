"""Application acceptance checks for runtime assumption monitoring.

Metric samples and LLM replies are test doubles for engineering checks only.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

try:
    from fastapi.testclient import TestClient

    from driftwatch.application.api import create_app
    from driftwatch.application.config import Settings
    from driftwatch.application.database import upgrade_database
    from driftwatch.application.runtime_checks import RuntimeChecks
    from driftwatch.runtime.llm import Completion

    APP_AVAILABLE = True
except ModuleNotFoundError:
    APP_AVAILABLE = False

NOW = datetime(2026, 11, 17, 12, 0, tzinfo=UTC)
CATALOG = [{"name": "request_duration_seconds_count", "type": "counter", "help": "requests",
            "labels": ["env", "service", "status_code"]}]
DRAFT = {"checkable": True, "spec": {
    "metric": "request_duration_seconds_count", "aggregation": "RATE_SUM", "quantile": None,
    "comparator": "<=", "threshold": 100, "unit": "requests/s",
    "scope": {"service": "front-end", "env": "prod"}, "global_scope": False,
    "rate_window_seconds": 60, "lookback_seconds": 600, "step_seconds": 15,
    "persistence_seconds": 120, "min_coverage": 0.8, "max_staleness_seconds": 60,
    "interpretation_notes": "test"}}


class Metrics:
    """Constant-rate test double with fresh raw scrapes; ``rate`` can be changed."""

    rate = 50.0

    def describe(self):
        return "test"

    def series_exists(self, match, start, end):
        return True

    def query_range(self, query, start, end, step):
        points = range(int(start), int(end) + 1, step)
        if query.startswith("max(timestamp("):
            return [(t, float(t)) for t in points]
        return [(t, Metrics.rate) for t in points]

    def metric_catalog(self, exclude_prefixes=()):
        return CATALOG


class ScriptedLLM:
    model = "scripted"

    def complete(self, messages, *, temperature=0.0):
        return Completion(json.dumps(DRAFT), "scripted", "h", 0.0, {})


@unittest.skipUnless(APP_AVAILABLE, "Install the app and dev extras to test the application")
class RuntimeAppTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        url = os.environ.get(
            "DRIFTWATCH_TEST_DATABASE_URL", "sqlite:///" + (Path(self.temp.name) / "rt.db").as_posix()
        )
        self.settings = Settings(url, "test-key-" + "a" * 40, workspace_id="test-" + str(uuid4()))
        upgrade_database(url)
        self.clock = [NOW]
        factory = lambda store: RuntimeChecks(  # noqa: E731
            store, metrics=Metrics, llm=ScriptedLLM, clock=lambda: self.clock[0]
        )
        self.client = TestClient(create_app(self.settings, runtime_factory=factory))
        self.client.__enter__()
        self.h = {"Authorization": "Bearer " + self.settings.api_key}
        Metrics.rate = 50.0

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.temp.cleanup()

    def test_historical_recovery_is_separate_from_monitoring(self):
        from test_recovery import archive_server

        c, h = self.client, self.h
        root = "/api/v1/runtime"
        aid = c.post(f"{root}/assumptions", headers=h, json={
            "text": "Traffic will stay below 100 requests per second.", "source_title": "ADR-7",
            "service": "front-end", "environment": "prod"}).json()["id"]
        path = f"{root}/assumptions/{aid}"
        sid = c.post(path + "/draft", headers=h).json()["id"]
        check = f"{root}/specs/{sid}"
        c.post(check + "/approve", headers=h, json={"approved_by": "student"})
        start = int(NOW.timestamp()) - 600

        def partial(self, query, begin, end, step):
            return [(t, t if "timestamp(" in query else 200 if t < start + 120 else 50)
                    for t in range(int(begin), int(end) + 1, step) if t != start + 120]

        with patch.object(Metrics, "query_range", partial):
            first = c.post(check + "/evaluate", headers=h).json()
        self.assertEqual(first["reason"], "POSSIBLE_HIDDEN_BREACH")
        self.assertTrue(first["recoverable"])
        self.assertNotIn("_snapshot", first["detail"])
        url = f"{root}/verdicts/{first['id']}/recoveries"
        with patch.dict(os.environ, {"DRIFTWATCH_ARCHIVE_URL": ""}):
            self.assertEqual(c.post(url, headers=h, json={}).status_code, 422)
        with archive_server(lambda t, raw: t if raw else 200) as (archive, calls), patch.dict(
                os.environ, {"DRIFTWATCH_ARCHIVE_URL": archive}):
            self.assertIn(c.post(url, json={}).status_code, (401, 403))
            for bad in ({"url": archive}, {"max_calls": 21}, {"max_bytes": 0}, {"strategy": "bogus"}):
                self.assertEqual(c.post(url, headers=h, json=bad).status_code, 422)
            self.assertEqual(calls, [])
            result = c.post(url, headers=h, json={"max_calls": 2})
            self.assertEqual(result.status_code, 201, result.text)
            self.assertEqual(result.json()["result"]["status"], "CONTRADICTED")
            self.assertEqual(len(calls), 2)
            self.assertEqual(calls[0][1:3], (start + 120, start + 120))
            for strategy in ("timed_range", "span"):
                result = c.post(url, headers=h, json={"strategy": strategy, "max_bytes": 1024})
                self.assertEqual(result.status_code, 201, result.text)
                self.assertEqual(result.json()["result"]["status"], "CONTRADICTED")
                self.assertEqual(result.json()["result"]["strategy"], strategy)
            self.assertEqual(len(calls), 6)
        detail = c.get(path, headers=h).json()
        self.assertEqual({r["strategy"] for r in detail["recoveries"]}, {"selective", "timed_range", "span"})
        self.assertTrue(all(r["ranges"] == [[120, 120]] for r in detail["recoveries"]))
        self.assertEqual(detail["latest_verdict"], first)
        self.assertEqual(detail["recoveries"][0]["verdict_id"], first["id"])
        self.assertEqual(detail["recoveries"][0]["accepted_offsets"], [120])
        self.assertEqual(c.get(path + "/verdicts", headers=h).json()["items"], [first])
        self.assertEqual(c.get(root + "/alerts", headers=h).json()["items"], [])
        report = c.get(path + "/report", headers=h).text
        self.assertIn("Historical reassessments", report)
        self.assertIn("**CONTRADICTED**", report)
        self.assertIn("**UNCERTAIN**", report)

    def test_full_monitoring_flow_with_alert(self):
        created = self.client.post("/api/v1/runtime/assumptions", headers=self.h, json={
            "text": "Traffic will stay below 100 requests per second.", "source_title": "ADR-7",
            "service": "front-end", "environment": "prod"})
        self.assertEqual(created.status_code, 201, created.text)
        aid = created.json()["id"]

        draft = self.client.post(f"/api/v1/runtime/assumptions/{aid}/draft", headers=self.h)
        self.assertEqual(draft.status_code, 201, draft.text)
        self.assertEqual(draft.json()["status"], "DRAFT")
        spec_id = draft.json()["id"]

        # Drafts are never monitored before a human approves them.
        self.assertEqual(self.client.post(f"/api/v1/runtime/specs/{spec_id}/evaluate", headers=self.h).status_code, 422)
        approved = self.client.post(f"/api/v1/runtime/specs/{spec_id}/approve", headers=self.h,
                                    json={"approved_by": "student"})
        self.assertEqual(approved.json()["status"], "APPROVED")

        first = self.client.post(f"/api/v1/runtime/specs/{spec_id}/evaluate", headers=self.h).json()
        self.assertEqual((first["status"], first["changed"]), ("SUPPORTED", False))
        self.assertEqual(first["detail"]["grid"]["breach"], "EXCLUDED")
        self.assertEqual(first["detail"]["evaluator_version"], "acs-eval-v3")
        Metrics.rate = 250.0
        self.clock[0] = NOW + timedelta(minutes=10)
        second = self.client.post(f"/api/v1/runtime/specs/{spec_id}/evaluate", headers=self.h).json()
        self.assertEqual((second["status"], second["previous_status"], second["changed"]),
                         ("CONTRADICTED", "SUPPORTED", True))

        alerts = self.client.get("/api/v1/runtime/alerts", headers=self.h).json()["items"]
        self.assertEqual([a["id"] for a in alerts], [second["id"]])
        self.client.post(f"/api/v1/runtime/alerts/{second['id']}/acknowledge", headers=self.h)
        self.assertEqual(self.client.get("/api/v1/runtime/alerts", headers=self.h).json()["items"], [])

        listed = self.client.get("/api/v1/runtime/assumptions", headers=self.h).json()["items"]
        self.assertEqual(listed[0]["latest_verdict"]["status"], "CONTRADICTED")
        rec = listed[0]["recommendations"][0]
        self.assertEqual((rec["priority"], rec["kind"]), ("high", "REVIEW_DECISION"))
        self.assertIn("ADR-7", rec["action"])
        self.assertIn("250", rec["title"])  # grounded in the observed evidence
        history = self.client.get(f"/api/v1/runtime/assumptions/{aid}/verdicts", headers=self.h).json()["items"]
        self.assertEqual([v["status"] for v in history], ["CONTRADICTED", "SUPPORTED"])

    def test_human_spec_validation_and_reapproval(self):
        aid = self.client.post("/api/v1/runtime/assumptions", headers=self.h, json={
            "text": "Under 100 rps.", "source_title": "ADR-1", "service": "front-end",
            "environment": "prod"}).json()["id"]
        bad = dict(DRAFT["spec"], scope={"region": "eu"})
        response = self.client.post(f"/api/v1/runtime/assumptions/{aid}/specs", headers=self.h, json={"spec": bad})
        self.assertEqual(response.status_code, 422)
        self.assertIn("region", response.text)
        ids = []
        for threshold in (100, 120):
            spec = dict(DRAFT["spec"], threshold=threshold)
            ids.append(self.client.post(f"/api/v1/runtime/assumptions/{aid}/specs", headers=self.h,
                                        json={"spec": spec}).json()["id"])
            self.client.post(f"/api/v1/runtime/specs/{ids[-1]}/approve", headers=self.h, json={"approved_by": "s"})
        specs = self.client.get(f"/api/v1/runtime/assumptions/{aid}", headers=self.h).json()["specs"]
        self.assertEqual([s["status"] for s in specs], ["RETIRED", "APPROVED"])

    def test_schedule_controls_monitoring(self):
        from driftwatch.application.runtime_checks import RuntimeChecks as RC

        aid = self.client.post("/api/v1/runtime/assumptions", headers=self.h, json={
            "text": "Under 100 rps.", "source_title": "ADR-2", "service": "front-end",
            "environment": "prod"}).json()["id"]
        sid = self.client.post(f"/api/v1/runtime/assumptions/{aid}/specs", headers=self.h,
                               json={"spec": DRAFT["spec"]}).json()["id"]
        approved = self.client.post(f"/api/v1/runtime/specs/{sid}/approve", headers=self.h,
                                    json={"approved_by": "s", "schedule": "hourly"}).json()
        self.assertEqual((approved["schedule"], approved["interval_seconds"]), ("hourly", 3600))
        store = self.client.app.state.store
        monitor = RC(store, metrics=Metrics, llm=ScriptedLLM, clock=lambda: self.clock[0])
        self.assertEqual(monitor.evaluate_due(), 1)            # never evaluated -> due
        self.clock[0] = NOW + timedelta(minutes=10)
        self.assertEqual(monitor.evaluate_due(), 0)            # hourly: not due yet
        self.clock[0] = NOW + timedelta(minutes=61)
        self.assertEqual(monitor.evaluate_due(), 1)            # due again
        weekly = self.client.post(f"/api/v1/runtime/specs/{sid}/schedule", headers=self.h,
                                  json={"schedule": "weekly"}).json()
        self.assertEqual(weekly["interval_seconds"], 604800)
        bad = self.client.post(f"/api/v1/runtime/specs/{sid}/schedule", headers=self.h, json={"schedule": "yearly"})
        self.assertEqual(bad.status_code, 422)

    def test_evidence_report(self):
        aid = self.client.post("/api/v1/runtime/assumptions", headers=self.h, json={
            "text": "Traffic stays low.", "source_title": "ADR-5", "service": "front-end",
            "environment": "prod"}).json()["id"]
        sid = self.client.post(f"/api/v1/runtime/assumptions/{aid}/specs", headers=self.h,
                               json={"spec": DRAFT["spec"]}).json()["id"]
        self.client.post(f"/api/v1/runtime/specs/{sid}/approve", headers=self.h, json={"approved_by": "s"})
        self.client.post(f"/api/v1/runtime/specs/{sid}/evaluate", headers=self.h)
        report = self.client.get(f"/api/v1/runtime/assumptions/{aid}/report", headers=self.h)
        self.assertEqual(report.status_code, 200)
        self.assertIn("text/markdown", report.headers["content-type"])
        for part in ("# DriftWatch evidence report: ADR-5", "## Approved check", "**SUPPORTED**",
                     "## Verdict history", "deterministic code"):
            self.assertIn(part, report.text)

    def test_auth_and_missing(self):
        self.assertEqual(self.client.get("/api/v1/runtime/assumptions").status_code, 401)
        self.assertEqual(self.client.get("/api/v1/runtime/assumptions/nope", headers=self.h).status_code, 404)

    def new_assumption(self, text="No expected high demand"):
        return self.client.post("/api/v1/runtime/assumptions", headers=self.h, json={
            "text": text, "source_title": "ADR-4", "service": "front-end",
            "environment": "prod"}).json()["id"]

    def test_invented_limit_cannot_reach_approval(self):
        for text in ("No expected high demand", "At most 50 requests per second", "5000 users per hour"):
            aid = self.new_assumption(text)
            draft = self.client.post(f"/api/v1/runtime/assumptions/{aid}/draft", headers=self.h).json()
            self.assertEqual(draft["status"], "NEEDS_INPUT")
            self.assertIsNone(draft["spec"])
            res = self.client.post(f"/api/v1/runtime/specs/{draft['id']}/approve", headers=self.h,
                                   json={"approved_by": "reviewer"})
            self.assertEqual(res.status_code, 422)

    def test_wrong_scope_and_instrumentation(self):
        from unittest.mock import patch

        url = f"/api/v1/runtime/assumptions/{self.new_assumption()}"
        self.assertEqual(self.client.get(url + "/measurements", headers=self.h).json()["items"][0]["scope"],
                         DRAFT["spec"]["scope"])
        for labels in ({"service": "orders", "env": "prod"}, {"service": "front-end"},
                       {"service": "front-end", "env": "staging"}, {}):
            body = dict(DRAFT["spec"], scope=labels, global_scope=not labels)
            res = self.client.post(url + "/specs", headers=self.h, json={"spec": body})
            self.assertEqual(res.status_code, 422)
        draft = self.client.post(url + "/specs", headers=self.h, json={"spec": DRAFT["spec"]}).json()
        with patch.object(Metrics, "series_exists", return_value=False):
            self.assertFalse(self.client.get(url + "/measurements", headers=self.h).json()["items"])
            res = self.client.post(f"/api/v1/runtime/specs/{draft['id']}/approve", headers=self.h,
                                   json={"approved_by": "reviewer"})
            self.assertEqual(res.status_code, 422)

    def test_version_isolation_and_source(self):
        url = f"/api/v1/runtime/assumptions/{self.new_assumption('Under 100 requests per second')}"
        draft = self.client.post(url + "/draft", headers=self.h).json()
        self.assertEqual(draft["spec"]["comparator"], "<")
        self.assertIn("Under 100 requests per second", draft["note"])
        for i in range(2):
            if i:
                draft = self.client.post(url + "/specs", headers=self.h, json={
                    "spec": dict(DRAFT["spec"], threshold=10), "note": "Capacity test"}).json()
            path = f"/api/v1/runtime/specs/{draft['id']}"
            res = self.client.post(path + "/approve", headers=self.h, json={"approved_by": "reviewer"})
            self.assertEqual(res.status_code, 200, res.text)
            self.assertIsNone(self.client.get(url, headers=self.h).json()["latest_verdict"])
            verdict = self.client.post(path + "/evaluate", headers=self.h).json()
            self.assertIsNone(verdict["previous_status"])
            self.assertEqual(verdict["status"], ("SUPPORTED", "CONTRADICTED")[i])
            self.assertFalse(verdict["changed"])
        self.assertEqual(len(self.client.get(url + "/verdicts", headers=self.h).json()["items"]), 2)
        self.assertIn("Capacity test", self.client.get(url + "/report", headers=self.h).text)

    def test_review_is_append_only_and_references_specific_measurement(self):
        url = f"/api/v1/runtime/assumptions/{self.new_assumption()}"
        draft = self.client.post(url + "/specs", headers=self.h, json={"spec": DRAFT["spec"]}).json()
        spec = f"/api/v1/runtime/specs/{draft['id']}"
        self.client.post(spec + "/approve", headers=self.h, json={"approved_by": "reviewer"})
        v = self.client.post(spec + "/evaluate", headers=self.h).json()
        path = f"/api/v1/runtime/verdicts/{v['id']}/reviews"
        data = {"outcome": "INVESTIGATE", "rationale": "Check the capacity model.", "reviewed_by": "Spoof"}
        self.assertEqual(self.client.post(path, json=data).status_code, 401)
        self.assertEqual(self.client.post(path, headers=self.h, json=dict(data, rationale=" ")).status_code, 422)
        for decision in ("INVESTIGATE", "RETAIN"):
            res = self.client.post(path, headers=self.h, json=dict(data, outcome=decision))
            self.assertEqual(res.status_code, 201, res.text)
        item = self.client.get(url, headers=self.h).json()
        self.assertEqual(len(item["reviews"]), 2)
        self.assertEqual(item["reviews"][0]["reviewed_by"], "API key")
        self.assertEqual(item["latest_verdict"]["id"], v["id"])
        self.assertIn("Check the capacity model", self.client.get(url + "/report", headers=self.h).text)


if __name__ == "__main__":
    unittest.main()
