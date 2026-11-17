"""Failure-oriented engineering checks, never research labels or measurements."""

import os
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from driftwatch.application.api import create_app
from driftwatch.application.config import Settings
from driftwatch.application.database import upgrade_database
from driftwatch.application.demo import demo_input
from driftwatch.application.dispatcher import dispatch_once
from driftwatch.application.execution import ProcessPulse, retry_delay
from driftwatch.application.models import (
    DeliveryReceipt,
    Job,
    OutboxEvent,
    ProcessHeartbeat,
    Schedule,
    utcnow,
)
from driftwatch.application.operations import Operations
from driftwatch.application.storage import CapacityExceeded, JobStateConflict, JobStore
from driftwatch.application.worker import run_once


class OperationsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        url = os.environ.get(
            "DRIFTWATCH_TEST_DATABASE_URL",
            "sqlite:///" + (Path(self.temp.name) / "ops.db").as_posix(),
        )
        self.settings = Settings(
            url, "test-key-" + "b" * 40, workspace_id="ops-" + str(uuid4()), lease_seconds=1
        )
        upgrade_database(url)
        self.store = JobStore(self.settings)
        self.ops = Operations(self.store)

    def tearDown(self):
        with self.store.engine.begin() as connection:
            for model in (Schedule, Job, ProcessHeartbeat):
                connection.execute(
                    delete(model).where(model.workspace_id == self.settings.workspace_id)
                )
        self.store.close()
        self.temp.cleanup()

    def enqueue(self):
        return self.store.enqueue(demo_input(), str(uuid4()))[0]["id"]

    def due(self, model):
        with Session(self.store.engine) as session, session.begin():
            session.execute(
                update(model)
                .where(model.workspace_id == self.settings.workspace_id)
                .values(run_after=utcnow() - timedelta(seconds=1))
            )

    def expire(self, model):
        with Session(self.store.engine) as session, session.begin():
            session.execute(
                update(model)
                .where(model.workspace_id == self.settings.workspace_id)
                .values(lease_until=utcnow() - timedelta(seconds=1))
            )

    def test_retry_is_delayed_bounded_exhausted_and_replay_is_idempotent(self):
        job_id = self.enqueue()
        for n in range(1, 4):
            claim = self.store.claim()
            self.assertEqual(claim.number, n)
            self.assertTrue(self.store.retry(claim, delay_seconds=600))
            self.assertIsNone(self.store.claim())
            if n < 3:
                self.assertEqual(self.store.get(job_id)["status"], "RETRY_WAIT")
                self.due(Job)
        self.assertEqual(self.store.get(job_id)["status"], "FAILED")
        self.assertEqual(len(self.ops.events()), 1)
        with self.assertRaises(JobStateConflict):
            self.store.replay(job_id, 2)
        replayed = self.store.replay(job_id, 3)
        self.assertEqual(replayed["attempt_limit"], 6)
        self.assertEqual(self.store.replay(job_id, 3)["attempt_limit"], 6)
        run_once(self.store)
        self.assertEqual(self.store.get(job_id)["status"], "SUCCEEDED")
        self.assertEqual(len(self.store.attempts(job_id)), 4)
        self.assertEqual(len(self.ops.events()), 2)
        for attempt in (1, 2, 30):
            delay = retry_delay(self.settings, attempt)
            self.assertGreater(delay, 0)
            self.assertLessEqual(delay, 60)

    def test_long_handler_renews_and_expired_worker_cannot_finish_or_renew(self):
        job_id = self.enqueue()

        def slow(payload):
            time.sleep(1.5)
            self.assertIsNone(self.store.claim())
            return {"engineering": "long handler"}

        run_once(self.store, {"offline_assessment": slow})
        self.assertEqual(self.store.get(job_id)["status"], "SUCCEEDED")
        self.enqueue()
        old = self.store.claim()
        self.expire(Job)
        self.assertFalse(self.store.renew(old))
        self.assertFalse(self.store.finish(old, result={"obsolete": True}))
        new = self.store.claim()
        self.assertTrue(self.store.finish(new, result={"current": True}))
        self.assertEqual(self.store.attempts(old.id)[0]["state"], "LEASE_EXPIRED")

    def test_workspace_capacity_and_running_limits(self):
        bounded = JobStore(replace(self.settings, max_queued_jobs=2, max_running_jobs=1))
        try:
            first = bounded.enqueue(demo_input(), "one")[0]
            bounded.enqueue(demo_input(), "two")
            self.assertFalse(bounded.enqueue(demo_input(), "one")[1])
            with self.assertRaises(CapacityExceeded):
                bounded.enqueue(demo_input(), "three")
            claim = bounded.claim()
            self.assertEqual(claim.id, first["id"])
            self.assertIsNone(bounded.claim())
            bounded.finish(claim, result={"test": True})
            self.assertIsNotNone(bounded.claim())
        finally:
            bounded.close()

    def test_concurrent_scheduler_catchup_gap_and_disable(self):
        now = utcnow()
        schedule = self.ops.create_schedule(
            "TEST SYNTHETIC", demo_input(), now - timedelta(seconds=100), 10, 20
        )

        def tick(_):
            store = JobStore(self.settings)
            try:
                return Operations(store).tick(now=now)
            finally:
                store.close()

        with ThreadPoolExecutor(max_workers=3) as pool:
            self.assertEqual(sum(pool.map(tick, range(6))), 3)
        windows = self.ops.windows(schedule["id"])
        self.assertEqual(len(windows), 4)
        gap = next(w for w in windows if w["disposition"] == "GAP")
        self.assertEqual(gap["slot_count"], 8)
        ids = [w["job_id"] for w in windows if w["job_id"]]
        self.assertEqual(len(set(ids)), 3)
        self.ops.set_enabled(schedule["id"], False)
        self.assertEqual(self.ops.tick(now=now + timedelta(seconds=10)), 0)
        self.ops.set_enabled(schedule["id"], True)
        self.assertEqual(self.ops.tick(now=now + timedelta(seconds=10)), 1)

    def test_scheduler_capacity_does_not_skip_unmaterialized_cursor(self):
        bounded = JobStore(replace(self.settings, max_queued_jobs=1))
        try:
            ops = Operations(bounded)
            now = utcnow()
            schedule = ops.create_schedule(
                "TEST SYNTHETIC", demo_input(), now - timedelta(seconds=20), 10, 100
            )
            self.assertEqual(ops.tick(now=now), 1)
            self.assertEqual(ops.tick(now=now), 0)
            run_once(bounded)
            self.assertEqual(ops.tick(now=now), 1)
            self.assertEqual(len(ops.windows(schedule["id"])), 2)
        finally:
            bounded.close()

    def test_transaction_failure_rolls_back_result_attempt_and_outbox(self):
        job_id = self.enqueue()
        claim = self.store.claim()
        with patch.object(
            self.store, "_append_terminal_event", side_effect=RuntimeError("injected rollback")
        ):
            with self.assertRaises(RuntimeError):
                self.store.finish(claim, result={"test": True})
        self.assertEqual(self.store.get(job_id)["status"], "RUNNING")
        self.assertIsNone(self.store.get(job_id)["result"])
        self.assertEqual(self.store.attempts(job_id)[0]["state"], "RUNNING")
        self.assertEqual(self.ops.events(), [])
        self.assertTrue(self.store.finish(claim, result={"test": True}))
        self.assertEqual(len(self.ops.events()), 1)

    def test_receipt_before_ack_crash_is_deduplicated_and_old_ack_fenced(self):
        self.enqueue()
        run_once(self.store)
        claim = self.ops.claim_event()
        self.assertTrue(self.ops.record_receipt(claim))
        self.expire(OutboxEvent)
        self.assertFalse(self.ops.record_receipt(claim))
        self.assertFalse(self.ops.acknowledge(claim))
        self.assertTrue(dispatch_once(self.store))
        self.assertEqual(self.ops.events()[0]["status"], "DELIVERED")
        with Session(self.store.engine) as session:
            self.assertEqual(
                session.scalar(
                    select(func.count())
                    .select_from(DeliveryReceipt)
                    .where(DeliveryReceipt.workspace_id == self.settings.workspace_id)
                ),
                1,
            )

    def test_dispatch_failure_deadletter_and_replay(self):
        self.enqueue()
        run_once(self.store)

        def fail(claim):
            raise ConnectionError("TEST SYNTHETIC secret must not be exported")

        for _ in range(3):
            dispatch_once(self.store, fail)
            self.due(OutboxEvent)
        item = self.ops.events()[0]
        self.assertEqual(item["status"], "DEAD_LETTER")
        self.assertNotIn("secret", str(item))
        with Session(self.store.engine) as session:
            self.assertEqual(
                session.scalar(
                    select(func.count())
                    .select_from(DeliveryReceipt)
                    .where(DeliveryReceipt.workspace_id == self.settings.workspace_id)
                ),
                0,
            )
        self.ops.replay_event(item["id"], 3)
        self.ops.replay_event(item["id"], 3)
        dispatch_once(self.store)
        self.assertEqual(self.ops.events()[0]["attempts"], 4)
        self.assertEqual(self.ops.events()[0]["status"], "DELIVERED")

    def test_unknown_kind_permanent_and_transient_handler_retries(self):
        job_id = self.enqueue()
        run_once(self.store, {})
        self.assertEqual(self.store.get(job_id)["error"]["code"], "UNKNOWN_JOB_KIND")
        other = self.enqueue()

        def fail(payload):
            raise ConnectionError("TEST SYNTHETIC transient")

        run_once(self.store, {"offline_assessment": fail})
        self.assertEqual(self.store.get(other)["status"], "RETRY_WAIT")
        self.assertIsNone(self.store.get(other)["result"])

    def test_process_health_is_not_assumption_status(self):
        self.assertFalse(self.ops.health()["roles"]["worker"])
        with ProcessPulse(self.store, "worker"):
            self.assertTrue(self.ops.health()["roles"]["worker"])
        self.assertFalse(self.ops.health()["roles"]["worker"])
        process_id = str(uuid4())
        self.ops.pulse(process_id, "scheduler")
        with Session(self.store.engine) as session, session.begin():
            session.execute(
                update(ProcessHeartbeat)
                .where(ProcessHeartbeat.id == process_id)
                .values(last_seen_at=utcnow() - timedelta(seconds=16))
            )
        self.assertEqual(self.ops.health()["processes"][-1]["state"], "STALE")

    def test_api_auth_validation_and_cross_workspace_operations(self):
        app = create_app(self.settings)
        headers = {"Authorization": "Bearer " + self.settings.api_key}
        with TestClient(app) as client:
            for path in ("schedules", "outbox", "operations/health"):
                self.assertEqual(client.get("/api/v1/" + path).status_code, 401)
            spec = {
                "name": "TEST SYNTHETIC",
                "payload": demo_input().model_dump(mode="json"),
                "start_at": utcnow().isoformat(),
                "interval_seconds": 10,
            }
            response = client.post("/api/v1/schedules", json=spec, headers=headers)
            self.assertEqual(response.status_code, 201)
            schedule_id = response.json()["id"]
            spec["start_at"] = "2026-01-01T00:00:00"
            self.assertEqual(
                client.post("/api/v1/schedules", json=spec, headers=headers).status_code, 422
            )
            job_id = self.enqueue()
            self.assertEqual(
                client.post(
                    f"/api/v1/jobs/{job_id}/replay", json={"expected_attempt": 1}, headers=headers
                ).status_code,
                409,
            )
            other = JobStore(replace(self.settings, workspace_id="foreign-" + str(uuid4())))
            try:
                ops = Operations(other)
                self.assertIsNone(ops.windows(schedule_id))
                self.assertIsNone(ops.set_enabled(schedule_id, False))
                self.assertEqual(ops.events(), [])
                self.assertIsNone(other.replay(job_id, 1))
                self.assertIsNone(other.attempts(job_id))
                self.assertFalse(ops.health()["roles"]["worker"])
            finally:
                other.close()


if __name__ == "__main__":
    unittest.main()
