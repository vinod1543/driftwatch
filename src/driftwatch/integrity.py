"""Deterministic cross-record validation for search and annotation records."""

from __future__ import annotations

from collections.abc import Sequence

from .domain import EvidenceArtifact, EvidenceRelation, SearchOutcome


def validate_referential_integrity(
    search_outcomes: Sequence[SearchOutcome],
    relations: Sequence[EvidenceRelation],
    evidence_artifacts: Sequence[EvidenceArtifact] | None = None,
) -> tuple[str, ...]:
    """Return stable, contextual errors for documented search/annotation joins.

    Evidence-artifact checks run when ``evidence_artifacts`` is supplied.
    ``None`` preserves the original search/annotation-only scope; an explicit
    empty sequence means that evidence provenance is present but contains no
    artifacts. Evidence IDs may recur when the same artifact is cited by
    multiple relations, but conflicting search associations are rejected.
    """

    issues: list[str] = []
    annotation_ids: dict[str, int] = {}
    searches_by_id: dict[str, list[SearchOutcome]] = {}
    evidence_by_id: dict[str, list[EvidenceArtifact]] = {}

    for search in search_outcomes:
        searches_by_id.setdefault(search.search_id, []).append(search)

    for search_id, matches in searches_by_id.items():
        if len(matches) > 1:
            issues.append(
                f"search_id={search_id!r}: duplicate search identifier "
                f"appears {len(matches)} times"
            )

    if evidence_artifacts is not None:
        for artifact in evidence_artifacts:
            evidence_by_id.setdefault(artifact.evidence_id, []).append(artifact)
        for evidence_id, matches in evidence_by_id.items():
            search_ids = {artifact.search_id for artifact in matches}
            if len(search_ids) > 1:
                issues.append(
                    f"evidence_id={evidence_id!r}: conflicting search_id "
                    f"associations {sorted(search_ids)!r}"
                )
            for artifact in matches:
                if artifact.search_id not in searches_by_id:
                    issues.append(
                        f"evidence_id={artifact.evidence_id!r}: "
                        f"search_id={artifact.search_id!r} does not reference "
                        "a search outcome"
                    )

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
        if evidence_artifacts is not None:
            matches = evidence_by_id.get(relation.evidence_id, [])
            if not matches:
                issues.append(
                    f"relation annotation_id={relation.annotation_id!r}: "
                    f"evidence_id={relation.evidence_id!r} does not reference "
                    "an evidence artifact"
                )
            for artifact in matches:
                if artifact.search_id != relation.search_id:
                    issues.append(
                        f"relation annotation_id={relation.annotation_id!r} "
                        f"evidence_id={relation.evidence_id!r}: search_id="
                        f"{relation.search_id!r} does not match evidence "
                        f"search_id={artifact.search_id!r}"
                    )

    for annotation_id, count in annotation_ids.items():
        if count > 1:
            issues.append(
                f"annotation_id={annotation_id!r}: duplicate immutable annotation ID "
                f"appears {count} times"
            )

    return tuple(sorted(issues))
