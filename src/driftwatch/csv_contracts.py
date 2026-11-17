"""Deterministic validation for the approved pilot CSV templates.

This module validates headers and scalar controlled values. It does not
deserialize rows into domain objects or choose an encoding for composite
bundle records.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import re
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
    date_fields: frozenset[str] = frozenset()
    timestamp_fields: frozenset[str] = frozenset()
    nonnegative_integer_fields: frozenset[str] = frozenset()
    ratio_fields: frozenset[str] = frozenset()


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
    "repository_frame_template.csv": TemplateContract(
        name="repository_frame_template.csv",
        headers=(
            "repository_id",
            "canonical_url",
            "discovery_source",
            "discovery_query",
            "discovery_date",
            "eligibility",
            "ecosystem",
            "repository_size_or_activity_stratum",
            "license_or_terms_review_status",
            "exclusion_reason",
            "notes",
        ),
        optional_fields=frozenset(
            {
                "discovery_query",
                "ecosystem",
                "repository_size_or_activity_stratum",
                "exclusion_reason",
                "notes",
            }
        ),
        controlled_fields={
            "discovery_source": frozenset(
                {"ADRMiner", "GITHUB_SEARCH", "OTHER_DOCUMENTED"}
            ),
            "eligibility": frozenset({"ELIGIBLE", "INELIGIBLE", "PENDING_REVIEW"}),
            "license_or_terms_review_status": frozenset(
                {
                    "NOT_REVIEWED",
                    "REVIEWED_ALLOWED",
                    "REVIEWED_RESTRICTED",
                    "REVIEWED_PROHIBITED",
                    "UNCLEAR",
                }
            ),
        },
        date_fields=frozenset({"discovery_date"}),
    ),
    "adr_sampling_template.csv": TemplateContract(
        name="adr_sampling_template.csv",
        headers=(
            "repository_id",
            "adr_id",
            "adr_path",
            "adr_revision",
            "snapshot_commit",
            "first_introducing_commit",
            "first_introducing_commit_time",
            "decision_adoption_time",
            "decision_adoption_time_evidence",
            "decision_time_basis",
            "proxy_relative",
            "selected_for_screening",
            "selection_seed",
            "selection_method",
            "exclusion_reason",
        ),
        optional_fields=frozenset(
            {
                "first_introducing_commit",
                "first_introducing_commit_time",
                "decision_adoption_time",
                "decision_adoption_time_evidence",
                "selection_seed",
                "exclusion_reason",
            }
        ),
        controlled_fields={
            "decision_time_basis": frozenset(
                {"EVIDENCED_ADOPTION_TIME", "ADR_RECORD_TIME_PROXY", "UNKNOWN"}
            ),
            "proxy_relative": frozenset({"TRUE", "FALSE"}),
            "selected_for_screening": frozenset({"TRUE", "FALSE"}),
            "selection_method": frozenset(
                {
                    "SEEDED_RANDOM",
                    "DATE_BAND_STRATIFIED_RANDOM",
                    "PREGENERATED_ORDER_FALLBACK",
                    "NOT_SELECTED",
                }
            ),
        },
        timestamp_fields=frozenset(
            {"first_introducing_commit_time", "decision_adoption_time"}
        ),
    ),
    "adjudication_template.csv": TemplateContract(
        name="adjudication_template.csv",
        headers=(
            "adjudication_id",
            "annotation_unit_id",
            "annotation_unit_type",
            "adjudication_status",
            "independent_record_a_id",
            "independent_record_b_id",
            "adjudicator_id",
            "resolved_relation_label",
            "resolved_aggregate_status",
            "adjudication_rationale",
            "guideline_version",
        ),
        optional_fields=frozenset(
            {
                "independent_record_a_id",
                "independent_record_b_id",
                "adjudicator_id",
                "resolved_relation_label",
                "resolved_aggregate_status",
                "adjudication_rationale",
            }
        ),
        controlled_fields={
            "annotation_unit_type": frozenset(
                {"EVIDENCE_PAIR", "ASSUMPTION_ASSESSMENT"}
            ),
            "adjudication_status": frozenset(
                {
                    "OUTSIDE_DOUBLE_ANNOTATION",
                    "AWAITING_COMPARISON",
                    "AGREED",
                    "RESOLVED_BY_ADJUDICATION",
                    "UNRESOLVED",
                }
            ),
            "resolved_relation_label": _values(EvidenceRelationLabel),
            "resolved_aggregate_status": _values(AggregateStatus),
        },
    ),
    "pilot_funnel_template.csv": TemplateContract(
        name="pilot_funnel_template.csv",
        headers=(
            "stage",
            "numerator",
            "denominator",
            "rate",
            "repository_count",
            "exclusion_or_missingness_reasons",
            "notes",
            "repository_id",
            "assumption_category",
        ),
        optional_fields=frozenset(
            {"rate", "exclusion_or_missingness_reasons", "notes", "repository_id"}
        ),
        controlled_fields={
            "stage": frozenset(
                {
                    "REPOSITORIES_SCREENED",
                    "ADRS_SCREENED",
                    "ADRS_WITH_IDENTIFIABLE_ASSUMPTIONS",
                    "CHECKABLE_ASSUMPTIONS",
                    "CASES_WITH_LATER_EVIDENCE",
                    "INDEPENDENTLY_ANNOTATABLE_CASES",
                }
            ),
            "assumption_category": frozenset(
                {"EXPLICIT", "INFERRED", "NOT_APPLICABLE"}
            ),
        },
        nonnegative_integer_fields=frozenset(
            {"numerator", "denominator", "repository_count"}
        ),
        ratio_fields=frozenset({"rate"}),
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
        if not value:
            continue
        if field in contract.date_fields:
            try:
                date.fromisoformat(value)
            except ValueError as exc:
                raise CsvContractError(
                    f"{template_name}: {field} must be an ISO 8601 date"
                ) from exc
        if field in contract.timestamp_fields:
            try:
                parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError as exc:
                raise CsvContractError(
                    f"{template_name}: {field} must be an ISO 8601 timestamp"
                ) from exc
            if parsed.tzinfo is None:
                raise CsvContractError(
                    f"{template_name}: {field} must include a timezone"
                )
        if field in contract.nonnegative_integer_fields:
            if not re.fullmatch(r"\d+", value):
                raise CsvContractError(
                    f"{template_name}: {field} must be a nonnegative integer"
                )
        if field in contract.ratio_fields:
            try:
                ratio = Decimal(value)
            except InvalidOperation as exc:
                raise CsvContractError(
                    f"{template_name}: {field} must be a number between 0 and 1"
                ) from exc
            if not ratio.is_finite() or not Decimal("0") <= ratio <= Decimal("1"):
                raise CsvContractError(
                    f"{template_name}: {field} must be a number between 0 and 1"
                )
    if template_name == "adr_sampling_template.csv":
        basis = row["decision_time_basis"]
        proxy_relative = row["proxy_relative"]
        expected_proxy = basis == "ADR_RECORD_TIME_PROXY"
        if proxy_relative == "TRUE" and not expected_proxy:
            raise CsvContractError(
                f"{template_name}: proxy_relative=TRUE requires "
                "decision_time_basis=ADR_RECORD_TIME_PROXY"
            )
        if proxy_relative == "FALSE" and expected_proxy:
            raise CsvContractError(
                f"{template_name}: decision_time_basis=ADR_RECORD_TIME_PROXY "
                "requires proxy_relative=TRUE"
            )
        if basis == "EVIDENCED_ADOPTION_TIME" and not row["decision_adoption_time_evidence"]:
            raise CsvContractError(
                f"{template_name}: decision_adoption_time_evidence is required "
                "when decision_time_basis=EVIDENCED_ADOPTION_TIME"
            )
    elif template_name == "adjudication_template.csv":
        _validate_adjudication_semantics(row)
    elif template_name == "pilot_funnel_template.csv":
        _validate_funnel_semantics(row)


def _validate_adjudication_semantics(row: Mapping[str, str]) -> None:
    template = "adjudication_template.csv"
    unit_type = row["annotation_unit_type"]
    status = row["adjudication_status"]
    pair_statuses = {"AGREED", "RESOLVED_BY_ADJUDICATION"}
    if status in pair_statuses:
        for field in ("independent_record_a_id", "independent_record_b_id"):
            if not row[field]:
                raise CsvContractError(
                    f"{template}: {field} is required for adjudication_status={status}"
                )
        if status == "RESOLVED_BY_ADJUDICATION" and not row["adjudicator_id"]:
            raise CsvContractError(
                f"{template}: adjudicator_id is required for "
                "adjudication_status=RESOLVED_BY_ADJUDICATION"
            )
        if status == "RESOLVED_BY_ADJUDICATION" and not row["adjudication_rationale"]:
            raise CsvContractError(
                f"{template}: adjudication_rationale is required for "
                "adjudication_status=RESOLVED_BY_ADJUDICATION"
            )
    if status == "UNRESOLVED":
        for field in (
            "independent_record_a_id",
            "independent_record_b_id",
            "adjudication_rationale",
        ):
            if not row[field]:
                raise CsvContractError(
                    f"{template}: {field} is required for "
                    "adjudication_status=UNRESOLVED"
                )
    if status == "OUTSIDE_DOUBLE_ANNOTATION":
        if row["independent_record_b_id"] or row["resolved_relation_label"] or row[
            "resolved_aggregate_status"
        ]:
            raise CsvContractError(
                f"{template}: OUTSIDE_DOUBLE_ANNOTATION cannot include a second "
                "independent record or resolved label"
            )
    if unit_type == "EVIDENCE_PAIR":
        if status in pair_statuses and not row["resolved_relation_label"]:
            raise CsvContractError(
                f"{template}: resolved_relation_label is required for "
                f"{status} evidence-pair adjudication"
            )
        if row["resolved_aggregate_status"]:
            raise CsvContractError(
                f"{template}: resolved_aggregate_status is only valid for "
                "ASSUMPTION_ASSESSMENT units"
            )
    else:
        if status in pair_statuses and not row["resolved_aggregate_status"]:
            raise CsvContractError(
                f"{template}: resolved_aggregate_status is required for "
                f"{status} assumption-assessment adjudication"
            )
        if row["resolved_relation_label"]:
            raise CsvContractError(
                f"{template}: resolved_relation_label is only valid for "
                "EVIDENCE_PAIR units"
            )
    if status in {"UNRESOLVED", "AWAITING_COMPARISON", "OUTSIDE_DOUBLE_ANNOTATION"}:
        if row["resolved_relation_label"] or row["resolved_aggregate_status"]:
            raise CsvContractError(
                f"{template}: {status} cannot include a resolved label"
            )


def _validate_funnel_semantics(row: Mapping[str, str]) -> None:
    template = "pilot_funnel_template.csv"
    numerator = int(row["numerator"])
    denominator = int(row["denominator"])
    if numerator > denominator:
        raise CsvContractError(
            f"{template}: numerator cannot exceed denominator"
        )
    if denominator == 0:
        if row["rate"]:
            raise CsvContractError(
                f"{template}: rate must be blank when denominator is zero"
            )
        return
    if not row["rate"]:
        raise CsvContractError(
            f"{template}: rate is required when denominator is nonzero"
        )
