"""Import, compare, and adjudicate completed human relation annotations."""

from __future__ import annotations

from csv import DictReader
from dataclasses import dataclass
from enum import Enum
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from .csv_adapters import evidence_relation_from_row
from .csv_contracts import CsvContractError, validate_header, validate_row
from .domain import EvidenceRelation, EvidenceRelationLabel, ValidationError
from .workload import AnnotationWorkload


ANNOTATION_IMPORT_FORMAT_VERSION = "driftwatch-annotation-import-v1"
ADJUDICATION_TEMPLATE = "adjudication_template.csv"
ANNOTATION_TEMPLATE = "evidence_annotation_template.csv"


class ComparisonState(str, Enum):
    AGREED = "AGREED"
    DISAGREEMENT = "DISAGREEMENT"
    MISSING_REVIEW = "MISSING_REVIEW"
    UNRESOLVED = "UNRESOLVED"


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


@dataclass(frozen=True)
class ImportedAnnotationFile:
    source_name: str
    content_fingerprint: str
    guideline_versions: tuple[str, ...]
    annotations: tuple[EvidenceRelation, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_name": self.source_name,
            "content_fingerprint": self.content_fingerprint,
            "guideline_versions": list(self.guideline_versions),
            "annotations": [item.to_dict() for item in self.annotations],
        }


@dataclass(frozen=True)
class AnnotationComparison:
    task_id: str
    annotation_unit_id: str
    annotation_ids: tuple[str, ...]
    state: ComparisonState
    labels: tuple[str, ...]
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "annotation_unit_id": self.annotation_unit_id,
            "annotation_ids": list(self.annotation_ids),
            "state": self.state.value,
            "labels": list(self.labels),
            "reason": self.reason,
        }


@dataclass(frozen=True)
class FinalizedRelation:
    """A relation eligible for later assessment after explicit resolution."""

    task_id: str
    annotation_unit_id: str
    evidence_id: str
    assumption_id: str
    relation_label: EvidenceRelationLabel
    resolution_status: str
    source_annotation_ids: tuple[str, ...]
    adjudication_id: str | None
    rationale: str

    def __post_init__(self) -> None:
        if not self.task_id.strip() or not self.annotation_unit_id.strip():
            raise ValidationError("finalized relation task identifiers are required")
        if not self.source_annotation_ids:
            raise ValidationError("finalized relation requires source annotations")
        if not self.rationale.strip():
            raise ValidationError("finalized relation rationale is required")

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "annotation_unit_id": self.annotation_unit_id,
            "evidence_id": self.evidence_id,
            "assumption_id": self.assumption_id,
            "relation_label": self.relation_label.value,
            "resolution_status": self.resolution_status,
            "source_annotation_ids": list(self.source_annotation_ids),
            "adjudication_id": self.adjudication_id,
            "rationale": self.rationale,
        }


@dataclass(frozen=True)
class AnnotationImportResult:
    format_version: str
    workload_id: str
    bundle_id: str
    imported_files: tuple[ImportedAnnotationFile, ...]
    annotations: tuple[EvidenceRelation, ...]
    comparisons: tuple[AnnotationComparison, ...]
    adjudication_queue: tuple[str, ...]
    finalized_relations: tuple[FinalizedRelation, ...]
    validation_errors: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.format_version != ANNOTATION_IMPORT_FORMAT_VERSION:
            raise ValidationError("unsupported annotation import format version")
        ids = [item.annotation_id for item in self.annotations]
        if len(ids) != len(set(ids)):
            raise ValidationError("duplicate annotation identifiers")
        if tuple(sorted(self.adjudication_queue)) != self.adjudication_queue:
            raise ValidationError("adjudication queue must be sorted")

    def to_dict(self) -> dict[str, Any]:
        return {
            "format_version": self.format_version,
            "workload_id": self.workload_id,
            "bundle_id": self.bundle_id,
            "imported_files": [item.to_dict() for item in self.imported_files],
            "annotations": [item.to_dict() for item in self.annotations],
            "comparisons": [item.to_dict() for item in self.comparisons],
            "adjudication_queue": list(self.adjudication_queue),
            "finalized_relations": [item.to_dict() for item in self.finalized_relations],
            "validation_errors": list(self.validation_errors),
        }

    def to_json(self) -> str:
        return _canonical(self.to_dict())

    @classmethod
    def from_json(cls, value: str) -> "AnnotationImportResult":
        try:
            data = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValidationError("annotation import JSON is malformed") from exc
        if data.get("format_version") != ANNOTATION_IMPORT_FORMAT_VERSION:
            raise ValidationError("unsupported annotation import format version")
        annotations = tuple(_relation_from_dict(item) for item in data["annotations"])
        comparisons = tuple(
            AnnotationComparison(
                task_id=item["task_id"],
                annotation_unit_id=item["annotation_unit_id"],
                annotation_ids=tuple(item["annotation_ids"]),
                state=ComparisonState(item["state"]),
                labels=tuple(item["labels"]),
                reason=item["reason"],
            )
            for item in data["comparisons"]
        )
        finalized = tuple(
            FinalizedRelation(
                task_id=item["task_id"],
                annotation_unit_id=item["annotation_unit_id"],
                evidence_id=item["evidence_id"],
                assumption_id=item["assumption_id"],
                relation_label=EvidenceRelationLabel(item["relation_label"]),
                resolution_status=item["resolution_status"],
                source_annotation_ids=tuple(item["source_annotation_ids"]),
                adjudication_id=item["adjudication_id"],
                rationale=item["rationale"],
            )
            for item in data["finalized_relations"]
        )
        files = tuple(
            ImportedAnnotationFile(
                source_name=item["source_name"],
                content_fingerprint=item["content_fingerprint"],
                guideline_versions=tuple(item["guideline_versions"]),
                annotations=tuple(_relation_from_dict(row) for row in item["annotations"]),
            )
            for item in data["imported_files"]
        )
        return cls(
            format_version=data["format_version"],
            workload_id=data["workload_id"],
            bundle_id=data["bundle_id"],
            imported_files=files,
            annotations=annotations,
            comparisons=comparisons,
            adjudication_queue=tuple(data["adjudication_queue"]),
            finalized_relations=finalized,
            validation_errors=tuple(data.get("validation_errors", ())),
        )


def _relation_from_dict(value: Mapping[str, Any]) -> EvidenceRelation:
    try:
        return EvidenceRelation.from_dict(value)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValidationError("invalid serialized evidence relation") from exc


def _read_annotation_file(path: str | Path) -> ImportedAnnotationFile:
    source = Path(path)
    try:
        raw = source.read_bytes()
    except OSError as exc:
        raise CsvContractError(f"could not read annotation file {source}: {exc}") from exc
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CsvContractError(f"annotation file is not UTF-8: {source}") from exc
    rows = list(DictReader(text.splitlines()))
    if not rows:
        raise CsvContractError(f"annotation file has no data rows: {source}")
    fieldnames = tuple(rows[0].keys()) if rows[0].keys() else ()
    validate_header(ANNOTATION_TEMPLATE, fieldnames)
    annotations: list[EvidenceRelation] = []
    seen_ids: set[str] = set()
    for index, row in enumerate(rows, start=2):
        if None in row:
            raise CsvContractError(f"{source}:{index}: unexpected extra CSV fields")
        validate_row(ANNOTATION_TEMPLATE, row)
        relation = evidence_relation_from_row(row)
        if relation.annotation_id in seen_ids:
            raise ValidationError(f"duplicate annotation_id in {source}: {relation.annotation_id}")
        seen_ids.add(relation.annotation_id)
        annotations.append(relation)
    versions = tuple(sorted({item.guideline_version for item in annotations}))
    return ImportedAnnotationFile(
        source_name=source.name,
        content_fingerprint=_sha256_bytes(raw),
        guideline_versions=versions,
        annotations=tuple(annotations),
    )


def _workload_maps(workload: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    tasks = {task.task_id: task for task in workload.tasks}
    by_pair = {(task.assumption_id, task.evidence_id): task for task in workload.tasks}
    return tasks, by_pair


def import_annotation_submissions(
    workload: AnnotationWorkload,
    submission_paths: Sequence[str | Path],
) -> AnnotationImportResult:
    """Import separate completed annotation files against a workload."""

    from .workload import AnnotationWorkload

    if not isinstance(workload, AnnotationWorkload):
        raise ValidationError("workload must be an AnnotationWorkload")
    if not submission_paths:
        raise ValidationError("at least one annotation submission is required")
    validated_workload = AnnotationWorkload.from_json(workload.to_json())
    tasks, pairs = _workload_maps(validated_workload)
    imported = tuple(_read_annotation_file(path) for path in submission_paths)
    all_annotations = tuple(item for file in imported for item in file.annotations)
    seen_reviewer_tasks: set[tuple[str, str]] = set()
    for relation in all_annotations:
        task = tasks.get(relation.annotation_unit_id)
        if task is None:
            task = pairs.get((relation.assumption_id, relation.evidence_id))
        if task is None or task.task_id != relation.annotation_unit_id:
            raise ValidationError(
                f"annotation {relation.annotation_id} does not reference a workload task"
            )
        if relation.assumption_id != task.assumption_id or relation.evidence_id != task.evidence_id:
            raise ValidationError(f"annotation {relation.annotation_id} does not match its task")
        if relation.search_id != validated_workload.search_id:
            raise ValidationError(f"annotation {relation.annotation_id} has inconsistent search_id")
        if relation.evidence_bundle_id != validated_workload.bundle_id:
            raise ValidationError(f"annotation {relation.annotation_id} has inconsistent bundle_id")
        if relation.temporal_eligibility.value != "ELIGIBLE":
            raise ValidationError(f"annotation {relation.annotation_id} is not temporally eligible")
        reviewer_task = (relation.annotator_id, relation.annotation_unit_id)
        if reviewer_task in seen_reviewer_tasks:
            raise ValidationError(
                f"duplicate reviewer/task submission: {relation.annotator_id}/{relation.annotation_unit_id}"
            )
        seen_reviewer_tasks.add(reviewer_task)
    by_task: dict[str, list[EvidenceRelation]] = {task_id: [] for task_id in tasks}
    for relation in all_annotations:
        by_task[relation.annotation_unit_id].append(relation)
    comparisons: list[AnnotationComparison] = []
    queue: list[str] = []
    for task_id, task_annotations in by_task.items():
        labels = tuple(sorted({item.relation_label.value for item in task_annotations}))
        annotation_ids = tuple(sorted(item.annotation_id for item in task_annotations))
        if not task_annotations:
            state = ComparisonState.MISSING_REVIEW
            reason = "no completed annotation was imported for this task"
            queue.append(task_id)
        elif len(task_annotations) == 1:
            state = ComparisonState.MISSING_REVIEW
            reason = "only one independent review is available"
            queue.append(task_id)
        elif len(labels) == 1:
            state = ComparisonState.AGREED
            reason = "available independent reviews have the same relation label"
        else:
            state = ComparisonState.DISAGREEMENT
            reason = "independent relation labels differ; adjudication is required"
            queue.append(task_id)
        comparisons.append(
            AnnotationComparison(
                task_id=task_id,
                annotation_unit_id=task_id,
                annotation_ids=annotation_ids,
                state=state,
                labels=labels,
                reason=reason,
            )
        )
    return AnnotationImportResult(
        format_version=ANNOTATION_IMPORT_FORMAT_VERSION,
        workload_id=validated_workload.workload_id,
        bundle_id=validated_workload.bundle_id,
        imported_files=imported,
        annotations=tuple(sorted(all_annotations, key=lambda item: item.annotation_id)),
        comparisons=tuple(sorted(comparisons, key=lambda item: item.task_id)),
        adjudication_queue=tuple(sorted(queue)),
        finalized_relations=tuple(),
    )


def _read_adjudication_file(path: str | Path) -> tuple[dict[str, str], ...]:
    source = Path(path)
    try:
        text = source.read_text(encoding="utf-8")
    except OSError as exc:
        raise CsvContractError(f"could not read adjudication file {source}: {exc}") from exc
    rows = list(DictReader(text.splitlines()))
    if not rows:
        raise CsvContractError(f"adjudication file has no data rows: {source}")
    validate_header(ADJUDICATION_TEMPLATE, tuple(rows[0].keys()))
    for index, row in enumerate(rows, start=2):
        if None in row:
            raise CsvContractError(f"{source}:{index}: unexpected extra CSV fields")
        validate_row(ADJUDICATION_TEMPLATE, row)
    return tuple(rows)


def apply_adjudication_records(
    result: AnnotationImportResult,
    adjudication_path: str | Path,
) -> AnnotationImportResult:
    """Validate explicit adjudication records and resolve only supported states."""

    rows = _read_adjudication_file(adjudication_path)
    by_annotation = {item.annotation_id: item for item in result.annotations}
    comparisons = {item.task_id: item for item in result.comparisons}
    finalized: dict[str, FinalizedRelation] = {
        item.task_id: item for item in result.finalized_relations
    }
    seen_ids: set[str] = set()
    for row in rows:
        adjudication_id = row["adjudication_id"]
        if adjudication_id in seen_ids:
            raise ValidationError(f"duplicate adjudication_id: {adjudication_id}")
        seen_ids.add(adjudication_id)
        task_id = row["annotation_unit_id"]
        comparison = comparisons.get(task_id)
        if comparison is None:
            raise ValidationError(f"adjudication references unknown task: {task_id}")
        if row["annotation_unit_type"] != "EVIDENCE_PAIR":
            raise ValidationError("only EVIDENCE_PAIR adjudications can enter this result")
        record_ids = tuple(
            value for value in (row["independent_record_a_id"], row["independent_record_b_id"])
            if value
        )
        if any(record_id not in by_annotation for record_id in record_ids):
            raise ValidationError(f"adjudication {adjudication_id} references an unknown annotation")
        if row["adjudication_status"] == "AGREED":
            if comparison.state is not ComparisonState.AGREED:
                raise ValidationError("AGREED adjudication requires matching independent labels")
            if not row["resolved_relation_label"] or row["resolved_aggregate_status"]:
                raise ValidationError("AGREED pair requires exactly one resolved relation label")
        elif row["adjudication_status"] == "RESOLVED_BY_ADJUDICATION":
            if comparison.state is not ComparisonState.DISAGREEMENT:
                raise ValidationError("resolved adjudication requires a disagreement")
            if not row["adjudicator_id"] or not row["resolved_relation_label"]:
                raise ValidationError("resolved adjudication requires adjudicator and relation label")
            if not row["adjudication_rationale"]:
                raise ValidationError("resolved adjudication requires rationale")
        elif row["adjudication_status"] == "UNRESOLVED":
            if row["resolved_relation_label"] or row["resolved_aggregate_status"]:
                raise ValidationError("UNRESOLVED adjudication cannot contain a resolved label")
        else:
            continue
        source = by_annotation[record_ids[0]]
        label = EvidenceRelationLabel(row["resolved_relation_label"])
        finalized[task_id] = FinalizedRelation(
            task_id=task_id,
            annotation_unit_id=task_id,
            evidence_id=source.evidence_id,
            assumption_id=source.assumption_id,
            relation_label=label,
            resolution_status=row["adjudication_status"],
            source_annotation_ids=record_ids,
            adjudication_id=adjudication_id,
            rationale=row["adjudication_rationale"] or comparison.reason,
        )
    remaining = tuple(task_id for task_id in result.adjudication_queue if task_id not in finalized)
    return AnnotationImportResult(
        format_version=result.format_version,
        workload_id=result.workload_id,
        bundle_id=result.bundle_id,
        imported_files=result.imported_files,
        annotations=result.annotations,
        comparisons=result.comparisons,
        adjudication_queue=tuple(sorted(remaining)),
        finalized_relations=tuple(sorted(finalized.values(), key=lambda item: item.task_id)),
        validation_errors=result.validation_errors,
    )
