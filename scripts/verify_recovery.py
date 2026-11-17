"""Real child-process crashes and PostgreSQL restore, synthetic engineering DBs only."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import psycopg
from alembic import command
from alembic.config import Config
from check_foundation import fingerprint
from dotenv import load_dotenv
from psycopg import sql
from sqlalchemy import MetaData, Table, create_engine, event, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from driftwatch.application.config import Settings
from driftwatch.application.database import upgrade_database
from driftwatch.application.demo import demo_input
from driftwatch.application.models import Base, DeliveryReceipt, utcnow
from driftwatch.application.operations import Operations
from driftwatch.application.storage import JobStore
from driftwatch.application.worker import run_once

ROOT = Path(__file__).resolve().parents[1]


def settings():
    return Settings(
        os.environ["DRIFTWATCH_RECOVERY_URL"],
        "engineering-only-" + "x" * 40,
        workspace_id=os.environ.get("DRIFTWATCH_RECOVERY_WORKSPACE", "restore"),
        lease_seconds=1,
    )


def child(mode):
    store = JobStore(settings())
    ops = Operations(store)
    try:
        if mode == "worker":
            run_once(store)
            return 0
        if mode == "scheduler":
            ops.tick()
            return 0
        if mode == "receipt":
            claim = ops.claim_event()
            assert claim is not None and ops.record_receipt(claim)
        else:
            claim = store.claim()
            assert claim is not None
            if mode == "precommit":
                event.listen(Session, "before_commit", lambda session: os._exit(23))
                store.finish(claim, result={"TEST SYNTHETIC": "must roll back"})
                raise AssertionError("Expected abrupt exit before commit")
            if mode == "postcommit":
                assert store.finish(claim, result={"TEST SYNTHETIC": "committed"})
        os._exit(23)  # Abrupt process death: no cleanup, lease release or graceful ack.
    finally:
        store.close()


def populated_upgrade(url):
    engine = create_engine(url)
    try:
        config = Config()
        config.set_main_option(
            "script_location", str(ROOT / "src/driftwatch/application/migrations")
        )
        with engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "0001_assessment_jobs")
        legacy = Table("assessment_jobs", MetaData(), autoload_with=engine)
        payload = demo_input()
        now = utcnow()
        job_id = str(uuid4())
        with engine.begin() as connection:
            connection.execute(
                legacy.insert().values(
                    id=job_id,
                    workspace_id="legacy-upgrade",
                    idempotency_key="TEST SYNTHETIC v1",
                    request_hash=payload.fingerprint(),
                    payload=payload.model_dump(mode="json"),
                    status="QUEUED",
                    attempts=0,
                    created_at=now,
                    updated_at=now,
                )
            )
        upgrade_database(url)
        upgrade_database(url)
        store = JobStore(
            Settings(url, "engineering-only-" + "x" * 40, workspace_id="legacy-upgrade")
        )
        try:
            assert store.get(job_id)["input"] == payload.model_dump(mode="json")
            assert store.attempts(job_id) == []  # Do not invent history for old rows.
            run_once(store)
            assert store.get(job_id)["result"]["aggregate_status"] == "SUPPORTED"
            assert len(store.attempts(job_id)) == 1
        finally:
            store.close()
    finally:
        engine.dispose()


def snapshot(store):
    with store.engine.connect() as connection:
        result = {
            table.name: sorted(
                [dict(row) for row in connection.execute(select(table)).mappings()],
                key=lambda row: json.dumps(row, default=str, sort_keys=True),
            )
            for table in Base.metadata.sorted_tables
        }
        result["revision"] = connection.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar_one()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--child", choices=["claim", "precommit", "postcommit", "receipt", "worker", "scheduler"]
    )
    args = parser.parse_args()
    if args.child:
        return child(args.child)
    os.chdir(ROOT)
    load_dotenv(ROOT / ".env")
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    destination = ROOT / "artifacts/phase-gates/P1b" / run_id
    destination.mkdir(parents=True)
    original = make_url(os.environ["DRIFTWATCH_DATABASE_URL"])
    if original.host not in {"127.0.0.1", "localhost"}:
        raise RuntimeError("Recovery drill only accepts this local Compose database")
    suffix = uuid4().hex[:12]
    source_name, restored_name = "dw_recovery_" + suffix, "dw_restore_" + suffix
    connection_args = dict(
        host=original.host, port=original.port, user=original.username, password=original.password
    )
    with psycopg.connect(**connection_args, dbname="postgres", autocommit=True) as connection:
        # Both names are newly generated; CREATE fails rather than reusing any database.
        for name in (source_name, restored_name):
            connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    source_url = original.set(database=source_name).render_as_string(hide_password=False)
    restored_url = original.set(database=restored_name).render_as_string(hide_password=False)
    report = {
        "kind": "SYNTHETIC_ENGINEERING_RECOVERY",
        "source_manifest": fingerprint(),
        "source_database": source_name,
        "restored_database": restored_name,
        "checks": [],
        "started_at": datetime.now(UTC).isoformat(),
    }
    stores = []

    def check(name):
        report["checks"].append(name)

    def make_store(workspace):
        store = JobStore(
            Settings(
                source_url, "engineering-only-" + "x" * 40, workspace_id=workspace, lease_seconds=1
            )
        )
        stores.append(store)
        return store

    def spawn(workspace, mode):
        env = {
            **os.environ,
            "DRIFTWATCH_RECOVERY_URL": source_url,
            "DRIFTWATCH_RECOVERY_WORKSPACE": workspace,
        }
        return subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "--child", mode],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    def expect_exit(process, code):
        output, error = process.communicate(timeout=30)
        if process.returncode != code:
            # Never propagate an exception containing a database URL or credential.
            raise RuntimeError("Recovery child failed; exit=" + str(process.returncode))

    try:
        populated_upgrade(source_url)
        check("populated PostgreSQL v1-to-v2 upgrade; repeated migration preserves input/history")
        populated_upgrade("sqlite:///" + (destination / "migration.db").as_posix())
        check("populated SQLite v1-to-v2 upgrade")
        for mode in ("claim", "precommit", "postcommit"):
            workspace = "crash-" + mode
            store = make_store(workspace)
            job_id = store.enqueue(demo_input(), "TEST SYNTHETIC " + mode)[0]["id"]
            expect_exit(spawn(workspace, mode), 23)
            job = store.get(job_id)
            if mode == "postcommit":
                assert job["status"] == "SUCCEEDED" and len(Operations(store).events()) == 1
                assert not run_once(store)
            else:
                assert job["status"] == "RUNNING" and job["result"] is None
                assert Operations(store).events() == []
                time.sleep(1.2)
                assert run_once(store)
                assert store.get(job_id)["status"] == "SUCCEEDED"
                assert store.get(job_id)["attempts"] == 2
                assert len(Operations(store).events()) == 1
            check(
                "abrupt child exit at " + mode + "; fenced recovery and one logical terminal event"
            )
        store = make_store("receipt-crash")
        store.enqueue(demo_input(), "TEST SYNTHETIC receipt")
        run_once(store)
        expect_exit(spawn("receipt-crash", "receipt"), 23)
        time.sleep(1.2)
        from driftwatch.application.dispatcher import dispatch_once

        dispatch_once(store)
        with Session(store.engine) as session:
            receipts = session.scalars(
                select(DeliveryReceipt).where(DeliveryReceipt.workspace_id == "receipt-crash")
            ).all()
            assert len(receipts) == 1
        assert Operations(store).events()[0]["status"] == "DELIVERED"
        check(
            "abrupt exit after local receipt before ack; duplicate delivery has one durable effect"
        )
        store = make_store("multiple-processes")
        ops = Operations(store)
        schedule = ops.create_schedule(
            "TEST SYNTHETIC multiprocess", demo_input(), utcnow() - timedelta(seconds=10), 10, 60
        )
        processes = [spawn("multiple-processes", "scheduler") for _ in range(3)]
        for process in processes:
            expect_exit(process, 0)
        windows = ops.windows(schedule["id"])
        assert len(windows) == 2 and len({w["job_id"] for w in windows}) == 2
        processes = [spawn("multiple-processes", "worker") for _ in range(3)]
        for process in processes:
            expect_exit(process, 0)
        assert len(store.recent()) == 2
        assert all(j["status"] == "SUCCEEDED" and j["attempts"] == 1 for j in store.recent())
        ops.set_enabled(schedule["id"], False)
        check("three independent schedulers/workers; unique windows, cursor and attempts")
        backup_store = make_store("restore")
        pending = backup_store.enqueue(demo_input(), "TEST SYNTHETIC in snapshot")[0]["id"]
        expected = snapshot(backup_store)
        archive = destination / "engineering.dump"
        began = time.monotonic()
        with archive.open("wb") as output:
            subprocess.run(
                [
                    "docker",
                    "compose",
                    "exec",
                    "-T",
                    "db",
                    "pg_dump",
                    "-U",
                    "driftwatch",
                    "-d",
                    source_name,
                    "-Fc",
                ],
                stdout=output,
                stderr=subprocess.PIPE,
                check=True,
                timeout=60,
            )
        report["backup_seconds"] = time.monotonic() - began
        report["archive_sha256"] = hashlib.sha256(archive.read_bytes()).hexdigest()
        excluded = backup_store.enqueue(demo_input(), "TEST SYNTHETIC after snapshot")[0]["id"]
        with psycopg.connect(**connection_args, dbname=restored_name) as connection:
            assert (
                connection.execute(
                    "SELECT count(*) FROM information_schema.tables WHERE table_schema='public'"
                ).fetchone()[0]
                == 0
            )
        began = time.monotonic()
        with archive.open("rb") as source:
            subprocess.run(
                [
                    "docker",
                    "compose",
                    "exec",
                    "-T",
                    "db",
                    "pg_restore",
                    "-U",
                    "driftwatch",
                    "-d",
                    restored_name,
                    "--no-owner",
                    "--no-privileges",
                    "--exit-on-error",
                ],
                stdin=source,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True,
                timeout=60,
            )
        restored = JobStore(
            Settings(restored_url, "engineering-only-" + "x" * 40, workspace_id="restore")
        )
        stores.append(restored)
        assert snapshot(restored) == expected
        assert restored.ready() and restored.get(excluded) is None
        assert restored.get(pending)["status"] == "QUEUED"
        run_once(restored)
        assert restored.get(pending)["status"] == "SUCCEEDED"
        report["restore_and_resume_seconds"] = time.monotonic() - began
        report["expected_post_snapshot_jobs_absent"] = 1
        report["unexpected_snapshot_rows_lost"] = 0
        check(
            "real pg_dump/pg_restore into newly created empty DB; all rows/revision match, queued job resumes"
        )
        assert fingerprint() == report["source_manifest"]
        report["outcome"] = "CHECKS_PASSED_PENDING_REVIEW"
    except Exception as exc:
        report["outcome"] = "FAILED"
        report["failure_type"] = type(exc).__name__
        raise RuntimeError("Recovery drill failed; see report without credentials") from None
    finally:
        for store in stores:
            store.close()
        report["completed_at"] = datetime.now(UTC).isoformat()
        (destination / "recovery.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("Recovery evidence: " + str(destination.relative_to(ROOT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
