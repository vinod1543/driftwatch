"""Deterministic cross-record validation for search and annotation records."""

from __future__ import annotations

from collections.abc import Sequence

from .domain import EvidenceRelation, SearchOutcome


def validate_referential_integrity(
    search_outcomes: Sequence[SearchOutcome],
    relations: Sequence[EvidenceRelation],
) -> tuple[str, ...]:
    """Return stable, contextual errors for documented search/annotation joins.

    This function does not infer uniqueness for search IDs or annotation units,
    and it does not validate evidence IDs because evidence records are not an
    input to this bounded layer.
    """

    issues: list[str] = []
    annotation_ids: dict[str, int] = {}
    searches_by_id: dict[str, list[SearchOutcome]] = {}

    for search in search_outcomes:
        searches_by_id.setdefault(search.search_id, []).append(search)

    for relation in relations:
        annotation_ids[relation.annotation_id] = annotation_ids.get(
            relation.annotation_id, 0
        ) + 1
        matches = searches_by_id.get(relation.search_id, [])
        if not matches:
            issues.append(
                f"relation annotation_id={relation.annotation_id!r}: "
                f"search_id={relation.search_id!r} does not reference a search outcome"
            )
            continue
        for search in matches:
            prefix = (
                f"relation annotation_id={relation.annotation_id!r} "
                f"search_id={relation.search_id!r}"
            )
            if relation.case_id != search.case_id:
                issues.append(
                    f"{prefix}: case_id={relation.case_id!r} does not match "
                    f"search case_id={search.case_id!r}"
                )
            if relation.assumption_id != search.assumption_id:
                issues.append(
                    f"{prefix}: assumption_id={relation.assumption_id!r} does not match "
                    f"search assumption_id={search.assumption_id!r}"
                )
            if relation.evidence_bundle_id != search.evidence_bundle_id:
                issues.append(
                    f"{prefix}: evidence_bundle_id={relation.evidence_bundle_id!r} "
                    f"does not match search evidence_bundle_id={search.evidence_bundle_id!r}"
                )

    for annotation_id, count in annotation_ids.items():
        if count > 1:
            issues.append(
                f"annotation_id={annotation_id!r}: duplicate immutable annotation ID "
                f"appears {count} times"
            )

    return tuple(sorted(issues))
