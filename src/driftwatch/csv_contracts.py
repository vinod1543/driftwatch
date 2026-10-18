"""Deterministic validation for the approved pilot CSV templates.

This module validates headers and scalar controlled values. It does not
deserialize rows into domain objects or choose an encoding for composite
bundle records.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

from .domain import (
    AggregateStatus,
    AssumptionAtomicity,
    AssumptionCheckability,
    AssumptionClassification,
    EvidenceRelationLabel,
    RetrievalOutcome,
    SourceType,
    TemporalBasis,
    TemporalEligibility,
)


class CsvContractError(ValueError):
    """Raised when a CSV header or row violates the approved contract."""


@dataclass(frozen=True)
class TemplateContract:
    name: str
    headers: tuple[str, ...]
    optional_fields: frozenset[str]
    controlled_fields: Mapping[str, frozenset[str]]


def _values(enum_type: type) -> frozenset[str]:
    return frozenset(item.value for item in enum_type)


TEMPLATE_CONTRACTS: Mapping[str, TemplateContract] = {
    "assumption_screening_template.csv": TemplateContract(
        name="assumption_screening_template.csv",
        headers=(
            "case_id",
            "repository_id",
            "adr_id",
            "assumption_id",
            "original_adr_span",
            "normalized_assumption",
            "explicit_or_inferred",
            "atomicity",
            "checkability",
            "observable_implication",
            "plausible_evidence_source",
            "screening_reason",
            "reviewer_id",
            "guideline_version",
        ),
        optional_fields=frozenset(
            {"observable_implication", "plausible_evidence_source", "screening_reason"}
        ),
        controlled_fields={
            "explicit_or_inferred": _values(AssumptionClassification),
            "atomicity": _values(AssumptionAtomicity),
            "checkability": _values(AssumptionCheckability),
        },
    ),
    "evidence_provenance_template.csv": TemplateContract(
        name="evidence_provenance_template.csv",
        headers=(
            "evidence_id",
            "search_id",
            "source_type",
            "source_id",
            "url_or_path",
            "revision_sha",
            "created_time",
            "updated_time",
            "event_time",
            "author_time",
            "committer_time",
            "merged_time",
            "retrieved_time",
            "relevant_span",
            "temporal_basis",
            "version_uncertainty",
        ),
        optional_fields=frozenset(
            {
                "source_id",
                "revision_sha",
                "created_time",
                "updated_time",
                "event_time",
                "author_time",
                "committer_time",
                "merged_time",
                "retrieved_time",
                "relevant_span",
                "version_uncertainty",
            }
        ),
        controlled_fields={
            "source_type": _values(SourceType),
            "temporal_basis": _values(TemporalBasis),
        },
    ),
    "evidence_annotation_template.csv": TemplateContract(
        name="evidence_annotation_template.csv",
        headers=(
            "annotation_id",
            "annotation_unit_id",
            "case_id",
            "assumption_id",
            "evidence_id",
            "search_id",
            "evidence_bundle_id",
            "temporal_eligibility",
            "relevant_source_span",
            "relation_label",
            "rationale",
            "annotator_id",
            "guideline_version",
        ),
        optional_fields=frozenset({"relevant_source_span"}),
        controlled_fields={
            "temporal_eligibility": _values(TemporalEligibility),
            "relation_label": _values(EvidenceRelationLabel),
        },
    ),
    "evidence_search_outcome_template.csv": TemplateContract(
        name="evidence_search_outcome_template.csv",
        headers=(
            "search_id",
            "case_id",
            "assumption_id",
            "evidence_bundle_id",
            "cutoff_time",
            "cutoff_basis",
            "snapshot_sha",
            "artifact_classes",
            "search_query_or_path",
            "tool_version",
            "search_started_utc",
            "search_completed_utc",
            "retrieval_outcome",
            "returned_count",
            "failure_or_exclusion_reason",
        ),
        optional_fields=frozenset(
            {
                "cutoff_time",
                "search_started_utc",
                "search_completed_utc",
                "returned_count",
                "failure_or_exclusion_reason",
            }
        ),
        controlled_fields={
            "cutoff_basis": frozenset(
                {"EVIDENCED_ADOPTION_TIME", "ADR_RECORD_TIME_PROXY", "UNKNOWN"}
            ),
            "retrieval_outcome": _values(RetrievalOutcome),
        },
    ),
    "assumption_assessment_template.csv": TemplateContract(
        name="assumption_assessment_template.csv",
        headers=(
            "assessment_id",
            "annotation_unit_id",
            "case_id",
            "assumption_id",
            "evidence_bundle_id",
            "annotator_id",
            "guideline_version",
            "aggregate_status",
            "rationale",
            "uncertainty_note",
        ),
        optional_fields=frozenset({"uncertainty_note"}),
        controlled_fields={"aggregate_status": _values(AggregateStatus)},
    ),
}


def get_template_contract(template_name: str) -> TemplateContract:
    try:
        return TEMPLATE_CONTRACTS[template_name]
    except KeyError as exc:
        raise CsvContractError(f"unsupported template: {template_name}") from exc


def validate_header(template_name: str, header: Sequence[str]) -> None:
    contract = get_template_contract(template_name)
    actual = tuple(header)
    if len(actual) != len(set(actual)):
        raise CsvContractError(f"{template_name}: duplicate header fields")
    if actual != contract.headers:
        missing = [field for field in contract.headers if field not in actual]
        extra = [field for field in actual if field not in contract.headers]
        details = []
        if missing:
            details.append(f"missing={missing}")
        if extra:
            details.append(f"extra={extra}")
        if not details:
            details.append("fields are reordered")
        raise CsvContractError(f"{template_name}: invalid header ({'; '.join(details)})")


def validate_row(template_name: str, row: Mapping[str, str]) -> None:
    contract = get_template_contract(template_name)
    validate_header(template_name, tuple(row.keys()))
    for field in contract.headers:
        value = row[field]
        if not isinstance(value, str):
            raise CsvContractError(f"{template_name}: {field} must be a string")
        if not value and field not in contract.optional_fields:
            raise CsvContractError(f"{template_name}: required field {field} is blank")
        allowed = contract.controlled_fields.get(field)
        if value and allowed is not None and value not in allowed:
            raise CsvContractError(
                f"{template_name}: {field} has unsupported value {value!r}"
            )

