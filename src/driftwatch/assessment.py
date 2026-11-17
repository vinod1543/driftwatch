"""Conservative aggregate-status evaluation for validated evidence bundles."""

from .domain import (
    AggregateStatus,
    EvidenceBundle,
    EvidenceRelationLabel,
    RetrievalOutcome,
    TemporalEligibility,
    TemporalBasis,
    ValidationError,
)


AGGREGATION_RULE_VERSION = "conservative-unanimous-v1"


def aggregate_status(bundle: EvidenceBundle) -> AggregateStatus:
    """Derive a conservative status without mutating the bundle or its labels.

    This software rule is intentionally stricter than a count-based majority:
    every search must have completed with results, every relation must be
    temporally eligible, and all relations must share one decisive label.
    Calibration under the research protocol remains outstanding.
    """

    if not isinstance(bundle, EvidenceBundle):
        raise ValidationError("bundle must be an EvidenceBundle")

    if not bundle.relations or not bundle.search_outcomes:
        return AggregateStatus.UNCERTAIN
    if bundle.cutoff_time is None:
        return AggregateStatus.UNCERTAIN

    if any(
        outcome.retrieval_outcome is not RetrievalOutcome.COMPLETED_WITH_RESULTS
        for outcome in bundle.search_outcomes
    ):
        return AggregateStatus.UNCERTAIN

    if any(
        relation.temporal_eligibility is not TemporalEligibility.ELIGIBLE
        for relation in bundle.relations
    ):
        return AggregateStatus.UNCERTAIN

    evidence_by_id = {item.evidence_id: item for item in bundle.evidence}
    for relation in bundle.relations:
        artifact = evidence_by_id.get(relation.evidence_id)
        if artifact is None:
            return AggregateStatus.UNCERTAIN
        if (
            artifact.temporal_basis is TemporalBasis.UNKNOWN
            or artifact.event_time is None
        ):
            return AggregateStatus.UNCERTAIN
        if (
            bundle.cutoff_time is not None
            and artifact.event_time <= bundle.cutoff_time
        ):
            return AggregateStatus.UNCERTAIN

    labels = {relation.relation_label for relation in bundle.relations}
    if labels == {EvidenceRelationLabel.SUPPORTS}:
        return AggregateStatus.SUPPORTED
    if labels == {EvidenceRelationLabel.CONTRADICTS}:
        return AggregateStatus.CONTRADICTED
    return AggregateStatus.UNCERTAIN
