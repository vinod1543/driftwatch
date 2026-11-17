"""Versioned bridge from explicit source reviews to the legacy conservative rule.

Readiness failures are BLOCKED with no aggregate status. A verified Git file
introduction is only a record-time proxy; never evidence of actual adoption.
"""

import hashlib
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import PurePosixPath
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from driftwatch.assessment import AGGREGATION_RULE_VERSION, aggregate_status
from driftwatch.domain import (
    Assumption,
    EvidenceArtifact,
    EvidenceBundle,
    EvidenceRelation,
    SearchOutcome,
)

from .local_git import LocalRepositoryError, object_view, registry
from .models import aware, iso, utcnow
from .reviews import ReviewInput, ReviewInvalid, Reviews, digest, public, task_state
from .storage import JobStateConflict, lock_workspace

VERSION = "reviewed-source-assessment-v1"


class AssessmentSpecInput(ReviewInput):
    atomicity: Literal["ATOMIC", "COMPOUND", "AMBIGUOUS"]
    checkability: Literal["CHECKABLE", "NOT_CHECKABLE", "UNCERTAIN"]
    observable_implication: str = Field(min_length=1, max_length=2000)
    scope_paths: list[str] = Field(min_length=1, max_length=25)
    boundary_mode: Literal["CLAIM_DECLARATION", "FILE_INTRODUCTION_PROXY"]
    rationale: str = Field(min_length=1, max_length=3000)
    supersedes_spec_id: UUID | None = None

    @model_validator(mode="after")
    def paths(self):
        for path in self.scope_paths:
            if path == ".":
                continue
            if (
                not path
                or len(path) > 500
                or PurePosixPath(path).is_absolute()
                or any(p in {".", ".."} for p in path.split("/"))
                or any(c in path for c in ("\\", "\x00", "\r", "\n", "*", "?", "[", "]", ":"))
            ):
                raise ValueError(
                    "Scope paths must be exact relative files/directories, or an explicit '.'"
                )
        if len(set(self.scope_paths)) != len(self.scope_paths):
            raise ValueError("Scope paths must not repeat")
        return self


class AssessmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    spec_id: UUID | None = None


class ReviewedAssessmentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["reviewed-source-assessment-v1"] = VERSION
    input_kind: Literal["REAL_LOCAL_REVIEW"] = "REAL_LOCAL_REVIEW"
    import_job_id: UUID
    claim_id: UUID
    spec_id: UUID | None
    snapshot_sha: str = Field(pattern=r"^[0-9a-f]{40}$")
    source_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    review_sequence: int = Field(ge=1)
    review_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    knowledge_as_of: AwareDatetime

    def fingerprint(self):
        return digest(self.model_dump(mode="json"))


def in_scope(path, scopes):
    return any(s == "." or path == s or path.startswith(s + "/") for s in scopes)


class ReviewedAssessments:
    def __init__(self, store):
        self.store, self.settings, self.engine = store, store.settings, store.engine
        self.reviews = Reviews(store)

    def create_spec(self, claim_id, body: AssessmentSpecInput, key):
        fingerprint = digest(
            {"kind": "ASSESSMENT_SPEC", "claim_id": claim_id, "body": body.model_dump(mode="json")}
        )
        with Session(self.engine) as session, session.begin():
            lock_workspace(session, self.settings.workspace_id)
            old = self.reviews._existing(session, key, fingerprint)
            if old:
                return public(old)
            claim = self.reviews._claim(session, claim_id)
            if claim is None:
                return None
            job = self.reviews._job(session, claim.import_job_id)
            paths = [p["path"] for p in job.result["files"]] + [
                p["path"] for p in job.result.get("patches", [])
            ]
            if any(not any(in_scope(p, [scope]) for p in paths) for scope in body.scope_paths):
                raise ReviewInvalid(
                    "An assessment scope path is not present in the imported source inventory"
                )

            records = self.reviews._records(session, job.id)
            if any(
                r.kind == "CLAIM" and r.payload.get("supersedes_claim_id") == claim.id
                for r in records
            ):
                raise JobStateConflict
            versions = [
                r for r in records if r.kind == "ASSESSMENT_SPEC" and r.claim_id == claim_id
            ]
            latest = versions[-1].id if versions else None
            if (str(body.supersedes_spec_id) if body.supersedes_spec_id else None) != latest:
                raise JobStateConflict
            # The declared population is source-text patches admitted by the import
            # policy. A scope path does not turn excluded/failed reads into success.
            return self.reviews._append(
                session,
                job,
                claim_id,
                "ASSESSMENT_SPEC",
                body,
                key,
                fingerprint,
                {"schema_version": VERSION, "population": "IMPORTED_SOURCE_TEXT_PATCHES"},
            )

    def prepare(self, claim_id, spec_id=None):
        with Session(self.engine) as session:
            claim = self.reviews._claim(session, claim_id)
            if claim is None:
                return None
            job = self.reviews._job(session, claim.import_job_id)
            records = self.reviews._records(session, job.id)
            if any(
                r.kind == "CLAIM" and r.payload.get("supersedes_claim_id") == claim.id
                for r in records
            ):
                raise JobStateConflict
            specs = [r for r in records if r.kind == "ASSESSMENT_SPEC" and r.claim_id == claim_id]
            latest = specs[-1].id if specs else None
            if spec_id is not None and str(spec_id) != latest:
                raise JobStateConflict
            # The boundary is the actual frozen information set, not a backdated
            # historical experiment or an assertion that this is current HEAD.
            known = max(
                [datetime.fromisoformat(job.result["observed_at"])]
                + [aware(r.created_at) for r in records]
            )
            return ReviewedAssessmentInput(
                import_job_id=job.id,
                claim_id=claim.id,
                spec_id=latest,
                snapshot_sha=job.result["snapshot_sha"],
                source_digest=digest(job.result),
                review_sequence=records[-1].sequence_number,
                review_digest=digest([public(r) for r in records]),
                knowledge_as_of=known,
            )

    def execute(self, envelope: ReviewedAssessmentInput):
        with Session(self.engine) as session:
            job = self.reviews._job(session, str(envelope.import_job_id))
            if job is None:
                raise ReviewInvalid("Source import is unavailable in this workspace")
            records = [
                r
                for r in self.reviews._records(session, job.id)
                if r.sequence_number <= envelope.review_sequence
            ]
            if not records or records[-1].sequence_number != envelope.review_sequence:
                raise ReviewInvalid(
                    "Frozen review sequence does not identify the captured record set"
                )
            if (
                digest(job.result) != envelope.source_digest
                or digest([public(r) for r in records]) != envelope.review_digest
            ):
                raise ReviewInvalid("Frozen source or review content no longer matches its digest")
            claim = next(
                (r for r in records if r.kind == "CLAIM" and r.id == str(envelope.claim_id)), None
            )
            spec = next(
                (
                    r
                    for r in records
                    if r.kind == "ASSESSMENT_SPEC"
                    and r.id == str(envelope.spec_id)
                    and r.claim_id == str(envelope.claim_id)
                ),
                None,
            )
            if claim is None or job.result["snapshot_sha"] != envelope.snapshot_sha:
                raise ReviewInvalid("Frozen source/claim identity is invalid")
            known = max(
                [datetime.fromisoformat(job.result["observed_at"])]
                + [aware(r.created_at) for r in records]
            )
            if envelope.knowledge_as_of != known:
                raise ReviewInvalid(
                    "Knowledge boundary does not match actual frozen source/review availability"
                )
            if any(
                r.kind == "CLAIM" and r.payload.get("supersedes_claim_id") == claim.id
                for r in records
            ):
                raise ReviewInvalid("Claim was already superseded within the frozen review set")
            versions = [
                r for r in records if r.kind == "ASSESSMENT_SPEC" and r.claim_id == claim.id
            ]
            if (versions[-1].id if versions else None) != (
                str(envelope.spec_id) if envelope.spec_id else None
            ):
                raise ReviewInvalid(
                    "Assessment specification is not the active version in the frozen record set"
                )
            source = job.result
            claim_data, spec_data = claim.payload, spec.payload if spec else None
            saved_records = [public(r) for r in records]
            tasks = {
                (p["commit_sha"], p["path"]): task_state(
                    records, claim.id, p["commit_sha"], p["path"]
                )
                for p in source.get("patches", [])
                if p["patch"] is not None and not p["exclusion_reason"]
            }
            current_sequence = max(
                r.sequence_number for r in self.reviews._records(session, job.id)
            )
        # No database transaction/lock is held over Git reads or evaluation.
        reasons, cutoff, basis, proxy = [], None, "UNKNOWN", None
        if claim_data["origin"] != "HUMAN_DECLARED":
            reasons.append("SOURCE_INTERPRETATION_NOT_HUMAN_CONFIRMED")
        if claim_data["classification"] == "AMBIGUOUS":
            reasons.append("AMBIGUOUS_INTERPRETATION")
        if spec_data is None:
            reasons.append("ASSESSMENT_SPEC_MISSING")
        else:
            if spec_data["origin"] != "HUMAN_DECLARED":
                reasons.append("ASSESSMENT_SPEC_NOT_HUMAN_CONFIRMED")
            if spec_data["atomicity"] != "ATOMIC" or spec_data["checkability"] != "CHECKABLE":
                reasons.append("CLAIM_NOT_REVIEWED_ATOMIC_AND_CHECKABLE")
            if spec_data["boundary_mode"] == "FILE_INTRODUCTION_PROXY":
                root = registry(self.settings).get(source["repository_id"])
                if root is None:
                    reasons.append("LOCAL_SOURCE_NOT_APPROVED")
                else:
                    try:
                        with object_view(root, source["snapshot_sha"]) as run:
                            rows = (
                                run(
                                    "log",
                                    "--first-parent",
                                    "--diff-filter=A",
                                    "--format=%H%x09%ct",
                                    source["snapshot_sha"],
                                    "--",
                                    claim_data["document_path"],
                                )
                                .decode()
                                .splitlines()
                            )
                        # Delete/re-add is ambiguous: do not arbitrarily choose a clock.
                        if len(rows) != 1:
                            reasons.append("FILE_INTRODUCTION_PROXY_AMBIGUOUS")
                        else:
                            sha, timestamp = rows[0].split("\t")
                            with object_view(root, source["snapshot_sha"]) as run:
                                first_text = run(
                                    "cat-file",
                                    "blob",
                                    sha + ":" + claim_data["document_path"],
                                    limit=131072,
                                ).decode("utf-8")
                            if claim_data["source_quote"] not in first_text:
                                reasons.append("INTERPRETATION_NOT_PRESENT_AT_FILE_INTRODUCTION")
                            cutoff, basis = (
                                datetime.fromtimestamp(int(timestamp), UTC),
                                "ADR_RECORD_TIME_PROXY",
                            )
                            proxy = {
                                "commit_sha": sha,
                                "path": claim_data["document_path"],
                                "verified_fact": "FIRST_PARENT_PATH_ADDITION",
                                "actual_adoption_known": False,
                            }
                    except (LocalRepositoryError, ValueError, OSError, UnicodeError):
                        reasons.append("FILE_INTRODUCTION_PROXY_UNAVAILABLE")
            else:
                reasons.append("DECISION_BOUNDARY_UNVERIFIED")
        if cutoff is None:
            reasons.append("DECISION_BOUNDARY_UNKNOWN_OR_UNVERIFIED")
        elif cutoff > envelope.knowledge_as_of:
            reasons.append("PROXY_AFTER_KNOWLEDGE_BOUNDARY")
        if envelope.knowledge_as_of > utcnow():
            reasons.append("CLOCK_ORDER_UNCERTAIN")
        if source.get("history_truncated") or source.get("patch_inventory_truncated"):
            reasons.append("IMPORT_COVERAGE_TRUNCATED")
        scopes = spec_data["scope_paths"] if spec_data else ["."]
        commit_times = {
            c["sha"]: datetime.fromisoformat(c["committer_time"]) for c in source["commits"]
        }
        eligible, excluded, unresolved = [], [], []
        for patch in source.get("patches", []):
            identity = {k: patch[k] for k in ("commit_sha", "path", "sha256")}
            event = commit_times.get(patch["commit_sha"])
            reason = None
            if not in_scope(patch["path"], scopes):
                reason = "OUTSIDE_DECLARED_PATH_SCOPE"
            elif event is None or event > envelope.knowledge_as_of:
                reason = "EVENT_TIME_UNKNOWN_OR_AFTER_KNOWLEDGE_BOUNDARY"
                reasons.append("EVIDENCE_TIME_UNAVAILABLE")
            elif cutoff and event <= cutoff:
                reason = "NOT_STRICTLY_AFTER_LOWER_PROXY_BOUNDARY"
            elif patch["exclusion_reason"] or patch["patch"] is None:
                reason = patch["exclusion_reason"] or "PATCH_UNAVAILABLE"
                if reason != "TEST_OR_DATA_CONTENT_NOT_PRODUCT_EVIDENCE":
                    reasons.append("IN_SCOPE_PATCH_UNAVAILABLE")
            else:
                task = tasks[(patch["commit_sha"], patch["path"])]
                if task["finalized_relation_label"] is None or task["state"] not in {
                    "AGREED",
                    "ADJUDICATED",
                }:
                    unresolved.append({**identity, "review_state": task["state"]})
                else:
                    eligible.append((patch, task, event))
            if reason:
                excluded.append({**identity, "reason": reason})
        if unresolved:
            reasons.append("HUMAN_RELATIONS_NOT_FINALIZED")
        result = {
            "schema_version": VERSION,
            "input_kind": "REAL_LOCAL_REVIEW",
            "state": "BLOCKED",
            "aggregate_status": None,
            "aggregation_rule_version": AGGREGATION_RULE_VERSION,
            "descriptor": envelope.model_dump(mode="json"),
            "knowledge_as_of": iso(envelope.knowledge_as_of),
            "knowledge_semantics": "LATEST_CAPTURED_SOURCE_OR_REVIEW_AVAILABILITY; NOT_CURRENT_HEAD",
            "review_sequence": envelope.review_sequence,
            "newer_reviews_observed_at_execution": current_sequence > envelope.review_sequence,
            "source_interpretation": claim_data,
            "assessment_spec": spec_data,
            "cutoff_time": iso(cutoff),
            "cutoff_basis": basis,
            "cutoff_semantics": "LOWER_BOUNDARY_STRICTLY_LATER",
            "proxy_provenance": proxy,
            "temporal_scope": "PROXY_RELATIVE_NOT_PROVEN_POST_ADOPTION" if proxy else "UNVERIFIED",
            "independence_verified": False,
            "research_reference_validated": False,
            "excluded_patches": excluded,
            "unresolved_tasks": unresolved,
            "finalized_relations_count": len(eligible),
            "source_review_records": saved_records,
            "blocking_reasons": sorted(set(reasons)),
            "bundle": None,
        }
        if reasons:
            return result
        bundle = build_bundle(envelope, source, claim_data, spec_data, eligible, cutoff, basis)
        status = aggregate_status(bundle)
        bundle = replace(bundle, aggregate_status=status)
        result.update(state="ASSESSED", aggregate_status=status.value, bundle=bundle.to_dict())
        return result


def build_bundle(envelope, source, claim, spec, eligible, cutoff, basis):
    """Adapt only finalized relations; never invent human reviewer/source IDs."""
    bundle_id = "reviewed:" + envelope.fingerprint()
    claim_id, search_id = str(envelope.claim_id), "search:" + envelope.fingerprint()
    assumption = Assumption(
        case_id=str(envelope.import_job_id),
        repository_id=source["repository_id"],
        adr_id=claim["document_path"],
        assumption_id=claim_id,
        original_adr_span=claim["source_quote"],
        normalized_assumption=claim["interpretation"],
        explicit_or_inferred=claim["classification"],
        atomicity=spec["atomicity"],
        checkability=spec["checkability"],
        reviewer_id=claim["actor_label"],
        guideline_version="local-source-review-v1",
        observable_implication=spec["observable_implication"],
        plausible_evidence_source="Declared scoped immutable Git source-text patches",
        source_provenance=claim["source_blob_id"],
    )
    artifacts, relations = [], []
    for patch, task, event in eligible:
        evidence_id = "patch:" + digest(
            {"sha": patch["commit_sha"], "path": patch["path"], "content": patch["sha256"]}
        )
        if hashlib.sha256(patch["patch"].encode()).hexdigest() != patch["sha256"]:
            raise ReviewInvalid("Materialized patch fingerprint does not match its bytes")
        artifacts.append(
            EvidenceArtifact(
                evidence_id=evidence_id,
                search_id=search_id,
                source_type="COMMIT",
                source_id=patch["commit_sha"],
                url_or_path=patch["source_reference"],
                revision_sha=patch["commit_sha"],
                created_time=None,
                updated_time=None,
                event_time=event,
                author_time=None,
                committer_time=event,
                merged_time=None,
                retrieved_time=datetime.fromisoformat(source["observed_at"]),
                relevant_span=patch["patch"],
                temporal_basis="COMMITTER_TIME",
                version_uncertainty="Proxy-relative source review; no actual adoption/deployment claim",
            )
        )
        relations.append(
            EvidenceRelation(
                annotation_id="finalized:"
                + digest(task["source_annotation_ids"] + [task["resolution_id"] or ""]),
                annotation_unit_id=evidence_id + ":" + claim_id,
                case_id=str(envelope.import_job_id),
                assumption_id=claim_id,
                evidence_id=evidence_id,
                search_id=search_id,
                evidence_bundle_id=bundle_id,
                temporal_eligibility="ELIGIBLE",
                relation_label=task["finalized_relation_label"],
                rationale="Explicit operational "
                + task["state"]
                + "; original records retained in bridge output",
                annotator_id="source-annotations:" + ",".join(task["source_annotation_ids"]),
                guideline_version="local-source-review-v1",
                relevant_source_span=patch["patch"],
            )
        )
    outcome = SearchOutcome(
        search_id=search_id,
        case_id=str(envelope.import_job_id),
        assumption_id=claim_id,
        evidence_bundle_id=bundle_id,
        cutoff_time=cutoff,
        cutoff_basis=basis,
        snapshot_sha=source["snapshot_sha"],
        artifact_classes=("COMMIT",),
        search_query_or_path="Declared paths: " + ", ".join(spec["scope_paths"]),
        tool_version=VERSION,
        search_started_utc=datetime.fromisoformat(source["observed_at"]),
        search_completed_utc=envelope.knowledge_as_of,
        retrieval_outcome="COMPLETED_WITH_RESULTS" if artifacts else "NO_EVIDENCE_FOUND",
        returned_count=len(artifacts),
    )
    return EvidenceBundle(
        evidence_bundle_id=bundle_id,
        assumption=assumption,
        evidence=tuple(artifacts),
        relations=tuple(relations),
        search_outcomes=(outcome,),
        cutoff_time=cutoff,
        cutoff_basis=basis,
        snapshot_sha=source["snapshot_sha"],
        rationale=spec["rationale"],
        provenance="Immutable scoped source/review descriptor " + envelope.fingerprint(),
    )
