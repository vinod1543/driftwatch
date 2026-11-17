"""Real owned-source review checks; no invented human annotations or Git history."""

import json
import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import delete

from driftwatch.application.api import create_app
from driftwatch.application.config import Settings
from driftwatch.application.database import upgrade_database
from driftwatch.application.local_git import RepositoryImport, read_snapshot
from driftwatch.application.models import Job
from driftwatch.application.reviews import (
    ClaimInput,
    RelationInput,
    ResolutionInput,
    ReviewInvalid,
    Reviews,
)
from driftwatch.application.storage import IdempotencyConflict, JobStateConflict, JobStore
from driftwatch.application.worker import run_once

ROOT = Path(__file__).resolve().parents[1]
CONFIRMED_RULE = "DriftWatch must retain the original source passage and keep human labels separate from model suggestions"


class SourceReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo_config = json.dumps({"driftwatch": str(ROOT)})
        # The user's confirmation is tied to this real historical revision, not mutable HEAD.
        cls.sha = "3dfd8449d2f395f9eb145c2c87bf25c3de75bdf4"
        settings = Settings("sqlite:///unused.db", "a" * 40, local_repositories=cls.repo_config)
        cls.snapshot = read_snapshot(
            settings, RepositoryImport(repository_id="driftwatch", snapshot_sha=cls.sha)
        )
        cls.document = next(
            d
            for d in cls.snapshot["documents"]
            if d["path"] == "docs/architecture/SYSTEM_ARCHITECTURE.md"
        )
        cls.line = next(
            i
            for i, text in enumerate(cls.document["text"].splitlines(), 1)
            if "cannot silently replace source text or human labels" in text
        )
        cls.patch = next(
            p
            for p in cls.snapshot["patches"]
            if p["path"] == cls.document["path"]
            and p["patch"]
            and "cannot silently replace source text or human labels" in p["patch"]
        )

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        url = os.environ.get(
            "DRIFTWATCH_TEST_DATABASE_URL",
            "sqlite:///" + (Path(self.temp.name) / "reviews.db").as_posix(),
        )
        self.settings = Settings(
            url,
            "review-test-" + "a" * 40,
            workspace_id="review-" + str(uuid4()),
            local_repositories=self.repo_config,
        )
        upgrade_database(url)
        self.store = JobStore(self.settings)
        self.service = Reviews(self.store)
        self.job_id = self.store.enqueue_repository(
            RepositoryImport(repository_id="driftwatch", snapshot_sha=self.sha)
        )[0]["id"]
        run_once(self.store)

    def tearDown(self):
        with self.store.engine.begin() as connection:
            connection.execute(delete(Job).where(Job.workspace_id == self.settings.workspace_id))
        self.store.close()
        self.temp.cleanup()

    def claim_body(self, **changes):
        # Actual project-lead confirmation in this conversation on 2026-11-03.
        body = dict(
            actor_label="Project lead (confirmed in chat)",
            origin="HUMAN_DECLARED",
            source_reviewed=True,
            recorded_via="ASSISTANT_RECORDED_USER_CONFIRMATION",
            confirmation_note="Project lead explicitly confirmed this exact project rule in chat on 2026-11-03. Codex records the confirmation; this is not independent annotation.",
            document_path=self.document["path"],
            document_sha256=self.document["sha256"],
            start_line=self.line,
            end_line=self.line,
            interpretation=CONFIRMED_RULE,
            scope="Required design behavior of DriftWatch; the passage and confirmation do not verify implementation compliance.",
            classification="EXPLICIT",
        )
        return ClaimInput.model_validate({**body, **changes})

    def ai_review(self, **changes):
        body = dict(
            actor_label="Codex engineering review",
            origin="AI_ASSISTED_ENGINEERING_REVIEW",
            source_reviewed=True,
            recorded_via="AUTOMATED_ENGINEERING_REVIEW",
            commit_sha=self.patch["commit_sha"],
            path=self.patch["path"],
            patch_sha256=self.patch["sha256"],
            relation_label="SUPPORTS",
            rationale="The actual added architecture passage explicitly states this constraint. This is an AI-authored textual engineering interpretation, not evidence of runtime compliance or a human reference label.",
        )
        return RelationInput.model_validate({**body, **changes})

    def test_confirmed_source_span_is_exact_durable_and_idempotent(self):
        body = self.claim_body()
        first = self.service.create_claim(self.job_id, body, "confirmed-rule")
        self.assertEqual(
            first["id"], self.service.create_claim(self.job_id, body, "confirmed-rule")["id"]
        )
        self.assertEqual(
            first["payload"]["source_quote"],
            self.document["text"].splitlines(keepends=True)[self.line - 1],
        )
        self.assertFalse(first["independence_verified"])
        self.assertFalse(first["payload"]["temporal_basis_verified"])
        restarted = JobStore(self.settings)
        try:
            exported = Reviews(restarted).export(self.job_id)
            self.assertEqual(len(exported["records"]), 1)
            self.assertTrue(all(t["state"] == "MISSING_REVIEW" for t in exported["tasks"]))
            self.assertIsNone(exported["aggregate_status"])
        finally:
            restarted.close()
        with self.assertRaises(IdempotencyConflict):
            self.service.create_claim(
                self.job_id,
                self.claim_body(scope="A changed scope requires a new version."),
                "confirmed-rule",
            )

    def test_mismatched_span_identity_and_missing_confirmation_are_rejected(self):
        with self.assertRaises(ReviewInvalid):
            self.service.create_claim(
                self.job_id,
                self.claim_body(end_line=len(self.document["text"].splitlines()) + 1),
                "outside",
            )
        other = next(d for d in self.snapshot["documents"] if d["path"] != self.document["path"])
        with self.assertRaises(ReviewInvalid):
            self.service.create_claim(
                self.job_id, self.claim_body(document_sha256=other["sha256"]), "wrong-document"
            )
        for changes in (
            {"source_reviewed": False},
            {"confirmation_note": ""},
            {"cutoff_basis": "DECLARED_ADOPTION_TIME"},
        ):
            with self.assertRaises(ValidationError):
                self.claim_body(**changes)
        self.assertEqual(self.service.export(self.job_id)["records"], [])

    def test_ai_annotation_is_preserved_but_never_counts_as_human_agreement(self):
        claim = self.service.create_claim(self.job_id, self.claim_body(), "claim")
        review = self.service.annotate(claim["id"], self.ai_review(), "ai-review")
        self.assertEqual(
            self.service.annotate(claim["id"], self.ai_review(), "ai-review")["id"], review["id"]
        )
        data = self.service.export(self.job_id)
        task = next(
            t
            for t in data["tasks"]
            if t["path"] == self.patch["path"] and t["commit_sha"] == self.patch["commit_sha"]
        )
        self.assertEqual(task["state"], "MISSING_REVIEW")
        self.assertEqual(task["source_annotation_ids"], [])
        self.assertIsNone(task["finalized_relation_label"])
        self.assertEqual(data["records"][1]["payload"]["origin"], "AI_ASSISTED_ENGINEERING_REVIEW")
        with self.assertRaises(JobStateConflict):
            self.service.annotate(claim["id"], self.ai_review(), "duplicate-actor-without-version")

    def test_cross_workspace_reads_writes_and_exports_are_denied(self):
        claim = self.service.create_claim(self.job_id, self.claim_body(), "claim")
        other = JobStore(replace(self.settings, workspace_id="foreign-" + str(uuid4())))
        try:
            service = Reviews(other)
            self.assertIsNone(service.export(self.job_id))
            self.assertIsNone(service.create_claim(self.job_id, self.claim_body(), "claim"))
            self.assertIsNone(service.annotate(claim["id"], self.ai_review(), "review"))
        finally:
            other.close()

    def test_resolution_without_real_human_annotations_is_rejected(self):
        claim = self.service.create_claim(self.job_id, self.claim_body(), "claim")
        self.service.annotate(claim["id"], self.ai_review(), "ai-review")
        task = next(
            t
            for t in self.service.export(self.job_id)["tasks"]
            if t["path"] == self.patch["path"] and t["commit_sha"] == self.patch["commit_sha"]
        )
        body = self.ai_review().model_dump(
            exclude={"relation_label", "rationale", "supersedes_review_id"}
        )
        resolution = ResolutionInput.model_validate(
            {
                **body,
                "expected_review_digest": task["review_digest"],
                "resolved_label": "UNRESOLVED",
                "rationale": "No human patch relation review exists; this must not finalize a human relation.",
            }
        )
        with self.assertRaises(JobStateConflict):
            self.service.resolve(claim["id"], resolution, "not-human-resolution")

    def test_api_requires_auth_keys_and_preserves_actual_confirmation(self):
        with TestClient(create_app(self.settings)) as client:
            path = f"/api/v1/repository-imports/{self.job_id}/reviews"
            self.assertEqual(client.get(path).status_code, 401)
            headers = {"Authorization": "Bearer " + self.settings.api_key}
            create = f"/api/v1/repository-imports/{self.job_id}/claims"
            self.assertEqual(
                client.post(
                    create, json=self.claim_body().model_dump(mode="json"), headers=headers
                ).status_code,
                422,
            )
            response = client.post(
                create,
                json=self.claim_body().model_dump(mode="json"),
                headers={**headers, "Idempotency-Key": "actual-confirmation"},
            )
            self.assertEqual(response.status_code, 201)
            self.assertEqual(
                client.get(path, headers=headers).json()["records"][0]["payload"]["interpretation"],
                CONFIRMED_RULE,
            )

    def test_revision_preserves_original_and_rejects_competing_forks(self):
        first = self.service.create_claim(self.job_id, self.claim_body(), "original")
        version = self.claim_body(supersedes_claim_id=first["id"])
        second = self.service.create_claim(self.job_id, version, "same-rule-new-version")
        data = self.service.export(self.job_id)
        self.assertEqual([r["sequence_number"] for r in data["records"]], [1, 2])
        self.assertEqual(data["records"][0]["payload"]["interpretation"], CONFIRMED_RULE)
        self.assertEqual(data["superseded_claim_ids"], [first["id"]])
        self.assertTrue(all(t["claim_id"] == second["id"] for t in data["tasks"]))
        with self.assertRaises(JobStateConflict):
            self.service.create_claim(self.job_id, version, "competing-fork")
        with self.assertRaises(JobStateConflict):
            self.service.annotate(first["id"], self.ai_review(), "superseded-target")


if __name__ == "__main__":
    unittest.main()
