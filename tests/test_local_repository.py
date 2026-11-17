"""Integration checks against this project's actual committed history; no invented history."""

import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import delete

from driftwatch.application.api import create_app
from driftwatch.application.config import Settings
from driftwatch.application.database import upgrade_database
from driftwatch.application.local_git import (
    LocalRepositoryError,
    RepositoryImport,
    excluded_path,
    object_view,
    read_snapshot,
    resolve_head,
)
from driftwatch.application.models import Job
from driftwatch.application.storage import JobStore
from driftwatch.application.worker import run_once

ROOT = Path(__file__).resolve().parents[1]


class RealLocalRepositoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sha = resolve_head(ROOT)
        cls.config = json.dumps({"driftwatch": str(ROOT)})

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        url = os.environ.get(
            "DRIFTWATCH_TEST_DATABASE_URL",
            "sqlite:///" + (Path(self.temp.name) / "repository.db").as_posix(),
        )
        self.settings = Settings(
            url,
            "test-access-" + "a" * 40,
            workspace_id="real-repo-" + str(uuid4()),
            local_repositories=self.config,
        )
        upgrade_database(url)
        self.store = JobStore(self.settings)
        self.request = RepositoryImport(repository_id="driftwatch", snapshot_sha=self.sha)

    def tearDown(self):
        with self.store.engine.begin() as connection:
            connection.execute(delete(Job).where(Job.workspace_id == self.settings.workspace_id))
        self.store.close()
        self.temp.cleanup()

    def test_real_snapshot_preserves_document_bytes_and_blob_identity(self):
        result = read_snapshot(self.settings, self.request)
        self.assertEqual(result["snapshot_sha"], self.sha)
        self.assertEqual(result["input_kind"], "REAL_LOCAL_GIT")
        self.assertTrue(result["commits"])
        self.assertEqual(result["commits"][0]["sha"], self.sha)
        self.assertIsNone(result["aggregate_status"])
        self.assertEqual(result["review_state"], "NOT_REVIEWED")
        self.assertTrue(result["patches"])
        for artifact in result["patches"]:
            self.assertIsNone(artifact["relation_label"])
            self.assertEqual(artifact["temporal_eligibility"], "NOT_EVALUATED")
            if artifact["patch"] is not None:
                self.assertEqual(
                    artifact["sha256"], hashlib.sha256(artifact["patch"].encode()).hexdigest()
                )
        with object_view(ROOT, self.sha) as run:
            for document in result["documents"]:
                content = run("cat-file", "blob", document["git_object_id"])
                self.assertEqual(document["text"].encode(), content)
                self.assertEqual(document["sha256"], hashlib.sha256(content).hexdigest())

    def test_idempotent_durable_import_and_export_use_real_commit(self):
        app = create_app(self.settings)
        headers = {"Authorization": "Bearer " + self.settings.api_key}
        with TestClient(app) as client:
            self.assertEqual(client.get("/api/v1/repositories").status_code, 401)
            sources = client.get("/api/v1/repositories", headers=headers).json()["items"]
            self.assertEqual(sources[0]["head_sha"], self.sha)
            self.assertNotIn(str(ROOT), str(sources))
            response = client.post(
                "/api/v1/repository-imports", json=self.request.model_dump(), headers=headers
            )
            self.assertEqual(response.status_code, 202)
            job_id = response.json()["id"]
            repeated = client.post(
                "/api/v1/repository-imports", json=self.request.model_dump(), headers=headers
            )
            self.assertEqual(repeated.status_code, 200)
            self.assertEqual(repeated.json()["id"], job_id)
            self.assertEqual(
                client.get(
                    f"/api/v1/repository-imports/{job_id}/export", headers=headers
                ).status_code,
                409,
            )
            run_once(self.store)
            response = client.get(f"/api/v1/repository-imports/{job_id}/export", headers=headers)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["snapshot_sha"], self.sha)
            self.assertIn("attachment", response.headers["content-disposition"])
            self.assertEqual(self.store.get(job_id)["status"], "SUCCEEDED")
            self.assertNotIn("documents", self.store.recent()[0]["result"])
            self.assertIsNone(self.store.get(job_id)["result"]["aggregate_status"])

    def test_unapproved_path_and_arbitrary_revision_are_rejected(self):
        with self.assertRaises(ValidationError):
            RepositoryImport(repository_id="../outside", snapshot_sha=self.sha)
        with self.assertRaises(ValidationError):
            RepositoryImport(repository_id="driftwatch", snapshot_sha="HEAD")
        with self.assertRaises(LocalRepositoryError):
            read_snapshot(
                self.settings, RepositoryImport(repository_id="unapproved", snapshot_sha=self.sha)
            )
        self.assertEqual(excluded_path(".env", "100644"), "SENSITIVE_PATH")
        self.assertEqual(excluded_path("docs/../.env", "100644"), "UNSAFE_PATH")
        self.assertEqual(excluded_path("docs/linked.md", "120000"), "SYMLINK_OR_SUBMODULE")
        self.assertEqual(
            excluded_path("tests/test_discovery.py", "100644"),
            "TEST_OR_DATA_CONTENT_NOT_PRODUCT_EVIDENCE",
        )

    def test_inherited_git_command_configuration_is_ignored(self):
        # A hostile inherited config cannot turn the object reader into a command runner.
        with patch.dict(
            os.environ,
            {
                "GIT_CONFIG_COUNT": "1",
                "GIT_CONFIG_KEY_0": "core.fsmonitor",
                "GIT_CONFIG_VALUE_0": "a-command-that-must-not-run",
            },
        ):
            with object_view(ROOT, self.sha) as run:
                self.assertEqual(run("rev-parse", "--verify", self.sha).decode().strip(), self.sha)

    def test_old_real_revision_remains_distinct_and_worker_checks_access(self):
        with object_view(ROOT, self.sha) as run:
            oldest = run("rev-list", "--max-parents=0", self.sha).decode().strip().splitlines()[0]
        older = RepositoryImport(repository_id="driftwatch", snapshot_sha=oldest)
        first = self.store.enqueue_repository(self.request)[0]
        second = self.store.enqueue_repository(older)[0]
        self.assertNotEqual(first["id"], second["id"])
        run_once(self.store)
        run_once(self.store)
        self.assertEqual(self.store.get(first["id"])["result"]["snapshot_sha"], self.sha)
        self.assertEqual(self.store.get(second["id"])["result"]["snapshot_sha"], oldest)
        forbidden = RepositoryImport(repository_id="unapproved", snapshot_sha=self.sha)
        rejected = self.store.enqueue_repository(forbidden)[0]
        run_once(self.store)
        job = self.store.get(rejected["id"])
        self.assertEqual(job["status"], "FAILED")
        self.assertEqual(job["error"]["code"], "LOCAL_REPOSITORY_READ_FAILED")
        self.assertIsNone(job["result"])


if __name__ == "__main__":
    unittest.main()
