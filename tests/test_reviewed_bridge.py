"""Real-source bridge/lineage checks; no invented human pair reviews or Git commits."""

import unittest
from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import test_source_reviews as approved_source
from fastapi.testclient import TestClient
from pydantic import ValidationError

from driftwatch.application.api import create_app
from driftwatch.application.local_git import RepositoryImport, object_view
from driftwatch.application.reviewed_assessment import AssessmentSpecInput, ReviewedAssessments
from driftwatch.application.reviews import ReviewInvalid, Reviews
from driftwatch.application.source_lineage import execute_lineage, prepare_lineage
from driftwatch.application.storage import JobStateConflict, JobStore
from driftwatch.application.worker import run_once


class ReviewedBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        approved_source.SourceReviewTests.setUpClass()

    def setUp(self):
        self.real = approved_source.SourceReviewTests()
        self.real.setUp()
        self.store, self.settings = self.real.store, self.real.settings
        self.reviews = self.real.service
        self.bridge = ReviewedAssessments(self.store)
        self.claim = self.reviews.create_claim(
            self.real.job_id, self.real.claim_body(), "actual-confirmation"
        )
        self.ai = self.reviews.annotate(
            self.claim["id"], self.real.ai_review(), "actual-ai-interpretation"
        )

    def tearDown(self):
        self.real.tearDown()

    def engineering_spec(self, **changes):
        # An explicitly AI-authored proposal, never a human-approved measurement spec.
        body = dict(
            actor_label="Codex engineering review",
            origin="AI_ASSISTED_ENGINEERING_REVIEW",
            source_reviewed=True,
            recorded_via="AUTOMATED_ENGINEERING_REVIEW",
            atomicity="COMPOUND",
            checkability="CHECKABLE",
            observable_implication="Original source passages retain fingerprints, and human versus model-origin records are distinguishable.",
            scope_paths=[self.real.document["path"]],
            boundary_mode="FILE_INTRODUCTION_PROXY",
            rationale="Engineering-only specification of the actual user-confirmed design rule. Human approval/atomicity review is absent; do not assess it decisively.",
        )
        return AssessmentSpecInput.model_validate({**body, **changes})

    def test_actual_ai_label_and_missing_spec_cannot_produce_an_assessment(self):
        envelope = self.bridge.prepare(self.claim["id"])
        self.assertEqual(
            envelope.fingerprint(), self.bridge.prepare(self.claim["id"]).fingerprint()
        )
        job, created = self.store.enqueue_reviewed_assessment(envelope)
        self.assertTrue(created)
        self.assertFalse(self.store.enqueue_reviewed_assessment(envelope)[1])
        self.assertTrue(run_once(self.store))
        outcome = self.store.get(job["id"])
        self.assertEqual(outcome["status"], "SUCCEEDED")
        self.assertEqual(outcome["result"]["state"], "BLOCKED")
        self.assertIsNone(outcome["result"]["aggregate_status"])
        self.assertIn("ASSESSMENT_SPEC_MISSING", outcome["result"]["blocking_reasons"])
        self.assertIn("HUMAN_RELATIONS_NOT_FINALIZED", outcome["result"]["blocking_reasons"])
        self.assertIn(
            "DECISION_BOUNDARY_UNKNOWN_OR_UNVERIFIED", outcome["result"]["blocking_reasons"]
        )
        self.assertEqual(outcome["result"]["finalized_relations_count"], 0)
        self.assertIsNone(outcome["result"]["bundle"])
        self.assertEqual(len(self.store.recent(kind="local_repository_import")), 1)
        self.assertEqual(len(self.store.recent(kind="reviewed_source_assessment")), 1)

    def test_proxy_is_verified_git_metadata_but_ai_spec_is_not_human_approval(self):
        spec = self.bridge.create_spec(self.claim["id"], self.engineering_spec(), "ai-spec")
        envelope = self.bridge.prepare(self.claim["id"], spec["id"])
        result = self.bridge.execute(envelope)
        self.assertEqual(result["state"], "BLOCKED")
        self.assertIn("ASSESSMENT_SPEC_NOT_HUMAN_CONFIRMED", result["blocking_reasons"])
        self.assertIn("CLAIM_NOT_REVIEWED_ATOMIC_AND_CHECKABLE", result["blocking_reasons"])
        self.assertEqual(result["cutoff_basis"], "ADR_RECORD_TIME_PROXY")
        self.assertFalse(result["proxy_provenance"]["actual_adoption_known"])
        self.assertEqual(result["temporal_scope"], "PROXY_RELATIVE_NOT_PROVEN_POST_ADOPTION")
        root = next(
            c for c in self.real.snapshot["commits"] if c["sha"] == self.real.patch["commit_sha"]
        )
        self.assertEqual(result["cutoff_time"], root["committer_time"])
        self.assertTrue(
            any(
                e["reason"] == "NOT_STRICTLY_AFTER_LOWER_PROXY_BOUNDARY"
                for e in result["excluded_patches"]
            )
        )
        self.assertIsNone(result["aggregate_status"])

    def test_old_review_version_replays_without_silently_using_new_records(self):
        frozen = self.bridge.prepare(self.claim["id"])
        revised = self.real.ai_review(supersedes_review_id=self.ai["id"])
        self.reviews.annotate(self.claim["id"], revised, "explicit-ai-review-revision")
        self.assertNotEqual(
            frozen.fingerprint(), self.bridge.prepare(self.claim["id"]).fingerprint()
        )
        result = self.bridge.execute(frozen)
        self.assertTrue(result["newer_reviews_observed_at_execution"])
        self.assertEqual(len(result["source_review_records"]), 2)
        wrong = frozen.model_copy(update={"source_digest": self.real.document["sha256"]})
        with self.assertRaises(ReviewInvalid):
            self.bridge.execute(wrong)
        for modified in (
            frozen.model_copy(
                update={"knowledge_as_of": frozen.knowledge_as_of - timedelta(seconds=1)}
            ),
            frozen.model_copy(update={"review_sequence": frozen.review_sequence + 100}),
        ):
            with self.assertRaises(ReviewInvalid):
                self.bridge.execute(modified)

    def test_spec_versions_scope_validation_and_superseded_claim_fencing(self):
        spec = self.bridge.create_spec(self.claim["id"], self.engineering_spec(), "original-spec")
        new = self.engineering_spec(supersedes_spec_id=spec["id"])
        updated = self.bridge.create_spec(self.claim["id"], new, "revised-spec")
        with self.assertRaises(JobStateConflict):
            self.bridge.prepare(self.claim["id"], spec["id"])
        self.assertEqual(str(self.bridge.prepare(self.claim["id"]).spec_id), updated["id"])
        for scopes in (["../outside"], ["docs/*"], ["/absolute"]):
            with self.assertRaises(ValidationError):
                self.engineering_spec(scope_paths=scopes)
        with self.assertRaises(ReviewInvalid):
            self.bridge.create_spec(
                self.claim["id"],
                self.engineering_spec(
                    scope_paths=["not-an-imported-source"], supersedes_spec_id=updated["id"]
                ),
                "missing-path",
            )
        self.reviews.create_claim(
            self.real.job_id,
            self.real.claim_body(supersedes_claim_id=self.claim["id"]),
            "same-confirmed-rule-new-version",
        )
        with self.assertRaises(JobStateConflict):
            self.bridge.prepare(self.claim["id"])

    def test_foreign_workspace_cannot_resolve_or_execute_private_source(self):
        envelope = self.bridge.prepare(self.claim["id"])
        other = JobStore(replace(self.settings, workspace_id="foreign-" + str(uuid4())))
        try:
            self.assertIsNone(ReviewedAssessments(other).prepare(self.claim["id"]))
            with self.assertRaises(ReviewInvalid):
                ReviewedAssessments(other).execute(envelope)
            self.assertIsNone(prepare_lineage(other, self.real.job_id, self.real.job_id))
        finally:
            other.close()

    def test_two_real_revisions_have_traceable_changes_and_no_label_transfer(self):
        oldest = self.real.patch["commit_sha"]
        original = self.store.enqueue_repository(
            RepositoryImport(repository_id="driftwatch", snapshot_sha=oldest)
        )[0]
        run_once(self.store)
        request = prepare_lineage(self.store, original["id"], self.real.job_id)
        queued, created = self.store.enqueue_lineage(request)
        self.assertTrue(created)
        run_once(self.store)
        lineage = self.store.get(queued["id"])["result"]
        self.assertEqual(lineage["history_relation"], "PREVIOUS_IS_ANCESTOR")
        self.assertFalse(lineage["labels_transferred"])
        self.assertFalse(lineage["assumption_identity_inferred"])
        with object_view(approved_source.ROOT, self.real.sha) as run:
            changed = set(run("diff", "--name-only", oldest, self.real.sha).decode().splitlines())
        actual = {
            r["target_path"] or r["previous_path"]
            for r in lineage["files"]
            if r["state"] != "UNCHANGED"
        }
        self.assertEqual(actual, changed)
        self.assertTrue(
            any(
                r["target_path"] == "docs/research/RELATED_WORK_MATRIX (1).md"
                for r in lineage["files"]
            )
        )
        self.assertEqual(len(Reviews(self.store).export(original["id"])["records"]), 0)
        same = execute_lineage(
            self.store, prepare_lineage(self.store, self.real.job_id, self.real.job_id)
        )
        self.assertEqual(same["counts"]["UNCHANGED"], len(self.real.snapshot["files"]))

    def test_http_auth_asynchronous_preflight_and_scope_safe_context(self):
        headers = {"Authorization": "Bearer " + self.settings.api_key}
        with TestClient(create_app(self.settings)) as client:
            path = f"/api/v1/claims/{self.claim['id']}"
            self.assertEqual(client.get(path + "/assessment-context").status_code, 401)
            context = client.get(path + "/assessment-context", headers=headers)
            self.assertEqual(context.status_code, 200)
            self.assertIsNone(context.json()["current_spec"])
            response = client.post(path + "/assessments", json={}, headers=headers)
            self.assertEqual(response.status_code, 202)
            self.assertEqual(
                client.post(path + "/assessments", json={}, headers=headers).status_code, 200
            )
            run_once(self.store)
            runs = client.get(path + "/assessment-context", headers=headers).json()["runs"]
            self.assertEqual(runs[0]["job"]["result"]["state"], "BLOCKED")
            self.assertTrue(runs[0]["matches_current_review_set"])
            self.assertNotIn("source_review_records", runs[0]["job"]["result"])


if __name__ == "__main__":
    unittest.main()
