"""Deterministic row adapters for the approved search and annotation CSVs."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from .csv_contracts import CsvContractError, get_template_contract, validate_row
from .domain import (
    Assumption,
    AssumptionAtomicity,
    AssumptionCheckability,
    AssumptionClassification,
    EvidenceArtifact,
    EvidenceRelation,
    SearchOutcome,
    SourceType,
    TemporalBasis,
    ValidationError,
)


SEARCH_TEMPLATE = "evidence_search_outcome_template.csv"
ANNOTATION_TEMPLATE = "evidence_annotation_template.csv"
ASSUMPTION_TEMPLATE = "assumption_screening_template.csv"
PROVENANCE_TEMPLATE = "evidence_provenance_template.csv"


def _timestamp_to_csv(value: datetime | None) -> str:
    if value is None:
        return ""
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_timestamp(value: str, field: str) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise CsvContractError(f"{field} must be ISO 8601") from exc
    if parsed.tzinfo is None:
        raise CsvContractError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def _required(row: Mapping[str, str], field: str) -> str:
    value = row[field]
    if not value.strip():
        raise CsvContractError(f"{field} is required and cannot be blank")
    return value


def _artifact_classes(value: str) -> tuple[SourceType, ...]:
    parts = value.split(";")
    if not value or any(not part or part != part.strip() for part in parts):
        raise CsvContractError("artifact_classes must be semicolon-separated values")
    try:
        return tuple(SourceType(part) for part in parts)
    except ValueError as exc:
        raise CsvContractError("artifact_classes contains an unsupported value") from exc


def _domain_error(exc: ValidationError) -> CsvContractError:
    return CsvContractError(str(exc))


def _optional(row: Mapping[str, str], field: str) -> str | None:
    return row[field] or None


def _assumption_enum(value: str, enum_type: type) -> Any:
    return enum_type(value)


def assumption_from_row(row: Mapping[str, str]) -> Assumption:
    try:
        validate_row(ASSUMPTION_TEMPLATE, row)
        return Assumption(
            case_id=_required(row, "case_id"),
            repository_id=_required(row, "repository_id"),
            adr_id=_required(row, "adr_id"),
            assumption_id=_required(row, "assumption_id"),
            original_adr_span=_required(row, "original_adr_span"),
            normalized_assumption=_required(row, "normalized_assumption"),
            explicit_or_inferred=_assumption_enum(
                _required(row, "explicit_or_inferred"), AssumptionClassification
            ),
            atomicity=_assumption_enum(_required(row, "atomicity"), AssumptionAtomicity),
            checkability=_assumption_enum(
                _required(row, "checkability"), AssumptionCheckability
            ),
            reviewer_id=_required(row, "reviewer_id"),
            guideline_version=_required(row, "guideline_version"),
            observable_implication=_optional(row, "observable_implication"),
            plausible_evidence_source=_optional(row, "plausible_evidence_source"),
            screening_reason=_optional(row, "screening_reason"),
        )
    except KeyError as exc:
        raise CsvContractError(f"missing required CSV column: {exc.args[0]}") from exc
    except (TypeError, ValueError) as exc:
        raise _domain_error(exc) from exc


def evidence_artifact_from_row(row: Mapping[str, str]) -> EvidenceArtifact:
    try:
        validate_row(PROVENANCE_TEMPLATE, row)
        return EvidenceArtifact(
            evidence_id=_required(row, "evidence_id"),
            search_id=_required(row, "search_id"),
            source_type=SourceType(_required(row, "source_type")),
            source_id=_optional(row, "source_id"),
            url_or_path=_required(row, "url_or_path"),
            revision_sha=_optional(row, "revision_sha"),
            created_time=_parse_timestamp(row["created_time"], "created_time"),
            updated_time=_parse_timestamp(row["updated_time"], "updated_time"),
            event_time=_parse_timestamp(row["event_time"], "event_time"),
            author_time=_parse_timestamp(row["author_time"], "author_time"),
            committer_time=_parse_timestamp(row["committer_time"], "committer_time"),
            merged_time=_parse_timestamp(row["merged_time"], "merged_time"),
            retrieved_time=_parse_timestamp(row["retrieved_time"], "retrieved_time"),
            relevant_span=_optional(row, "relevant_span"),
            temporal_basis=TemporalBasis(_required(row, "temporal_basis")),
            version_uncertainty=_optional(row, "version_uncertainty"),
        )
    except KeyError as exc:
        raise CsvContractError(f"missing required CSV column: {exc.args[0]}") from exc
    except (TypeError, ValueError) as exc:
        raise _domain_error(exc) from exc


def search_outcome_from_row(row: Mapping[str, str]) -> SearchOutcome:
    try:
        validate_row(SEARCH_TEMPLATE, row)
        data: dict[str, Any] = {
            "search_id": _required(row, "search_id"),
            "case_id": _required(row, "case_id"),
            "assumption_id": _required(row, "assumption_id"),
            "evidence_bundle_id": _required(row, "evidence_bundle_id"),
            "cutoff_time": _parse_timestamp(row["cutoff_time"], "cutoff_time"),
            "cutoff_basis": _required(row, "cutoff_basis"),
            "snapshot_sha": _required(row, "snapshot_sha"),
            "artifact_classes": _artifact_classes(_required(row, "artifact_classes")),
            "search_query_or_path": _required(row, "search_query_or_path"),
            "tool_version": _required(row, "tool_version"),
            "search_started_utc": _parse_timestamp(
                row["search_started_utc"], "search_started_utc"
            ),
            "search_completed_utc": _parse_timestamp(
                row["search_completed_utc"], "search_completed_utc"
            ),
            "retrieval_outcome": _required(row, "retrieval_outcome"),
            "returned_count": (
                None
                if not row["returned_count"]
                else int(row["returned_count"])
            ),
            "failure_or_exclusion_reason": row["failure_or_exclusion_reason"] or None,
        }
        return SearchOutcome(**data)
    except KeyError as exc:
        raise CsvContractError(f"missing required CSV column: {exc.args[0]}") from exc
    except ValueError as exc:
        raise CsvContractError("returned_count must be a nonnegative integer") from exc
    except ValidationError as exc:
        raise _domain_error(exc) from exc


def search_outcome_to_row(record: SearchOutcome) -> dict[str, str]:
    contract = get_template_contract(SEARCH_TEMPLATE)
    row = {
        "search_id": record.search_id,
        "case_id": record.case_id,
        "assumption_id": record.assumption_id,
        "evidence_bundle_id": record.evidence_bundle_id,
        "cutoff_time": _timestamp_to_csv(record.cutoff_time),
        "cutoff_basis": record.cutoff_basis.value,
        "snapshot_sha": record.snapshot_sha,
        "artifact_classes": ";".join(item.value for item in record.artifact_classes),
        "search_query_or_path": record.search_query_or_path,
        "tool_version": record.tool_version,
        "search_started_utc": _timestamp_to_csv(record.search_started_utc),
        "search_completed_utc": _timestamp_to_csv(record.search_completed_utc),
        "retrieval_outcome": record.retrieval_outcome.value,
        "returned_count": "" if record.returned_count is None else str(record.returned_count),
        "failure_or_exclusion_reason": record.failure_or_exclusion_reason or "",
    }
    if tuple(row) != contract.headers:
        raise CsvContractError("search outcome adapter produced an invalid header order")
    return row


def evidence_relation_from_row(row: Mapping[str, str]) -> EvidenceRelation:
    try:
        validate_row(ANNOTATION_TEMPLATE, row)
        data = {
            "annotation_id": _required(row, "annotation_id"),
            "annotation_unit_id": _required(row, "annotation_unit_id"),
            "case_id": _required(row, "case_id"),
            "assumption_id": _required(row, "assumption_id"),
            "evidence_id": _required(row, "evidence_id"),
            "search_id": _required(row, "search_id"),
            "evidence_bundle_id": _required(row, "evidence_bundle_id"),
            "temporal_eligibility": _required(row, "temporal_eligibility"),
            "relevant_source_span": row["relevant_source_span"] or None,
            "relation_label": _required(row, "relation_label"),
            "rationale": _required(row, "rationale"),
            "annotator_id": _required(row, "annotator_id"),
            "guideline_version": _required(row, "guideline_version"),
        }
        return EvidenceRelation(**data)
    except KeyError as exc:
        raise CsvContractError(f"missing required CSV column: {exc.args[0]}") from exc
    except ValidationError as exc:
        raise _domain_error(exc) from exc


def evidence_relation_to_row(record: EvidenceRelation) -> dict[str, str]:
    contract = get_template_contract(ANNOTATION_TEMPLATE)
    row = {
        "annotation_id": record.annotation_id,
        "annotation_unit_id": record.annotation_unit_id,
        "case_id": record.case_id,
        "assumption_id": record.assumption_id,
        "evidence_id": record.evidence_id,
        "search_id": record.search_id,
        "evidence_bundle_id": record.evidence_bundle_id,
        "temporal_eligibility": record.temporal_eligibility.value,
        "relevant_source_span": record.relevant_source_span or "",
        "relation_label": record.relation_label.value,
        "rationale": record.rationale,
        "annotator_id": record.annotator_id,
        "guideline_version": record.guideline_version,
    }
    if tuple(row) != contract.headers:
        raise CsvContractError("annotation adapter produced an invalid header order")
    return row
