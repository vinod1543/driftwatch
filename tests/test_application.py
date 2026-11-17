"""Application acceptance checks; never research observations or labels."""

from __future__ import annotations

import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

try:
    from fastapi.testclient import TestClient
    from sqlalchemy import update
    from sqlalchemy.orm import Session

    from driftwatch.application.api import create_app
    from driftwatch.application.config import Settings
    from driftwatch.application.database import upgrade_database
    from driftwatch.application.demo import demo_input
    from driftwatch.application.storage import Job, JobStore
    from driftwatch.application.worker import run_once

    APP_AVAILABLE = True
except ModuleNotFoundError:
    APP_AVAILABLE = False


@unittest.skipUnless(APP_AVAILABLE, "Install the app and dev extras to test the application")
class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        url = os.environ.get(
            "DRIFTWATCH_TEST_DATABASE_URL",
            "sqlite:///" + (Path(self.temp.name) / "jobs.db").as_posix(),
        )
        self.settings = Settings(url, "test-key-" + "a" * 40, workspace_id="test-" + str(uuid4()))
        upgrade_database(url)
        self.app = create_app(self.settings)
        self.client = TestClient(self.app)
        self.client.__enter__()
        self.store = self.app.state.store
        self.headers = {"Authorization": "Bearer " + self.settings.api_key}

    def tearDown(self):
        if self.settings.database_url.startswith(
            "postgresql:"
        ) or self.settings.database_url.startswith("postgresql+"):
            with self.store.engine.begin() as connection:
                connection.execute(
                    Job.__table__.delete().where(Job.workspace_id == self.settings.workspace_id)
                )
        self.client.__exit__(None, None, None)
        self.temp.cleanup()

    def submit(self, payload=None, key=None):
        return self.client.post(
            "/api/v1/assessment-jobs",
            json=payload or demo_input().model_dump(mode="json"),
            headers={**self.headers, "Idempotency-Key": key or str(uuid4())},
        )

    def test_health_and_access_boundaries(self):
        schema = self.client.get("/openapi.json")
        self.assertEqual(schema.status_code, 200)
        self.assertNotIn(self.settings.api_key, schema.text)
        self.assertEqual(self.client.get("/health/live").status_code, 200)
        self.assertEqual(self.client.get("/health/ready").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/jobs").status_code, 401)
        self.assertEqual(
            self.client.get("/api/v1/jobs", headers={"Authorization": "Bearer wrong"}).status_code,
            401,
        )
        self.assertEqual(
            self.client.get("/api/v1/demo-case", headers=self.headers).json()["input_kind"],
            "SYNTHETIC_ENGINEERING_FIXTURE",
        )
        self.assertEqual(
            self.client.get("/api/v1/jobs", headers=self.headers).headers["cache-control"],
            "no-store",
        )

    def test_durable_submission_execution_and_reload(self):
        response = self.submit()
        self.assertEqual(response.status_code, 202)
        job_id = response.json()["id"]
        self.assertEqual(response.json()["status"], "QUEUED")
        # A new store represents a restarted independent worker process.
        worker_store = JobStore(self.settings)
        try:
            self.assertTrue(run_once(worker_store))
            self.assertFalse(run_once(worker_store))
        finally:
            worker_store.close()
        result = self.client.get(f"/api/v1/jobs/{job_id}", headers=self.headers).json()
        self.assertEqual(result["status"], "SUCCEEDED")
        self.assertEqual(result["result"]["aggregate_status"], "SUPPORTED")
        self.assertEqual(result["result"]["evidence_ids"], ["TEST SYNTHETIC EVIDENCE"])
        self.assertEqual(result["input"]["evidence"][0]["event_time"], "2026-01-01T06:00:00Z")
        self.assertEqual(result["result"]["cutoff_semantics"], "lower_decision_boundary")
        restarted = JobStore(self.settings)
        try:
            self.assertEqual(restarted.get(job_id)["result"], result["result"])
        finally:
            restarted.close()

    def test_idempotent_request_and_conflicting_reuse(self):
        key = str(uuid4())
        first = self.submit(key=key)
        repeated = self.submit(key=key)
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(first.json()["id"], repeated.json()["id"])
        payload = demo_input().model_dump(mode="json")
        payload["rationale"] = "TEST SYNTHETIC changed request"
        self.assertEqual(self.submit(payload, key).status_code, 409)
        self.assertEqual(len(self.store.recent()), 1)

    def test_invalid_records_publish_failure_not_a_conclusion(self):
        payload = demo_input().model_dump(mode="json")
        payload["annotations"][0]["evidence_id"] = "TEST SYNTHETIC unknown evidence"
        job_id = self.submit(payload).json()["id"]
        run_once(self.store)
        job = self.store.get(job_id)
        self.assertEqual(job["status"], "FAILED")
        self.assertIsNone(job["result"])
        self.assertEqual(job["error"]["code"], "INVALID_ASSESSMENT_INPUT")

    def test_three_statuses_are_computed_by_existing_policy(self):
        for relation, expected in [
            ("CONTRADICTS", "CONTRADICTED"),
            ("INSUFFICIENT", "UNCERTAIN"),
        ]:
            payload = demo_input().model_dump(mode="json")
            payload["annotations"][0]["relation_label"] = relation
            job_id = self.submit(payload).json()["id"]
            run_once(self.store)
            self.assertEqual(self.store.get(job_id)["result"]["aggregate_status"], expected)

    def test_future_or_unavailable_evidence_cannot_succeed(self):
        for mode in ["availability", "event", "retrieval", "search", "missing"]:
            payload = demo_input().model_dump(mode="json")
            if mode == "availability":
                payload["evidence_available_at"]["TEST SYNTHETIC EVIDENCE"] = "2026-01-02T00:00:00Z"
            elif mode == "event":
                payload["evidence"][0]["event_time"] = "2026-01-02T00:00:00Z"
            elif mode == "retrieval":
                payload["evidence"][0]["retrieved_time"] = "2026-01-02T00:00:00Z"
            elif mode == "search":
                payload["searches"][0]["search_completed_utc"] = "2026-01-02T00:00:00Z"
            else:
                payload["evidence_available_at"] = {}
            job_id = self.submit(payload).json()["id"]
            run_once(self.store)
            self.assertEqual(self.store.get(job_id)["status"], "FAILED", mode)
            self.assertIsNone(self.store.get(job_id)["result"], mode)

    def test_request_shape_and_timezone_validation(self):
        payload = demo_input().model_dump(mode="json")
        payload["knowledge_as_of"] = "2026-01-01T07:00:00"
        self.assertEqual(self.submit(payload).status_code, 422)
        payload = demo_input().model_dump(mode="json")
        payload["unexpected"] = "not allowed"
        self.assertEqual(self.submit(payload).status_code, 422)
        self.assertEqual(self.submit(key="bad key").status_code, 422)

    def test_large_chunked_body_and_foreign_origin_are_rejected(self):
        response = self.client.post(
            "/api/v1/assessment-jobs",
            content=iter([b"x" * 600000, b"y" * 600000]),
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 413)
        response = self.client.post(
            "/api/v1/assessment-jobs",
            json={},
            headers={**self.headers, "Origin": "https://untrusted.example"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(len(self.store.recent()), 0)

    def test_workspace_scope_applies_to_reads_claims_and_completion(self):
        job_id = self.submit().json()["id"]
        other = JobStore(
            Settings(
                self.settings.database_url,
                self.settings.api_key,
                workspace_id="other-" + str(uuid4()),
            )
        )
        try:
            self.assertIsNone(other.get(job_id))
            self.assertEqual(other.recent(), [])
            self.assertIsNone(other.claim())
            claim = self.store.claim()
            self.assertFalse(other.finish(claim, result={"should": "not persist"}))
        finally:
            other.close()

    def test_expired_lease_is_recovered_and_old_worker_is_fenced(self):
        job_id = self.submit().json()["id"]
        old = self.store.claim()
        with Session(self.store.engine) as session, session.begin():
            session.execute(
                update(Job)
                .where(Job.id == job_id)
                .values(lease_until=datetime.now(UTC) - timedelta(seconds=1))
            )
        replacement = self.store.claim()
        self.assertNotEqual(old.token, replacement.token)
        self.assertFalse(self.store.finish(old, result={"obsolete": True}))
        self.assertTrue(self.store.finish(replacement, result={"current": True}))
        self.assertEqual(self.store.get(job_id)["attempts"], 2)
        self.assertEqual(self.store.get(job_id)["result"], {"current": True})

    def test_repeated_worker_crashes_exhaust_attempts(self):
        job_id = self.submit().json()["id"]
        for _ in range(self.settings.max_attempts):
            claim = self.store.claim()
            self.assertIsNotNone(claim)
            with Session(self.store.engine) as session, session.begin():
                session.execute(
                    update(Job)
                    .where(Job.id == job_id)
                    .values(lease_until=datetime.now(UTC) - timedelta(seconds=1))
                )
        self.assertIsNone(self.store.claim())
        job = self.store.get(job_id)
        self.assertEqual(job["status"], "FAILED")
        self.assertEqual(job["error"]["code"], "ATTEMPTS_EXHAUSTED")
        self.assertIsNone(job["result"])

    def test_jobs_are_not_claimed_twice(self):
        for _ in range(6):
            self.submit()

        def claim_one(_):
            store = JobStore(self.settings)
            try:
                result = store.claim()
                return None if result is None else result.id
            finally:
                store.close()

        with ThreadPoolExecutor(max_workers=3) as pool:
            ids = [value for value in pool.map(claim_one, range(6)) if value]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 6)

    def test_readiness_requires_migrations_and_unknown_job_is_not_found(self):
        other = create_app(
            Settings(
                "sqlite:///" + (Path(self.temp.name) / "unmigrated.db").as_posix(),
                self.settings.api_key,
            )
        )
        with TestClient(other) as client:
            self.assertEqual(client.get("/health/ready").status_code, 503)
        self.assertEqual(
            self.client.get("/api/v1/jobs/" + str(uuid4()), headers=self.headers).status_code,
            404,
        )
        # Running migrations twice is a non-destructive no-op.
        upgrade_database(self.settings.database_url)
        self.assertTrue(self.store.ready())


if __name__ == "__main__":
    unittest.main()
