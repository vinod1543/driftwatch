"""Core DriftWatch domain contracts."""

from .domain import (
    AggregateStatus,
    Assumption,
    AssumptionAtomicity,
    AssumptionCheckability,
    AssumptionClassification,
    CutoffBasis,
    EvidenceArtifact,
    EvidenceBundle,
    EvidenceRelation,
    EvidenceRelationLabel,
    RetrievalOutcome,
    SearchOutcome,
    SourceType,
    TemporalBasis,
    TemporalEligibility,
    ValidationError,
)
from .csv_contracts import (
    CsvContractError,
    TEMPLATE_CONTRACTS,
    get_template_contract,
    validate_header,
    validate_row,
)
from .csv_adapters import (
    evidence_relation_from_row,
    evidence_relation_to_row,
    search_outcome_from_row,
    search_outcome_to_row,
)
from .integrity import validate_referential_integrity

__all__ = [
    "AggregateStatus",
    "Assumption",
    "AssumptionAtomicity",
    "AssumptionCheckability",
    "AssumptionClassification",
    "CutoffBasis",
    "EvidenceArtifact",
    "EvidenceBundle",
    "EvidenceRelation",
    "EvidenceRelationLabel",
    "RetrievalOutcome",
    "SearchOutcome",
    "SourceType",
    "TemporalBasis",
    "TemporalEligibility",
    "ValidationError",
    "CsvContractError",
    "TEMPLATE_CONTRACTS",
    "get_template_contract",
    "validate_header",
    "validate_row",
    "search_outcome_from_row",
    "search_outcome_to_row",
    "evidence_relation_from_row",
    "evidence_relation_to_row",
    "validate_referential_integrity",
]
