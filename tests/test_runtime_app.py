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


if __name__ == "__main__":
    unittest.main()
