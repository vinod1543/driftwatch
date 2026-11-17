"""Assessment bridge for finalized human evidence relations."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
import json
from typing import Any, Sequence

from .assessment import AGGREGATION_RULE_VERSION, aggregate_status
from .annotation_ingestion import (
    AnnotationImportResult,
    FinalizedRelation,
)
from .candidate_bridge import CandidateEvidenceBundle
from .domain import (
    AggregateStatus,
    Assumption,
    CutoffBasis,
    EvidenceArtifact,
    EvidenceBundle,
    EvidenceRelation,
    SearchOutcome,
    SourceType,
    TemporalBasis,
    ValidationError,
)
from .integrity import validate_referential_integrity
from .materialization import MaterializationStatus
from .workload import AnnotationWorkload


def _timestamp(value: datetime | None) -> str | None:
    return None if value is None else value.isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class FinalizedAssessmentResult:
    """Traceable output of one assumption assessment."""

    assumption_id: str
    aggregate_status: AggregateStatus
    aggregation_rule_version: str
    evidence_bundle_id: str
    cutoff_basis: CutoffBasis
    cutoff_time: datetime | None
    snapshot_sha: str
    search_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    finalized_task_ids: tuple[str, ...]
    source_annotation_ids: tuple[str, ...]
    resolution_statuses: tuple[str, ...]
    adjudication_ids: tuple[str, ...]
    original_annotations: tuple[EvidenceRelation, ...]
    assessment_bundle: EvidenceBundle

    def to_dict(self) -> dict[str, Any]:
        return {
            "assumption_id": self.assumption_id,
            "aggregate_status": self.aggregate_status.value,
            "aggregation_rule_version": self.aggregation_rule_version,
            "evidence_bundle_id": self.evidence_bundle_id,
            "cutoff_basis": self.cutoff_basis.value,
            "cutoff_time": _timestamp(self.cutoff_time),
            "snapshot_sha": self.snapshot_sha,
            "search_ids": sorted(self.search_ids),
            "evidence_ids": sorted(self.evidence_ids),
            "finalized_task_ids": sorted(self.finalized_task_ids),
            "source_annotation_ids": sorted(self.source_annotation_ids),
            "resolution_statuses": list(self.resolution_statuses),
            "adjudication_ids": sorted(self.adjudication_ids),
            "original_annotations": [
                item.to_dict() for item in self.original_annotations
            ],
            "assessment_bundle": self.assessment_bundle.to_dict(),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))


def _artifact_from_materialized(
    artifact: Any,
    *,
    search_id: str,
) -> EvidenceArtifact:
    if artifact.status is not MaterializationStatus.MATERIALIZED:
        raise ValidationError(
            f"evidence {artifact.evidence_id} is not materially available: "
            f"{artifact.status.value}"
        )
    if artifact.committer_time is None:
        raise ValidationError(
            f"evidence {artifact.evidence_id} has no verifiable event timestamp"
        )
    return EvidenceArtifact(
        evidence_id=artifact.evidence_id,
        search_id=search_id,
        source_type=SourceType.COMMIT,
        source_id=artifact.commit_sha,
        url_or_path=artifact.source_reference,
        revision_sha=artifact.commit_sha,
        created_time=None,
        updated_time=None,
        event_time=artifact.committer_time,
        author_time=None,
        committer_time=artifact.committer_time,
        merged_time=None,
        retrieved_time=None,
        relevant_span="\n".join(artifact.hunk_headers) or None,
        temporal_basis=TemporalBasis.COMMITTER_TIME,
        version_uncertainty=None,
    )


def _validate_inputs(
    import_result: AnnotationImportResult,
    workload: AnnotationWorkload,
    candidate_bundle: CandidateEvidenceBundle,
    assumption: Assumption,
    search_outcome: SearchOutcome,
) -> tuple[dict[str, Any], dict[str, EvidenceRelation], tuple[FinalizedRelation, ...]]:
    if not isinstance(import_result, AnnotationImportResult):
        raise ValidationError("import_result must be an AnnotationImportResult")
    if not isinstance(workload, AnnotationWorkload):
        raise ValidationError("workload must be an AnnotationWorkload")
    if not isinstance(candidate_bundle, CandidateEvidenceBundle):
        raise ValidationError("candidate_bundle must be a CandidateEvidenceBundle")
    if not isinstance(assumption, Assumption):
        raise ValidationError("assumption must be an Assumption")
    if not isinstance(search_outcome, SearchOutcome):
        raise ValidationError("search_outcome must be a SearchOutcome")
    AnnotationWorkload.from_json(workload.to_json())
    CandidateEvidenceBundle.from_json(candidate_bundle.to_json())
    if workload.bundle_id != candidate_bundle.bundle_id:
        raise ValidationError("workload and candidate bundle identifiers do not match")
    if workload.search_id != candidate_bundle.search_id:
        raise ValidationError("workload and candidate bundle search identifiers do not match")
    if assumption.assumption_id not in {
        item.assumption_id for item in candidate_bundle.assumptions
    }:
        raise ValidationError("assumption is not present in the candidate bundle")
    if search_outcome.search_id != candidate_bundle.search_id:
        raise ValidationError("search outcome does not reference the candidate search")
    if search_outcome.evidence_bundle_id != candidate_bundle.bundle_id:
        raise ValidationError("search outcome does not reference the candidate bundle")
    if search_outcome.assumption_id != assumption.assumption_id:
        raise ValidationError("search outcome does not reference the supplied assumption")
    if search_outcome.cutoff_basis is not candidate_bundle.cutoff_basis:
        raise ValidationError("search outcome cutoff basis does not match candidate bundle")
    if search_outcome.cutoff_time != candidate_bundle.cutoff_time:
        raise ValidationError("search outcome cutoff time does not match candidate bundle")
    if search_outcome.snapshot_sha.lower() != candidate_bundle.snapshot_sha.lower():
        raise ValidationError("search outcome snapshot does not match candidate bundle")
    tasks = {
        task.task_id: task
        for task in workload.tasks
        if task.assumption_id == assumption.assumption_id
    }
    annotations = {item.annotation_id: item for item in import_result.annotations}
    finalized = tuple(
        item
        for item in import_result.finalized_relations
        if item.assumption_id == assumption.assumption_id
    )
    if not finalized:
        raise ValidationError(
            f"no finalized human relation exists for assumption {assumption.assumption_id}"
        )
    for item in finalized:
        task = tasks.get(item.task_id)
        if task is None:
            raise ValidationError(
                f"finalized relation references an unknown workload task: {item.task_id}"
            )
        if item.annotation_unit_id != task.task_id or item.evidence_id != task.evidence_id:
            raise ValidationError(
                f"finalized relation does not match workload task: {item.task_id}"
            )
        if item.resolution_status not in {"AGREED", "RESOLVED_BY_ADJUDICATION"}:
            raise ValidationError(
                f"finalized relation has unsupported resolution status: "
                f"{item.resolution_status}"
            )
        if item.resolution_status == "RESOLVED_BY_ADJUDICATION" and not item.adjudication_id:
            raise ValidationError("adjudicated finalized relation requires adjudication_id")
        for annotation_id in item.source_annotation_ids:
            source = annotations.get(annotation_id)
            if source is None:
                raise ValidationError(
                    f"finalized relation references unknown annotation: {annotation_id}"
                )
            if (
                source.annotation_unit_id != task.task_id
                or source.assumption_id != task.assumption_id
                or source.evidence_id != task.evidence_id
            ):
                raise ValidationError(
                    f"source annotation does not match finalized task: {annotation_id}"
                )
    if any(item.task_id not in tasks for item in import_result.finalized_relations):
        raise ValidationError("import result contains finalized relations outside this workload")
    return tasks, annotations, finalized


def assess_finalized_relations(
    import_result: AnnotationImportResult,
    workload: AnnotationWorkload,
    candidate_bundle: CandidateEvidenceBundle,
    assumption: Assumption,
    search_outcome: SearchOutcome,
) -> FinalizedAssessmentResult:
    """Build and assess one validated assumption from finalized human reviews.

    ``assumption`` and ``search_outcome`` are explicit inputs because the
    candidate bundle intentionally does not fabricate case-level assessment
    metadata or retrieval outcomes.
    """

    tasks, annotations, finalized = _validate_inputs(
        import_result, workload, candidate_bundle, assumption, search_outcome
    )
    artifacts_by_id = {
        item.evidence_id: item for item in candidate_bundle.artifacts
    }
    evidence: dict[str, EvidenceArtifact] = {}
    relations: list[EvidenceRelation] = []
    original_annotations: list[EvidenceRelation] = []
    for item in finalized:
        task = tasks[item.task_id]
        materialized = artifacts_by_id.get(task.evidence_id)
        if materialized is None:
            raise ValidationError(f"missing candidate artifact: {task.evidence_id}")
        if task.evidence_id not in evidence:
            evidence[task.evidence_id] = _artifact_from_materialized(
                materialized, search_id=search_outcome.search_id
            )
        source = annotations[item.source_annotation_ids[0]]
        original_annotations.extend(
            annotations[annotation_id] for annotation_id in item.source_annotation_ids
        )
        relations.append(
            replace(
                source,
                relation_label=item.relation_label,
                rationale=item.rationale,
                temporal_eligibility=source.temporal_eligibility,
            )
        )
    original_annotations = list(
        {item.annotation_id: item for item in original_annotations}.values()
    )
    issues = validate_referential_integrity(
        (search_outcome,), tuple(relations), tuple(evidence.values())
    )
    if issues:
        raise ValidationError("referential integrity failed: " + "; ".join(issues))
    bundle = EvidenceBundle(
        evidence_bundle_id=candidate_bundle.bundle_id,
        assumption=assumption,
        evidence=tuple(sorted(evidence.values(), key=lambda item: item.evidence_id)),
        relations=tuple(sorted(relations, key=lambda item: item.annotation_id)),
        search_outcomes=(search_outcome,),
        cutoff_time=candidate_bundle.cutoff_time,
        cutoff_basis=candidate_bundle.cutoff_basis,
        snapshot_sha=candidate_bundle.snapshot_sha,
        rationale="Assessment constructed only from finalized human evidence relations.",
        provenance="candidate-bundle/materialization plus finalized annotation import",
    )
    status = aggregate_status(bundle)
    return FinalizedAssessmentResult(
        assumption_id=assumption.assumption_id,
        aggregate_status=status,
        aggregation_rule_version=AGGREGATION_RULE_VERSION,
        evidence_bundle_id=bundle.evidence_bundle_id,
        cutoff_basis=bundle.cutoff_basis,
        cutoff_time=bundle.cutoff_time,
        snapshot_sha=bundle.snapshot_sha,
        search_ids=(search_outcome.search_id,),
        evidence_ids=tuple(item.evidence_id for item in bundle.evidence),
        finalized_task_ids=tuple(item.task_id for item in finalized),
        source_annotation_ids=tuple(
            annotation_id
            for item in finalized
            for annotation_id in item.source_annotation_ids
        ),
        resolution_statuses=tuple(item.resolution_status for item in finalized),
        adjudication_ids=tuple(
            item.adjudication_id for item in finalized if item.adjudication_id
        ),
        original_annotations=tuple(
            sorted(original_annotations, key=lambda item: item.annotation_id)
        ),
        assessment_bundle=bundle,
    )
