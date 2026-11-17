"""Verify real repository persistence and safe rejection using the local Compose stack."""

import json
import os
import subprocess
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv


def compose(*args: str) -> None:
    subprocess.run(
        ["docker", "compose", *args],
        cwd=Path(__file__).resolve().parents[1],
        check=True,
        capture_output=True,
    )


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    load_dotenv(root / ".env")
    with httpx.Client(
        base_url="http://127.0.0.1:8010",
        headers={"Authorization": "Bearer " + os.environ["DRIFTWATCH_API_KEY"]},
        timeout=5,
    ) as client:
        client.get("/health/ready").raise_for_status()
        sources = client.get("/api/v1/repositories")
        sources.raise_for_status()
        source = next(s for s in sources.json()["items"] if s["state"] == "AVAILABLE")
        payload = {"repository_id": source["id"], "snapshot_sha": source["head_sha"]}
        compose("stop", "worker")
        try:
            submitted = client.post("/api/v1/repository-imports", json=payload)
            submitted.raise_for_status()
            before = submitted.json()
            job_id = before["id"]
            assert before["status"] in {"QUEUED", "SUCCEEDED"}
            review_response = client.get(f"/api/v1/repository-imports/{job_id}/reviews")
            review_response.raise_for_status()
            original_reviews = review_response.json()["records"]
            compose("restart", "api")
            deadline = time.monotonic() + 30
            while True:
                try:
                    ready = client.get("/health/ready").status_code == 200
                except httpx.TransportError:
                    ready = False
                if ready:
                    break
                if time.monotonic() > deadline:
                    raise AssertionError("API did not recover")
                time.sleep(0.2)
            persisted = client.get(f"/api/v1/jobs/{job_id}")
            persisted.raise_for_status()
            after = persisted.json()
            assert after["status"] == before["status"]
            assert after["request_hash"] == before["request_hash"]
            assert after["input"]["snapshot_sha"] == source["head_sha"]
            review_response = client.get(f"/api/v1/repository-imports/{job_id}/reviews")
            review_response.raise_for_status()
            persisted_reviews = {r["id"]: r for r in review_response.json()["records"]}
            assert all(persisted_reviews.get(r["id"]) == r for r in original_reviews)

        finally:
            compose("start", "worker")

        def wait(job_id):
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                response = client.get(f"/api/v1/jobs/{job_id}")
                response.raise_for_status()
                job = response.json()
                if job["status"] in {"SUCCEEDED", "FAILED"}:
                    return job
                time.sleep(0.2)
            raise AssertionError("Worker did not finish")

        success = wait(job_id)
        assert success["status"] == "SUCCEEDED"
        result = success["result"]
        assert result["input_kind"] == "REAL_LOCAL_GIT"
        assert result["aggregate_status"] is None and result["review_state"] == "NOT_REVIEWED"
        repeated = client.post("/api/v1/repository-imports", json=payload)
        repeated.raise_for_status()
        assert repeated.status_code == 200 and repeated.json()["id"] == job_id
        # A real blob ID is valid Git data but cannot stand in for a commit.
        blob = next(f["git_object_id"] for f in result["files"] if f["mode"] == "100644")
        invalid = client.post(
            "/api/v1/repository-imports", json={"repository_id": source["id"], "snapshot_sha": blob}
        )
        invalid.raise_for_status()
        failure = wait(invalid.json()["id"])
        assert failure["status"] == "FAILED" and failure["result"] is None
        assert failure["error"]["code"] == "LOCAL_REPOSITORY_READ_FAILED"
        report = {
            "kind": "ENGINEERING_ACCEPTANCE",
            "input_kind": "REAL_LOCAL_GIT",
            "snapshot_sha": source["head_sha"],
            "checks": {
                "persisted_job_survived_api_restart": True,
                "real_review_records_preserved_across_restart": len(original_reviews),
                "job_was_queued_during_restart": before["status"] == "QUEUED",
                "real_import_complete": True,
                "idempotent_reimport": True,
                "real_blob_rejected_as_commit_without_conclusion": True,
            },
            "job_ids": [job_id, failure["id"]],
        }
        target = root / "artifacts/local-acceptance.json"
        target.parent.mkdir(exist_ok=True)
        target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        "Compose acceptance passed: real Git persistence/reimport, API restart, safe object-type rejection."
    )


if __name__ == "__main__":
    main()
