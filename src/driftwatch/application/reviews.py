"""Explicit source review with immutable originals and stale-resolution fencing."""

import hashlib
import json
from typing import Literal
from uuid import uuid4

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from driftwatch.annotation_ingestion import ComparisonState

from .models import Job, ReviewRecord, iso, utcnow
from .storage import CapacityExceeded, IdempotencyConflict, JobStateConflict, lock_workspace


class ReviewInvalid(ValueError):
    pass


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


class ReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    actor_label: str = Field(min_length=1, max_length=100)
    origin: Literal["HUMAN_DECLARED", "AI_ASSISTED_ENGINEERING_REVIEW"]
    source_reviewed: bool
    recorded_via: Literal[
        "DIRECT_LOCAL_OPERATOR",
        "ASSISTANT_RECORDED_USER_CONFIRMATION",
        "AUTOMATED_ENGINEERING_REVIEW",
    ] = "DIRECT_LOCAL_OPERATOR"
    confirmation_note: str = Field(default="", max_length=2000)

    @model_validator(mode="after")
    def explicit_attestation(self):
        if self.origin == "HUMAN_DECLARED" and not self.source_reviewed:
            raise ValueError("Explicit review acknowledgment is required")
        if (
            self.recorded_via == "ASSISTANT_RECORDED_USER_CONFIRMATION"
            and not self.confirmation_note
        ):
            raise ValueError(
                "A user confirmation reference is required for assistant-entered records"
            )
        if (
            self.origin == "AI_ASSISTED_ENGINEERING_REVIEW"
            and self.recorded_via != "AUTOMATED_ENGINEERING_REVIEW"
        ):
            raise ValueError("Engineering-origin records must identify automated entry")
        if self.origin == "HUMAN_DECLARED" and self.recorded_via == "AUTOMATED_ENGINEERING_REVIEW":
            raise ValueError("Automated entry cannot claim human review")
        return self


class ClaimInput(ReviewInput):
    document_path: str = Field(min_length=1, max_length=500)
    document_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    interpretation: str = Field(min_length=1, max_length=2000)
    scope: str = Field(min_length=1, max_length=1000)
    classification: Literal["EXPLICIT", "INFERRED", "AMBIGUOUS"]
    cutoff_basis: Literal["UNKNOWN", "DECLARED_ADOPTION_TIME", "DECLARED_RECORD_PROXY"] = "UNKNOWN"
    cutoff_time: AwareDatetime | None = None
    cutoff_rationale: str = Field(default="", max_length=2000)
    supersedes_claim_id: str | None = Field(default=None, pattern=r"^[0-9a-f-]{36}$")

    @model_validator(mode="after")
    def boundary(self):
        if self.end_line < self.start_line:
            raise ValueError("Source line range is reversed")
        if (self.cutoff_basis == "UNKNOWN") != (self.cutoff_time is None):
            raise ValueError("Unknown cutoff requires no timestamp; a declared cutoff requires one")
        if self.cutoff_time and (not self.cutoff_rationale or self.cutoff_time > utcnow()):
            raise ValueError("A declared boundary needs rationale and cannot be in the future")
        return self


class RelationInput(ReviewInput):
    commit_sha: str = Field(pattern=r"^[0-9a-f]{40}$")
    path: str = Field(min_length=1, max_length=500)
    patch_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    relation_label: Literal["SUPPORTS", "CONTRADICTS", "IRRELEVANT", "INSUFFICIENT"]
    rationale: str = Field(min_length=1, max_length=3000)
    supersedes_review_id: str | None = Field(default=None, pattern=r"^[0-9a-f-]{36}$")


class ResolutionInput(ReviewInput):
    commit_sha: str = Field(pattern=r"^[0-9a-f]{40}$")
    path: str = Field(min_length=1, max_length=500)
    patch_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    expected_review_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    resolved_label: Literal["SUPPORTS", "CONTRADICTS", "IRRELEVANT", "INSUFFICIENT", "UNRESOLVED"]
    rationale: str = Field(min_length=1, max_length=3000)


def public(record):
    return {
        "id": record.id,
        "kind": record.kind,
        "sequence_number": record.sequence_number,
        "import_job_id": record.import_job_id,
        "claim_id": record.claim_id,
        "actor_label": record.actor_label,
        "payload": record.payload,
        "created_at": iso(record.created_at),
        "identity_basis": "LOCAL_SHARED_KEY_SELF_DECLARED_ACTOR",
        "independence_verified": False,
    }


class Reviews:
    def __init__(self, store):
        self.store, self.settings, self.engine = store, store.settings, store.engine

    def _job(self, session, job_id):
        job = session.scalar(
            select(Job).where(Job.id == job_id, Job.workspace_id == self.settings.workspace_id)
        )
        if job is None:
            return None
        if job.kind != "local_repository_import" or job.status != "SUCCEEDED":
            raise ReviewInvalid("Review requires a completed real repository import")
        return job

    def _records(self, session, job_id):
        return session.scalars(
            select(ReviewRecord)
            .where(
                ReviewRecord.workspace_id == self.settings.workspace_id,
                ReviewRecord.import_job_id == job_id,
            )
            .order_by(ReviewRecord.sequence_number)
        ).all()

    def _claim(self, session, claim_id):
        return session.scalar(
            select(ReviewRecord).where(
                ReviewRecord.workspace_id == self.settings.workspace_id,
                ReviewRecord.id == claim_id,
                ReviewRecord.kind == "CLAIM",
            )
        )

    def _existing(self, session, key, fingerprint):
        record = session.scalar(
            select(ReviewRecord).where(
                ReviewRecord.workspace_id == self.settings.workspace_id,
                ReviewRecord.idempotency_key == key,
            )
        )
        if record and record.request_hash != fingerprint:
            raise IdempotencyConflict
        return record

    def _append(self, session, job, claim_id, kind, body, key, fingerprint, extra=None):
        count = len(self._records(session, job.id))
        if count >= 2000:
            raise CapacityExceeded
        record = ReviewRecord(
            id=str(uuid4()),
            workspace_id=self.settings.workspace_id,
            import_job_id=job.id,
            claim_id=claim_id,
            kind=kind,
            sequence_number=count + 1,
            actor_label=body.actor_label,
            idempotency_key=key,
            request_hash=fingerprint,
            payload={**body.model_dump(mode="json"), **(extra or {})},
            created_at=utcnow(),
        )
        session.add(record)
        session.flush()
        return public(record)

    def create_claim(self, job_id, body: ClaimInput, key):
        fingerprint = digest(
            {"kind": "CLAIM", "job_id": job_id, "body": body.model_dump(mode="json")}
        )
        with Session(self.engine) as session, session.begin():
            lock_workspace(session, self.settings.workspace_id)
            old = self._existing(session, key, fingerprint)
            if old:
                return public(old)
            job = self._job(session, job_id)
            if job is None:
                return None
            document = next(
                (d for d in job.result["documents"] if d["path"] == body.document_path), None
            )
            if document is None or document["sha256"] != body.document_sha256:
                raise ReviewInvalid("Document identity changed or is outside this import")
            if sum(r.kind == "CLAIM" for r in self._records(session, job.id)) >= 25:
                raise CapacityExceeded
            lines = document["text"].splitlines(keepends=True)
            if body.end_line > len(lines) or body.end_line - body.start_line > 200:
                raise ReviewInvalid("Source span exceeds the actual document or 201-line limit")
            quote = "".join(lines[body.start_line - 1 : body.end_line])
            if not quote.strip() or len(quote) > 32000:
                raise ReviewInvalid("Source span is empty or oversized")
            if body.supersedes_claim_id:
                parent = self._claim(session, body.supersedes_claim_id)
                if (
                    parent is None
                    or parent.import_job_id != job.id
                    or parent.payload["document_path"] != body.document_path
                ):
                    raise ReviewInvalid(
                        "A revision must refer to a claim for this exact source import/document"
                    )
                if any(
                    r.kind == "CLAIM" and r.payload.get("supersedes_claim_id") == parent.id
                    for r in self._records(session, job.id)
                ):
                    raise JobStateConflict
            return self._append(
                session,
                job,
                None,
                "CLAIM",
                body,
                key,
                fingerprint,
                {
                    "source_quote": quote,
                    "source_blob_id": document["git_object_id"],
                    "snapshot_sha": job.result["snapshot_sha"],
                    "temporal_basis_verified": False,
                    "schema_version": "source-review-v1",
                },
            )

    def _patch(self, job, body):
        patch = next(
            (
                p
                for p in job.result.get("patches", [])
                if p["commit_sha"] == body.commit_sha and p["path"] == body.path
            ),
            None,
        )
        if (
            patch is None
            or patch["patch"] is None
            or patch["sha256"] != body.patch_sha256
            or patch["exclusion_reason"]
        ):
            raise ReviewInvalid("Only the exact materialized, unexcluded patch may be reviewed")
        return patch

    def annotate(self, claim_id, body: RelationInput, key):
        fingerprint = digest(
            {"kind": "ANNOTATION", "claim_id": claim_id, "body": body.model_dump(mode="json")}
        )
        with Session(self.engine) as session, session.begin():
            lock_workspace(session, self.settings.workspace_id)
            old = self._existing(session, key, fingerprint)
            if old:
                return public(old)
            claim = self._claim(session, claim_id)
            if claim is None:
                return None
            if body.origin == "HUMAN_DECLARED" and claim.payload["origin"] != "HUMAN_DECLARED":
                raise ReviewInvalid(
                    "Confirm the source interpretation before recording human relations"
                )
            job = self._job(session, claim.import_job_id)
            self._patch(job, body)
            records = self._records(session, job.id)
            if any(
                r.kind == "CLAIM" and r.payload.get("supersedes_claim_id") == claim.id
                for r in records
            ):
                raise JobStateConflict
            previous = [
                r
                for r in records
                if r.kind == "ANNOTATION"
                and r.claim_id == claim_id
                and r.actor_label == body.actor_label
                and r.payload["origin"] == body.origin
                and r.payload["commit_sha"] == body.commit_sha
                and r.payload["path"] == body.path
            ]
            latest = previous[-1].id if previous else None
            if body.supersedes_review_id != latest:
                raise JobStateConflict
            return self._append(session, job, claim_id, "ANNOTATION", body, key, fingerprint)

    def resolve(self, claim_id, body: ResolutionInput, key):
        fingerprint = digest(
            {"kind": "RESOLUTION", "claim_id": claim_id, "body": body.model_dump(mode="json")}
        )
        with Session(self.engine) as session, session.begin():
            lock_workspace(session, self.settings.workspace_id)
            old = self._existing(session, key, fingerprint)
            if old:
                return public(old)
            claim = self._claim(session, claim_id)
            if claim is None:
                return None
            job = self._job(session, claim.import_job_id)
            self._patch(job, body)
            if any(
                r.kind == "CLAIM" and r.payload.get("supersedes_claim_id") == claim.id
                for r in self._records(session, job.id)
            ):
                raise JobStateConflict
            task = task_state(self._records(session, job.id), claim_id, body.commit_sha, body.path)
            if (
                task["review_digest"] != body.expected_review_digest
                or not task["source_annotation_ids"]
            ):
                raise JobStateConflict
            if body.origin != "HUMAN_DECLARED":
                raise ReviewInvalid(
                    "Engineering/model-origin records cannot adjudicate human relations"
                )
            if claim.payload["origin"] != "HUMAN_DECLARED":
                raise ReviewInvalid("Adjudication requires a confirmed human source interpretation")
            return self._append(
                session,
                job,
                claim_id,
                "RESOLUTION",
                body,
                key,
                fingerprint,
                {"source_annotation_ids": task["source_annotation_ids"]},
            )

    def export(self, job_id):
        with Session(self.engine) as session:
            job = self._job(session, job_id)
            if job is None:
                return None
            records = self._records(session, job_id)
            superseded = {
                r.payload["supersedes_claim_id"]
                for r in records
                if r.kind == "CLAIM" and r.payload.get("supersedes_claim_id")
            }
            tasks = []
            for claim in records:
                if claim.kind != "CLAIM" or claim.id in superseded:
                    continue
                for patch in job.result.get("patches", []):
                    if patch["patch"] is not None and not patch["exclusion_reason"]:
                        tasks.append(
                            {
                                "claim_id": claim.id,
                                "commit_sha": patch["commit_sha"],
                                "path": patch["path"],
                                "patch_sha256": patch["sha256"],
                                **task_state(records, claim.id, patch["commit_sha"], patch["path"]),
                            }
                        )
            return {
                "schema_version": "source-review-export-v1",
                "import_job_id": job.id,
                "repository_id": job.result["repository_id"],
                "snapshot_sha": job.result["snapshot_sha"],
                "records": [public(r) for r in records],
                "superseded_claim_ids": sorted(superseded),
                "tasks": tasks,
                "independence_verified": False,
                "aggregate_status": None,
                "assessment_state": "REVIEW_ONLY; VERSIONED_ASSESSMENT_AVAILABLE_SEPARATELY",
            }


def task_state(records, claim_id, commit_sha, path):
    matching = [
        r
        for r in records
        if r.claim_id == claim_id
        and r.payload.get("commit_sha") == commit_sha
        and r.payload.get("path") == path
    ]
    latest = {}
    for r in matching:
        if r.kind == "ANNOTATION":
            latest[(r.actor_label, r.payload["origin"])] = r
    human = [r for r in latest.values() if r.payload["origin"] == "HUMAN_DECLARED"]
    ids = sorted(r.id for r in human)
    version = digest(ids)
    resolutions = [
        r
        for r in matching
        if r.kind == "RESOLUTION" and r.payload["expected_review_digest"] == version
    ]
    labels = {r.payload["relation_label"] for r in human}
    state, label, resolution_id = ComparisonState.MISSING_REVIEW.value, None, None
    if len(human) >= 2:
        state = (
            ComparisonState.AGREED.value if len(labels) == 1 else ComparisonState.DISAGREEMENT.value
        )
        if len(labels) == 1:
            label = next(iter(labels))
    if resolutions:
        last = resolutions[-1]
        resolution_id = last.id
        if last.payload["resolved_label"] == "UNRESOLVED":
            state, label = ComparisonState.UNRESOLVED.value, None
        else:
            state, label = "ADJUDICATED", last.payload["resolved_label"]
    return {
        "state": state,
        "finalized_relation_label": label,
        "source_annotation_ids": ids,
        "review_digest": version,
        "resolution_id": resolution_id,
        "independence_verified": False,
        "temporal_eligibility": "NOT_VERIFIED",
    }
