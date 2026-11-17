"""Deterministic bridge from local discovery output to reviewable candidates."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from .discovery import (
    CommitEvidenceCandidate,
    ExtractedAssumption,
    RepositoryDiscoveryResult,
    DiscoveryError,
)
from .domain import CutoffBasis, TemporalEligibility, ValidationError
from .materialization import (
    MaterializationStatus,
    MaterializedEvidenceArtifact,
    RepositoryEvidenceResult,
)


CANDIDATE_BUNDLE_FORMAT_VERSION = "driftwatch-candidate-bundle-v1"


def _timestamp(value: datetime | None) -> str | None:
    return None if value is None else value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_timestamp(value: Any, field: str, *, required: bool = False) -> datetime | None:
    if value is None:
        if required:
            raise ValidationError(f"{field} is required")
        return None
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be an ISO 8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError(f"{field} must be an ISO 8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ValidationError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def _sha(value: Any, field: str) -> str:
    if not isinstance(value, str) or len(value) != 40 or any(
        character not in "0123456789abcdefABCDEF" for character in value
    ):
        raise ValidationError(f"{field} must be a 40-character hexadecimal SHA")
    return value


def _bundle_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


@dataclass(frozen=True)
class CandidateEvidenceRecord:
    """A candidate record with retrieval provenance but no annotation label."""

    candidate_id: str
    evidence_ids: tuple[str, ...]
    assumption_ids: tuple[str, ...]
    commit_sha: str
    snapshot_sha: str
    commit_time: datetime | None
    timestamp_basis: str
    source_reference: str
    changed_paths: tuple[str, ...]
    temporal_eligibility: TemporalEligibility
    exclusion_reason: str | None
    relevance_score: int
    matched_terms: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.candidate_id.strip():
            raise ValidationError("candidate_id must be a non-empty string")
        _sha(self.commit_sha, "commit_sha")
        _sha(self.snapshot_sha, "snapshot_sha")
        if self.timestamp_basis != "COMMITTER_TIME":
            raise ValidationError("timestamp_basis must be COMMITTER_TIME")
        if not self.changed_paths:
            raise ValidationError("changed_paths must not be empty")
        if self.relevance_score < 0:
            raise ValidationError("relevance_score must be non-negative")
        if self.temporal_eligibility is TemporalEligibility.ELIGIBLE and self.exclusion_reason:
            raise ValidationError("eligible candidates cannot have an exclusion reason")
        if self.temporal_eligibility is not TemporalEligibility.ELIGIBLE and not self.exclusion_reason:
            raise ValidationError("excluded candidates require an exclusion reason")

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "evidence_ids": list(self.evidence_ids),
            "assumption_ids": list(self.assumption_ids),
            "commit_sha": self.commit_sha,
            "snapshot_sha": self.snapshot_sha,
            "commit_time": _timestamp(self.commit_time),
            "timestamp_basis": self.timestamp_basis,
            "source_reference": self.source_reference,
            "changed_paths": list(self.changed_paths),
            "temporal_eligibility": self.temporal_eligibility.value,
            "exclusion_reason": self.exclusion_reason,
            "relevance_score": self.relevance_score,
            "matched_terms": list(self.matched_terms),
        }


@dataclass(frozen=True)
class CandidateEvidenceBundle:
    """Versioned, serializable candidate workload before human annotation."""

    format_version: str
    bundle_id: str
    search_id: str
    snapshot_sha: str
    cutoff_basis: CutoffBasis
    cutoff_time: datetime
    assumptions: tuple[ExtractedAssumption, ...]
    candidates: tuple[CandidateEvidenceRecord, ...]
    artifacts: tuple[MaterializedEvidenceArtifact, ...]

    def __post_init__(self) -> None:
        if self.format_version != CANDIDATE_BUNDLE_FORMAT_VERSION:
            raise ValidationError("unsupported candidate bundle format version")
        if not self.bundle_id.strip() or not self.search_id.strip():
            raise ValidationError("bundle_id and search_id are required")
        _sha(self.snapshot_sha, "snapshot_sha")
        if self.cutoff_time.tzinfo is None:
            raise ValidationError("cutoff_time must include a timezone")
        if not self.assumptions:
            raise ValidationError("assumptions must not be empty")
        candidate_shas = {candidate.commit_sha for candidate in self.candidates}
        artifact_ids = {artifact.evidence_id for artifact in self.artifacts}
        expected_artifacts: set[str] = set()
        for candidate in self.candidates:
            if candidate.snapshot_sha.lower() != self.snapshot_sha.lower():
                raise ValidationError("candidate snapshot_sha does not match bundle snapshot")
            if candidate.temporal_eligibility is TemporalEligibility.ELIGIBLE:
                for evidence_id in candidate.evidence_ids:
                    if evidence_id not in artifact_ids:
                        raise ValidationError(
                            f"candidate references missing evidence_id {evidence_id!r}"
                        )
                    expected_artifacts.add(evidence_id)
        for artifact in self.artifacts:
            if artifact.snapshot_sha.lower() != self.snapshot_sha.lower():
                raise ValidationError("artifact snapshot_sha does not match bundle snapshot")
            if artifact.commit_sha not in candidate_shas:
                raise ValidationError("artifact commit_sha does not reference a candidate")
        if expected_artifacts != artifact_ids:
            raise ValidationError("candidate/artifact references are inconsistent")

    def to_dict(self) -> dict[str, Any]:
        return {
            "format_version": self.format_version,
            "bundle_id": self.bundle_id,
            "search_id": self.search_id,
            "snapshot_sha": self.snapshot_sha,
            "cutoff_basis": self.cutoff_basis.value,
            "cutoff_time": _timestamp(self.cutoff_time),
            "assumptions": [item.to_dict() for item in self.assumptions],
            "candidates": [item.to_dict() for item in self.candidates],
            "artifacts": [item.to_dict() for item in self.artifacts],
        }

    def to_json(self) -> str:
        return _canonical_json(self.to_dict())

    def write_json(self, output_path: str | Path) -> None:
        path = Path(output_path)
        if "data" in path.parts and "pilot" in path.parts:
            raise ValidationError("candidate bundle output must not be under data/pilot")
        if path.name == "M0_DECISION_RECORD.md":
            raise ValidationError("candidate bundle output must not overwrite M0_DECISION_RECORD.md")
        path.write_text(self.to_json() + "\n", encoding="utf-8")

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "CandidateEvidenceBundle":
        if not isinstance(value, Mapping):
            raise ValidationError("candidate bundle must be an object")
        if value.get("format_version") != CANDIDATE_BUNDLE_FORMAT_VERSION:
            raise ValidationError("unsupported candidate bundle format version")
        try:
            cutoff_basis = CutoffBasis(value["cutoff_basis"])
            assumptions = tuple(_assumption_from_dict(item) for item in value["assumptions"])
            artifacts = tuple(_artifact_from_dict(item) for item in value["artifacts"])
            candidates = tuple(_candidate_from_dict(item) for item in value["candidates"])
            result = cls(
                format_version=value["format_version"],
                bundle_id=value["bundle_id"],
                search_id=value["search_id"],
                snapshot_sha=value["snapshot_sha"],
                cutoff_basis=cutoff_basis,
                cutoff_time=_parse_timestamp(value["cutoff_time"], "cutoff_time", required=True),
                assumptions=assumptions,
                candidates=candidates,
                artifacts=artifacts,
            )
        except KeyError as exc:
            raise ValidationError(f"candidate bundle is missing field {exc.args[0]!r}") from exc
        return result

    @classmethod
    def from_json(cls, value: str) -> "CandidateEvidenceBundle":
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValidationError("candidate bundle JSON is malformed") from exc
        return cls.from_dict(parsed)

    @classmethod
    def read_json(cls, input_path: str | Path) -> "CandidateEvidenceBundle":
        try:
            return cls.from_json(Path(input_path).read_text(encoding="utf-8"))
        except OSError as exc:
            raise ValidationError(f"could not read candidate bundle: {exc}") from exc


def _assumption_from_dict(value: Any) -> ExtractedAssumption:
    if not isinstance(value, Mapping):
        raise ValidationError("assumption must be an object")
    try:
        return ExtractedAssumption(
            assumption_id=value["assumption_id"],
            adr_id=value["adr_id"],
            adr_path=value["adr_path"],
            text=value["text"],
            source_section=value["source_section"],
            start_line=value["start_line"],
            end_line=value["end_line"],
            explicit=value["explicit"],
        )
    except KeyError as exc:
        raise ValidationError(f"assumption is missing field {exc.args[0]!r}") from exc


def _candidate_from_dict(value: Any) -> CandidateEvidenceRecord:
    if not isinstance(value, Mapping):
        raise ValidationError("candidate must be an object")
    try:
        return CandidateEvidenceRecord(
            candidate_id=value["candidate_id"],
            evidence_ids=tuple(value["evidence_ids"]),
            assumption_ids=tuple(value["assumption_ids"]),
            commit_sha=value["commit_sha"],
            snapshot_sha=value["snapshot_sha"],
            commit_time=_parse_timestamp(value["commit_time"], "candidate.commit_time"),
            timestamp_basis=value["timestamp_basis"],
            source_reference=value["source_reference"],
            changed_paths=tuple(value["changed_paths"]),
            temporal_eligibility=TemporalEligibility(value["temporal_eligibility"]),
            exclusion_reason=value["exclusion_reason"],
            relevance_score=value["relevance_score"],
            matched_terms=tuple(value["matched_terms"]),
        )
    except KeyError as exc:
        raise ValidationError(f"candidate is missing field {exc.args[0]!r}") from exc


def _artifact_from_dict(value: Any) -> MaterializedEvidenceArtifact:
    if not isinstance(value, Mapping):
        raise ValidationError("artifact must be an object")
    try:
        artifact = MaterializedEvidenceArtifact(
            evidence_id=value["evidence_id"],
            snapshot_sha=value["snapshot_sha"],
            commit_sha=value["commit_sha"],
            commit_message=value["commit_message"],
            committer_time=_parse_timestamp(value["committer_time"], "artifact.committer_time"),
            timestamp_basis=value["timestamp_basis"],
            relative_path=value["relative_path"],
            change_type=value["change_type"],
            hunk_headers=tuple(value["hunk_headers"]),
            patch_content=value["patch_content"],
            content_fingerprint=value["content_fingerprint"],
            source_reference=value["source_reference"],
            status=MaterializationStatus(value["status"]),
            failure_or_exclusion_reason=value["failure_or_exclusion_reason"],
        )
    except KeyError as exc:
        raise ValidationError(f"artifact is missing field {exc.args[0]!r}") from exc
    if artifact.patch_content is not None:
        fingerprint = hashlib.sha256(artifact.patch_content.encode("utf-8")).hexdigest()
        if artifact.content_fingerprint != fingerprint:
            raise ValidationError(f"artifact fingerprint mismatch for {artifact.evidence_id}")
    return artifact


def _candidate_id(snapshot_sha: str, commit_sha: str) -> str:
    payload = snapshot_sha.lower() + "\0" + commit_sha.lower()
    return f"git-candidate-{_bundle_hash(payload)}"


def _context_id(prefix: str, payload: Mapping[str, Any]) -> str:
    return f"{prefix}-{_bundle_hash(_canonical_json(payload))}"


def build_candidate_evidence_bundle(
    result: RepositoryEvidenceResult,
) -> CandidateEvidenceBundle:
    """Build the versioned bridge output from an existing discovery result."""

    discovery = result.discovery
    assumptions = discovery.assumptions
    assumption_ids = tuple(item.assumption_id for item in assumptions)
    artifact_by_commit: dict[str, list[str]] = {}
    for artifact in result.artifacts:
        artifact_by_commit.setdefault(artifact.commit_sha, []).append(artifact.evidence_id)
    candidates: list[CandidateEvidenceRecord] = []
    for candidate in discovery.candidates:
        candidates.append(
            CandidateEvidenceRecord(
                candidate_id=_candidate_id(discovery.snapshot_sha, candidate.commit_sha),
                evidence_ids=tuple(sorted(artifact_by_commit.get(candidate.commit_sha, ()))),
                assumption_ids=assumption_ids,
                commit_sha=candidate.commit_sha,
                snapshot_sha=discovery.snapshot_sha,
                commit_time=candidate.commit_time,
                timestamp_basis=candidate.timestamp_basis,
                source_reference=candidate.source_reference,
                changed_paths=candidate.changed_paths,
                temporal_eligibility=candidate.temporal_eligibility,
                exclusion_reason=candidate.exclusion_reason,
                relevance_score=candidate.relevance_score,
                matched_terms=candidate.matched_terms,
            )
        )
    candidates.sort(key=lambda item: item.candidate_id)
    context = {
        "format_version": CANDIDATE_BUNDLE_FORMAT_VERSION,
        "snapshot_sha": discovery.snapshot_sha.lower(),
        "cutoff_basis": discovery.cutoff_basis.value,
        "cutoff_time": _timestamp(discovery.cutoff_time),
        "assumption_ids": sorted(assumption_ids),
        "candidate_ids": [item.candidate_id for item in candidates],
    }
    return CandidateEvidenceBundle(
        format_version=CANDIDATE_BUNDLE_FORMAT_VERSION,
        bundle_id=_context_id("git-candidate-bundle", context),
        search_id=_context_id(
            "git-search",
            {
                "format_version": CANDIDATE_BUNDLE_FORMAT_VERSION,
                "snapshot_sha": discovery.snapshot_sha.lower(),
                "cutoff_basis": discovery.cutoff_basis.value,
                "cutoff_time": _timestamp(discovery.cutoff_time),
                "assumption_ids": sorted(assumption_ids),
            },
        ),
        snapshot_sha=discovery.snapshot_sha,
        cutoff_basis=discovery.cutoff_basis,
        cutoff_time=discovery.cutoff_time,
        assumptions=assumptions,
        candidates=tuple(candidates),
        artifacts=tuple(sorted(result.artifacts, key=lambda item: item.evidence_id)),
    )


def build_candidate_bundle_from_repository(
    repository_path: str | Path,
    adr_path: str | Path,
    *,
    cutoff_time: datetime,
    cutoff_basis: CutoffBasis,
    selected_commit_shas: Sequence[str] | None = None,
    max_patch_bytes: int = 1024 * 1024,
) -> CandidateEvidenceBundle:
    """Run discovery and materialization, then build the candidate bridge."""

    from .materialization import discover_and_materialize_repository_evidence

    result = discover_and_materialize_repository_evidence(
        repository_path,
        adr_path,
        cutoff_time=cutoff_time,
        cutoff_basis=cutoff_basis,
        selected_commit_shas=selected_commit_shas,
        max_patch_bytes=max_patch_bytes,
    )
    return build_candidate_evidence_bundle(result)
