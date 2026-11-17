"""Preparation of unlabeled human-review workloads from candidate bundles."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from .candidate_bridge import (
    CandidateEvidenceBundle,
    CandidateEvidenceRecord,
)
from .discovery import ExtractedAssumption
from .domain import CutoffBasis, TemporalEligibility, ValidationError
from .materialization import MaterializationStatus, MaterializedEvidenceArtifact


ANNOTATION_WORKLOAD_FORMAT_VERSION = "driftwatch-annotation-workload-v1"


def _timestamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be an ISO 8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError(f"{field} must be an ISO 8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ValidationError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _validate_sha(value: str, field: str, length: int) -> None:
    if not isinstance(value, str) or len(value) != length or any(
        character not in "0123456789abcdefABCDEF" for character in value
    ):
        raise ValidationError(f"{field} must be a {length}-character hexadecimal value")


def _stable_id(prefix: str, *parts: str) -> str:
    payload = "\0".join(parts).encode("utf-8")
    return f"{prefix}-{hashlib.sha256(payload).hexdigest()}"


@dataclass(frozen=True)
class AnnotationWorkloadTask:
    """One eligible, materialized assumption-evidence review pair."""

    task_id: str
    assumption_id: str
    assumption_text: str
    evidence_id: str
    snapshot_sha: str
    commit_sha: str
    source_path: str
    source_reference: str
    event_time: datetime
    timestamp_basis: str
    cutoff_time: datetime
    cutoff_basis: str
    patch_content: str
    content_fingerprint: str
    materialization_status: MaterializationStatus
    hunk_headers: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.task_id.strip() or not self.assumption_id.strip():
            raise ValidationError("task_id and assumption_id are required")
        if not self.assumption_text.strip():
            raise ValidationError("assumption_text is required")
        if not self.patch_content:
            raise ValidationError("review tasks require complete patch content")
        if not self.content_fingerprint.strip():
            raise ValidationError("content_fingerprint is required")
        if self.materialization_status is not MaterializationStatus.MATERIALIZED:
            raise ValidationError("review tasks require MATERIALIZED evidence")
        _validate_sha(self.snapshot_sha, "snapshot_sha", 40)
        _validate_sha(self.commit_sha, "commit_sha", 40)
        _validate_sha(self.content_fingerprint, "content_fingerprint", 64)
        if self.timestamp_basis != "COMMITTER_TIME":
            raise ValidationError("timestamp_basis must be COMMITTER_TIME")
        if self.event_time is None or self.cutoff_time is None:
            raise ValidationError("review tasks require event and cutoff timestamps")
        if self.event_time.tzinfo is None or self.cutoff_time.tzinfo is None:
            raise ValidationError("task timestamps must include timezones")
        if self.event_time <= self.cutoff_time:
            raise ValidationError("review task evidence must be after the cutoff")
        actual = hashlib.sha256(self.patch_content.encode("utf-8")).hexdigest()
        if actual.lower() != self.content_fingerprint.lower():
            raise ValidationError("task content fingerprint does not match patch content")

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "assumption_id": self.assumption_id,
            "assumption_text": self.assumption_text,
            "evidence_id": self.evidence_id,
            "snapshot_sha": self.snapshot_sha,
            "commit_sha": self.commit_sha,
            "source_path": self.source_path,
            "source_reference": self.source_reference,
            "event_time": _timestamp(self.event_time),
            "timestamp_basis": self.timestamp_basis,
            "cutoff_time": _timestamp(self.cutoff_time),
            "cutoff_basis": self.cutoff_basis,
            "patch_content": self.patch_content,
            "content_fingerprint": self.content_fingerprint,
            "materialization_status": self.materialization_status.value,
            "hunk_headers": list(self.hunk_headers),
        }


@dataclass(frozen=True)
class WorkloadExclusion:
    """Audit record explaining why a candidate cannot become a review task."""

    candidate_id: str
    evidence_id: str | None
    reason: str
    temporal_eligibility: TemporalEligibility
    materialization_status: MaterializationStatus | None

    def __post_init__(self) -> None:
        if not self.candidate_id.strip() or not self.reason.strip():
            raise ValidationError("exclusion candidate_id and reason are required")

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "evidence_id": self.evidence_id,
            "reason": self.reason,
            "temporal_eligibility": self.temporal_eligibility.value,
            "materialization_status": (
                None
                if self.materialization_status is None
                else self.materialization_status.value
            ),
        }


@dataclass(frozen=True)
class AnnotationWorkload:
    """Versioned, unlabeled review packet."""

    format_version: str
    workload_id: str
    bundle_id: str
    search_id: str
    snapshot_sha: str
    cutoff_basis: str
    cutoff_time: datetime
    tasks: tuple[AnnotationWorkloadTask, ...]
    exclusions: tuple[WorkloadExclusion, ...]
    reviewer_instructions: str

    def __post_init__(self) -> None:
        if self.format_version != ANNOTATION_WORKLOAD_FORMAT_VERSION:
            raise ValidationError("unsupported annotation workload format version")
        if not self.workload_id.strip() or not self.bundle_id.strip() or not self.search_id.strip():
            raise ValidationError("workload identifiers are required")
        _validate_sha(self.snapshot_sha, "snapshot_sha", 40)
        try:
            CutoffBasis(self.cutoff_basis)
        except (TypeError, ValueError) as exc:
            raise ValidationError("cutoff_basis has an unsupported value") from exc
        if self.cutoff_time.tzinfo is None:
            raise ValidationError("cutoff_time must include a timezone")
        if not self.reviewer_instructions.strip():
            raise ValidationError("reviewer_instructions are required")
        task_ids = [task.task_id for task in self.tasks]
        if len(task_ids) != len(set(task_ids)):
            raise ValidationError("duplicate task identifiers")
        if any(task.snapshot_sha.lower() != self.snapshot_sha.lower() for task in self.tasks):
            raise ValidationError("task snapshot does not match workload snapshot")
        if any(task.cutoff_time != self.cutoff_time for task in self.tasks):
            raise ValidationError("task cutoff does not match workload cutoff")
        if any(task.cutoff_basis != self.cutoff_basis for task in self.tasks):
            raise ValidationError("task cutoff basis does not match workload cutoff basis")

    def to_dict(self) -> dict[str, Any]:
        return {
            "format_version": self.format_version,
            "workload_id": self.workload_id,
            "bundle_id": self.bundle_id,
            "search_id": self.search_id,
            "snapshot_sha": self.snapshot_sha,
            "cutoff_basis": self.cutoff_basis,
            "cutoff_time": _timestamp(self.cutoff_time),
            "reviewer_instructions": self.reviewer_instructions,
            "tasks": [task.to_dict() for task in self.tasks],
            "exclusions": [item.to_dict() for item in self.exclusions],
        }

    def to_json(self) -> str:
        return _canonical_json(self.to_dict())

    def write_json(self, output_path: str | Path) -> None:
        path = Path(output_path).expanduser()
        parts = {part.lower() for part in path.parts}
        if "data" in parts and "pilot" in parts:
            raise ValidationError("annotation workload output must not be under data/pilot")
        if path.name.lower() == "m0_decision_record.md":
            raise ValidationError("annotation workload output must not overwrite M0_DECISION_RECORD.md")
        path.write_text(self.to_json() + "\n", encoding="utf-8")

    @classmethod
    def read_json(cls, input_path: str | Path) -> "AnnotationWorkload":
        try:
            return cls.from_json(Path(input_path).read_text(encoding="utf-8"))
        except OSError as exc:
            raise ValidationError(f"could not read annotation workload: {exc}") from exc

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "AnnotationWorkload":
        if not isinstance(value, Mapping):
            raise ValidationError("annotation workload must be an object")
        if value.get("format_version") != ANNOTATION_WORKLOAD_FORMAT_VERSION:
            raise ValidationError("unsupported annotation workload format version")
        try:
            tasks = tuple(_task_from_dict(item) for item in value["tasks"])
            exclusions = tuple(_exclusion_from_dict(item) for item in value["exclusions"])
            return cls(
                format_version=value["format_version"],
                workload_id=value["workload_id"],
                bundle_id=value["bundle_id"],
                search_id=value["search_id"],
                snapshot_sha=value["snapshot_sha"],
                cutoff_basis=CutoffBasis(value["cutoff_basis"]).value,
                cutoff_time=_parse_timestamp(value["cutoff_time"], "cutoff_time"),
                tasks=tasks,
                exclusions=exclusions,
                reviewer_instructions=value["reviewer_instructions"],
            )
        except KeyError as exc:
            raise ValidationError(f"annotation workload is missing field {exc.args[0]!r}") from exc

    @classmethod
    def from_json(cls, value: str) -> "AnnotationWorkload":
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValidationError("annotation workload JSON is malformed") from exc
        return cls.from_dict(parsed)


def _task_from_dict(value: Any) -> AnnotationWorkloadTask:
    if not isinstance(value, Mapping):
        raise ValidationError("workload task must be an object")
    try:
        return AnnotationWorkloadTask(
            task_id=value["task_id"],
            assumption_id=value["assumption_id"],
            assumption_text=value["assumption_text"],
            evidence_id=value["evidence_id"],
            snapshot_sha=value["snapshot_sha"],
            commit_sha=value["commit_sha"],
            source_path=value["source_path"],
            source_reference=value["source_reference"],
            event_time=_parse_timestamp(value["event_time"], "task.event_time"),
            timestamp_basis=value["timestamp_basis"],
            cutoff_time=_parse_timestamp(value["cutoff_time"], "task.cutoff_time"),
            cutoff_basis=value["cutoff_basis"],
            patch_content=value["patch_content"],
            content_fingerprint=value["content_fingerprint"],
            materialization_status=MaterializationStatus(value["materialization_status"]),
            hunk_headers=tuple(value["hunk_headers"]),
        )
    except KeyError as exc:
        raise ValidationError(f"workload task is missing field {exc.args[0]!r}") from exc


def _exclusion_from_dict(value: Any) -> WorkloadExclusion:
    if not isinstance(value, Mapping):
        raise ValidationError("workload exclusion must be an object")
    try:
        return WorkloadExclusion(
            candidate_id=value["candidate_id"],
            evidence_id=value["evidence_id"],
            reason=value["reason"],
            temporal_eligibility=TemporalEligibility(value["temporal_eligibility"]),
            materialization_status=(
                None
                if value["materialization_status"] is None
                else MaterializationStatus(value["materialization_status"])
            ),
        )
    except KeyError as exc:
        raise ValidationError(f"workload exclusion is missing field {exc.args[0]!r}") from exc


def _validate_bundle(bundle: CandidateEvidenceBundle) -> CandidateEvidenceBundle:
    if not isinstance(bundle, CandidateEvidenceBundle):
        raise ValidationError("candidate bundle must be a CandidateEvidenceBundle")
    return CandidateEvidenceBundle.from_dict(bundle.to_dict())


def _artifact_integrity(artifact: MaterializedEvidenceArtifact) -> None:
    if artifact.patch_content is not None:
        actual = hashlib.sha256(artifact.patch_content.encode("utf-8")).hexdigest()
        if artifact.content_fingerprint != actual:
            raise ValidationError(f"artifact fingerprint mismatch for {artifact.evidence_id}")


def prepare_annotation_workload(
    bundle: CandidateEvidenceBundle,
) -> AnnotationWorkload:
    """Prepare eligible, fully materialized assumption-evidence review tasks."""

    bundle = _validate_bundle(bundle)
    assumptions = {item.assumption_id: item for item in bundle.assumptions}
    candidates = {item.commit_sha: item for item in bundle.candidates}
    artifacts = {item.evidence_id: item for item in bundle.artifacts}
    tasks: list[AnnotationWorkloadTask] = []
    exclusions: list[WorkloadExclusion] = []

    for candidate in bundle.candidates:
        if candidate.temporal_eligibility is not TemporalEligibility.ELIGIBLE:
            exclusions.append(
                WorkloadExclusion(
                    candidate_id=candidate.candidate_id,
                    evidence_id=None,
                    reason=candidate.exclusion_reason or "candidate is not temporally eligible",
                    temporal_eligibility=candidate.temporal_eligibility,
                    materialization_status=None,
                )
            )
            continue
        candidate_artifacts = [
            artifacts[evidence_id]
            for evidence_id in candidate.evidence_ids
            if evidence_id in artifacts
        ]
        if not candidate_artifacts:
            exclusions.append(
                WorkloadExclusion(
                    candidate_id=candidate.candidate_id,
                    evidence_id=None,
                    reason="eligible candidate has no materialized evidence artifact",
                    temporal_eligibility=candidate.temporal_eligibility,
                    materialization_status=None,
                )
            )
        for artifact in candidate_artifacts:
            _artifact_integrity(artifact)
            if artifact.status is not MaterializationStatus.MATERIALIZED:
                exclusions.append(
                    WorkloadExclusion(
                        candidate_id=candidate.candidate_id,
                        evidence_id=artifact.evidence_id,
                        reason=artifact.failure_or_exclusion_reason
                        or "artifact is not fully materialized",
                        temporal_eligibility=candidate.temporal_eligibility,
                        materialization_status=artifact.status,
                    )
                )
                continue
            if candidate.commit_time is None or candidate.commit_time <= bundle.cutoff_time:
                exclusions.append(
                    WorkloadExclusion(
                        candidate_id=candidate.candidate_id,
                        evidence_id=artifact.evidence_id,
                        reason="candidate timestamp does not establish post-cutoff eligibility",
                        temporal_eligibility=TemporalEligibility.TEMPORALLY_UNCERTAIN,
                        materialization_status=artifact.status,
                    )
                )
                continue
            if artifact.commit_sha != candidate.commit_sha:
                raise ValidationError("artifact commit does not match candidate commit")
            for assumption_id in candidate.assumption_ids:
                assumption = assumptions.get(assumption_id)
                if assumption is None:
                    raise ValidationError(f"candidate references missing assumption {assumption_id!r}")
                task_id = _stable_id(
                    "annotation-task",
                    ANNOTATION_WORKLOAD_FORMAT_VERSION,
                    bundle.bundle_id,
                    assumption_id,
                    artifact.evidence_id,
                )
                tasks.append(
                    AnnotationWorkloadTask(
                        task_id=task_id,
                        assumption_id=assumption.assumption_id,
                        assumption_text=assumption.text,
                        evidence_id=artifact.evidence_id,
                        snapshot_sha=bundle.snapshot_sha,
                        commit_sha=artifact.commit_sha,
                        source_path=artifact.relative_path,
                        source_reference=artifact.source_reference,
                        event_time=artifact.committer_time,
                        timestamp_basis=artifact.timestamp_basis,
                        cutoff_time=bundle.cutoff_time,
                        cutoff_basis=bundle.cutoff_basis.value,
                        patch_content=artifact.patch_content,
                        content_fingerprint=artifact.content_fingerprint,
                        materialization_status=artifact.status,
                        hunk_headers=artifact.hunk_headers,
                    )
                )
    tasks.sort(key=lambda item: item.task_id)
    exclusions.sort(key=lambda item: (item.candidate_id, item.evidence_id or "", item.reason))
    workload_id = _stable_id(
        "annotation-workload",
        ANNOTATION_WORKLOAD_FORMAT_VERSION,
        bundle.bundle_id,
    )
    return AnnotationWorkload(
        format_version=ANNOTATION_WORKLOAD_FORMAT_VERSION,
        workload_id=workload_id,
        bundle_id=bundle.bundle_id,
        search_id=bundle.search_id,
        snapshot_sha=bundle.snapshot_sha,
        cutoff_basis=bundle.cutoff_basis.value,
        cutoff_time=bundle.cutoff_time,
        tasks=tuple(tasks),
        exclusions=tuple(exclusions),
        reviewer_instructions=(
            "Review each task independently using the frozen annotation guidelines. "
            "This packet contains no annotation labels or annotator assignments. "
            "Record human relation annotations only through the approved workflow."
        ),
    )


def prepare_annotation_workload_from_json(bundle_json: str) -> AnnotationWorkload:
    """Validate a candidate-bundle JSON document and prepare its workload."""

    return prepare_annotation_workload(CandidateEvidenceBundle.from_json(bundle_json))
