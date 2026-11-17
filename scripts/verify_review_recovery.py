"""Restore actual owned Git data and a genuinely confirmed source interpretation."""

import hashlib
import json
import os
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import httpx
import psycopg
from check_foundation import fingerprint
from dotenv import load_dotenv
from psycopg import sql
from sqlalchemy.engine import make_url
from verify_recovery import snapshot

from driftwatch.application.config import Settings
from driftwatch.application.database import upgrade_database
from driftwatch.application.local_git import RepositoryImport
from driftwatch.application.reviews import ClaimInput, Reviews
from driftwatch.application.storage import JobStore
from driftwatch.application.worker import run_once

ROOT = Path(__file__).resolve().parents[1]


def main():
    os.chdir(ROOT)
    load_dotenv(ROOT / ".env")
    manifest = fingerprint()
    original = make_url(os.environ["DRIFTWATCH_DATABASE_URL"])
    if original.host not in {"127.0.0.1", "localhost"}:
        raise RuntimeError("This drill only supports the owned loopback PostgreSQL server")
    with httpx.Client(
        base_url="http://127.0.0.1:8010",
        headers={"Authorization": "Bearer " + os.environ["DRIFTWATCH_API_KEY"]},
        timeout=10,
    ) as client:
        response = client.get("/api/v1/jobs?limit=100")
        response.raise_for_status()
        approved, source = None, None
        for job in response.json()["items"]:
            if job["kind"] != "local_repository_import" or job["status"] != "SUCCEEDED":
                continue
            response = client.get(f"/api/v1/repository-imports/{job['id']}/reviews")
            response.raise_for_status()
            approved = next(
                (
                    r
                    for r in response.json()["records"]
                    if r["kind"] == "CLAIM"
                    and r["payload"]["origin"] == "HUMAN_DECLARED"
                    and not r["payload"].get("supersedes_claim_id")
                ),
                None,
            )
            if approved:
                response = client.get(f"/api/v1/jobs/{job['id']}")
                response.raise_for_status()
                source = response.json()["result"]
                break
        if approved is None:
            raise RuntimeError(
                "A genuine user-confirmed owned-source interpretation is required; no review will be invented"
            )
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    destination = ROOT / "artifacts/phase-gates/P2a" / (run_id + "-review-restore")
    destination.mkdir(parents=True)
    suffix = uuid4().hex[:12]
    source_name, restored_name = "dw_review_src_" + suffix, "dw_review_restore_" + suffix
    connection_args = dict(
        host=original.host, port=original.port, user=original.username, password=original.password
    )
    with psycopg.connect(**connection_args, dbname="postgres", autocommit=True) as connection:
        for name in (source_name, restored_name):
            connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    stores = []
    report = {
        "kind": "REAL_OWNED_SOURCE_REVIEW_RECOVERY",
        "source_manifest": manifest,
        "source_database": source_name,
        "restored_database": restored_name,
        "original_confirmation_record_id": approved["id"],
        "source_snapshot": source["snapshot_sha"],
        "independent_annotation_claimed": False,
    }

    def create_store(database):
        url = original.set(database=database).render_as_string(hide_password=False)
        store = JobStore(
            Settings(
                url,
                os.environ["DRIFTWATCH_API_KEY"],
                workspace_id="real-review-recovery",
                local_repositories=json.dumps({"driftwatch": str(ROOT)}),
            )
        )
        stores.append(store)
        return store

    try:
        store = create_store(source_name)
        upgrade_database(store.settings.database_url)
        imported = store.enqueue_repository(
            RepositoryImport(repository_id="driftwatch", snapshot_sha=source["snapshot_sha"])
        )[0]
        assert run_once(store) and store.get(imported["id"])["status"] == "SUCCEEDED"
        body = ClaimInput.model_validate(
            {k: v for k, v in approved["payload"].items() if k in ClaimInput.model_fields}
        )
        actual = Reviews(store).create_claim(imported["id"], body, "preserve-genuine-confirmation")
        original_record = Reviews(store).export(imported["id"])["records"][0]
        assert actual["payload"]["source_quote"] == approved["payload"]["source_quote"]
        other_sha = next(c["sha"] for c in source["commits"] if c["sha"] != source["snapshot_sha"])
        pending = store.enqueue_repository(
            RepositoryImport(repository_id="driftwatch", snapshot_sha=other_sha)
        )[0]
        expected = snapshot(store)
        archive = destination / "real-review.dump"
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
        with psycopg.connect(**connection_args, dbname=restored_name) as connection:
            assert (
                connection.execute(
                    "SELECT count(*) FROM information_schema.tables WHERE table_schema='public'"
                ).fetchone()[0]
                == 0
            )
        began = time.monotonic()
        with archive.open("rb") as backup:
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
                stdin=backup,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True,
                timeout=60,
            )
        restored = create_store(restored_name)
        assert snapshot(restored) == expected
        assert Reviews(restored).export(imported["id"])["records"][0] == original_record
        assert restored.ready() and restored.get(pending["id"])["status"] == "QUEUED"
        assert run_once(restored) and restored.get(pending["id"])["status"] == "SUCCEEDED"
        report["restore_verify_resume_seconds"] = time.monotonic() - began
        report["exact_review_and_all_snapshot_rows_preserved"] = True
        report["queued_real_import_resumed"] = True
        assert fingerprint() == manifest
        report["state"] = "CHECKS_PASSED_PENDING_REVIEW"
    except Exception as exc:
        report["state"], report["failure_type"] = "FAILED", type(exc).__name__
        raise RuntimeError(
            "Real-source review restore failed; see credential-free report"
        ) from None
    finally:
        for store in stores:
            store.close()
        report["completed_at"] = datetime.now(UTC).isoformat()
        (destination / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("Real review restore evidence:", destination.relative_to(ROOT))


if __name__ == "__main__":
    main()
