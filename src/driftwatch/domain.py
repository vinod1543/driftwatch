"""Typed, deterministic contracts for DriftWatch evidence assessment records.

These contracts validate record shape and controlled vocabulary only. They do
not infer evidence relationships or calculate aggregate assumption status.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
import json
from typing import Any, Mapping, TypeVar


class ValidationError(ValueError):
    """Raised when a domain record violates the approved data contract."""


class _ValueEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class AssumptionClassification(_ValueEnum):
    EXPLICIT = "EXPLICIT"
    INFERRED = "INFERRED"


class AssumptionAtomicity(_ValueEnum):
    ATOMIC = "ATOMIC"
    COMPOUND = "COMPOUND"
    AMBIGUOUS = "AMBIGUOUS"


class AssumptionCheckability(_ValueEnum):
    CHECKABLE = "CHECKABLE"
    NOT_CHECKABLE = "NOT_CHECKABLE"
    UNCERTAIN = "UNCERTAIN"


class EvidenceRelationLabel(_ValueEnum):
    SUPPORTS = "SUPPORTS"
    CONTRADICTS = "CONTRADICTS"
    IRRELEVANT = "IRRELEVANT"
    INSUFFICIENT = "INSUFFICIENT"


class AggregateStatus(_ValueEnum):
    SUPPORTED = "SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    UNCERTAIN = "UNCERTAIN"


class RetrievalOutcome(_ValueEnum):
    COMPLETED_WITH_RESULTS = "COMPLETED_WITH_RESULTS"
    NO_EVIDENCE_FOUND = "NO_EVIDENCE_FOUND"
    PARTIAL = "PARTIAL"
    RETRIEVAL_FAILED = "RETRIEVAL_FAILED"
    NOT_ATTEMPTED = "NOT_ATTEMPTED"


class TemporalEligibility(_ValueEnum):
    ELIGIBLE = "ELIGIBLE"
    INELIGIBLE = "INELIGIBLE"
    TEMPORALLY_UNCERTAIN = "TEMPORALLY_UNCERTAIN"


class TemporalBasis(_ValueEnum):
    CREATED_TIME = "CREATED_TIME"
    UPDATED_TIME = "UPDATED_TIME"
    SOURCE_EVENT_TIME = "SOURCE_EVENT_TIME"
    AUTHOR_TIME = "AUTHOR_TIME"
    COMMITTER_TIME = "COMMITTER_TIME"
    MERGED_TIME = "MERGED_TIME"
    UNKNOWN = "UNKNOWN"


class CutoffBasis(_ValueEnum):
    EVIDENCED_ADOPTION_TIME = "EVIDENCED_ADOPTION_TIME"
    ADR_RECORD_TIME_PROXY = "ADR_RECORD_TIME_PROXY"
    UNKNOWN = "UNKNOWN"


class SourceType(_ValueEnum):
    COMMIT = "COMMIT"
    PULL_REQUEST = "PULL_REQUEST"
    ISSUE_OR_COMMENT = "ISSUE_OR_COMMENT"
    SOURCE_CODE = "SOURCE_CODE"
    CONFIGURATION = "CONFIGURATION"
    DOCUMENTATION = "DOCUMENTATION"
    TEST = "TEST"
    OTHER = "OTHER"


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} must be a non-empty string")
    return value


def _optional_text(value: Any, field: str) -> str | None:
    if value is not None and not isinstance(value, str):
        raise ValidationError(f"{field} must be a string or None")
    return value


def _enum(value: Any, enum_type: type[_ValueEnum], field: str) -> _ValueEnum:
    if isinstance(value, enum_type):
        return value
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be one of {[item.value for item in enum_type]}")
    try:
        return enum_type(value)
    except ValueError as exc:
        raise ValidationError(f"{field} has unsupported value: {value}") from exc


def _timestamp(value: Any, field: str, *, required: bool = False) -> datetime | None:
    if value is None:
        if required:
            raise ValidationError(f"{field} is required")
        return None
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValidationError(f"{field} must be ISO 8601") from exc
    else:
        raise ValidationError(f"{field} must be an ISO 8601 string, datetime, or None")
    if parsed.tzinfo is None:
        raise ValidationError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def _sha(value: Any, field: str, *, required: bool = False) -> str | None:
    result = _optional_text(value, field)
    if result is None:
        if required:
            raise ValidationError(f"{field} is required")
        return None
    if len(result) != 40 or any(character not in "0123456789abcdefABCDEF" for character in result):
        raise ValidationError(f"{field} must be a 40-character hexadecimal SHA")
    return result


def _serialize(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, datetime):
        return value.isoformat().replace("+00:00", "Z")
    if isinstance(value, tuple):
        return [_serialize(item) for item in value]
    if isinstance(value, list):
        return [_serialize(item) for item in value]
    if isinstance(value, dict):
        return {key: _serialize(item) for key, item in value.items()}
    return value


def _mapping(value: Any, field: str = "record") -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValidationError(f"{field} must be an object")
    return value


def _construct(cls: type[T], data: Mapping[str, Any]) -> T:
    try:
        return cls(**dict(data))
    except TypeError as exc:
        raise ValidationError(f"invalid fields for {cls.__name__}: {exc}") from exc


def _tuple_of(value: Any, item_type: type[Any], field: str) -> tuple[Any, ...]:
    if not isinstance(value, (tuple, list)):
        raise ValidationError(f"{field} must be a tuple or list")
    result = tuple(value)
    if not all(isinstance(item, item_type) for item in result):
        raise ValidationError(f"{field} contains an invalid item type")
    return result


def _enum_tuple(
    value: Any, enum_type: type[_ValueEnum], field: str
) -> tuple[_ValueEnum, ...]:
    if not isinstance(value, (tuple, list)):
        raise ValidationError(f"{field} must be a tuple or list")
    return tuple(_enum(item, enum_type, field) for item in value)


T = TypeVar("T")


@dataclass(frozen=True)
class Assumption:
    case_id: str
    repository_id: str
    adr_id: str
    assumption_id: str
    original_adr_span: str
    normalized_assumption: str
    explicit_or_inferred: AssumptionClassification
    atomicity: AssumptionAtomicity
    checkability: AssumptionCheckability
    reviewer_id: str
    guideline_version: str
    observable_implication: str | None = None
    plausible_evidence_source: str | None = None
    screening_reason: str | None = None
    source_provenance: str | None = None

    def __post_init__(self) -> None:
        for field in ("case_id", "repository_id", "adr_id", "assumption_id",
                      "original_adr_span", "normalized_assumption", "reviewer_id",
                      "guideline_version"):
            _required_text(getattr(self, field), field)
        object.__setattr__(
            self,
            "explicit_or_inferred",
            _enum(self.explicit_or_inferred, AssumptionClassification, "explicit_or_inferred"),
        )
        object.__setattr__(
            self, "atomicity", _enum(self.atomicity, AssumptionAtomicity, "atomicity")
        )
        object.__setattr__(
            self,
            "checkability",
            _enum(self.checkability, AssumptionCheckability, "checkability"),
        )
        _optional_text(self.observable_implication, "observable_implication")
        _optional_text(self.plausible_evidence_source, "plausible_evidence_source")
        _optional_text(self.screening_reason, "screening_reason")
        _optional_text(self.source_provenance, "source_provenance")

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "Assumption":
        data = dict(_mapping(value))
        data["explicit_or_inferred"] = _enum(
            data.get("explicit_or_inferred"),
            AssumptionClassification,
            "explicit_or_inferred",
        )
        return _construct(cls, data)


@dataclass(frozen=True)
class EvidenceArtifact:
    evidence_id: str
    search_id: str
    source_type: SourceType
    source_id: str | None
    url_or_path: str
    revision_sha: str | None
    created_time: datetime | None
    updated_time: datetime | None
    event_time: datetime | None
    author_time: datetime | None
    committer_time: datetime | None
    merged_time: datetime | None
    retrieved_time: datetime | None
    relevant_span: str | None
    temporal_basis: TemporalBasis
    version_uncertainty: str | None = None

    def __post_init__(self) -> None:
        for field in ("evidence_id", "search_id", "url_or_path"):
            _required_text(getattr(self, field), field)
        object.__setattr__(self, "source_type", _enum(self.source_type, SourceType, "source_type"))
        object.__setattr__(
            self, "temporal_basis", _enum(self.temporal_basis, TemporalBasis, "temporal_basis")
        )
        _optional_text(self.source_id, "source_id")
        object.__setattr__(self, "revision_sha", _sha(self.revision_sha, "revision_sha"))
        for field in ("created_time", "updated_time", "event_time", "author_time",
                      "committer_time", "merged_time", "retrieved_time"):
            object.__setattr__(self, field, _timestamp(getattr(self, field), field))
        _optional_text(self.relevant_span, "relevant_span")
        _optional_text(self.version_uncertainty, "version_uncertainty")
        if self.temporal_basis is TemporalBasis.UNKNOWN and self.event_time is not None:
            raise ValidationError("event_time must be None when temporal_basis is UNKNOWN")
        if self.temporal_basis is not TemporalBasis.UNKNOWN and self.event_time is None:
            raise ValidationError("event_time is required for a known temporal_basis")

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "EvidenceArtifact":
        data = dict(_mapping(value))
        data["source_type"] = _enum(data.get("source_type"), SourceType, "source_type")
        data["temporal_basis"] = _enum(
            data.get("temporal_basis"), TemporalBasis, "temporal_basis"
        )
        return _construct(cls, data)


@dataclass(frozen=True)
class EvidenceRelation:
    annotation_id: str
    annotation_unit_id: str
    case_id: str
    assumption_id: str
    evidence_id: str
    search_id: str
    evidence_bundle_id: str
    temporal_eligibility: TemporalEligibility
    relation_label: EvidenceRelationLabel
    rationale: str
    annotator_id: str
    guideline_version: str
    relevant_source_span: str | None = None

    def __post_init__(self) -> None:
        for field in ("annotation_id", "annotation_unit_id", "case_id", "assumption_id",
                      "evidence_id", "search_id", "evidence_bundle_id", "rationale",
                      "annotator_id", "guideline_version"):
            _required_text(getattr(self, field), field)
        object.__setattr__(
            self,
            "temporal_eligibility",
            _enum(self.temporal_eligibility, TemporalEligibility, "temporal_eligibility"),
        )
        object.__setattr__(
            self,
            "relation_label",
            _enum(self.relation_label, EvidenceRelationLabel, "relation_label"),
        )
        _optional_text(self.relevant_source_span, "relevant_source_span")

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "EvidenceRelation":
        data = dict(_mapping(value))
        data["temporal_eligibility"] = _enum(
            data.get("temporal_eligibility"),
            TemporalEligibility,
            "temporal_eligibility",
        )
        data["relation_label"] = _enum(
            data.get("relation_label"),
            EvidenceRelationLabel,
            "relation_label",
        )
        return _construct(cls, data)

    def to_dict(self) -> dict[str, Any]:
        return _serialize(asdict(self))


@dataclass(frozen=True)
class SearchOutcome:
    search_id: str
    case_id: str
    assumption_id: str
    evidence_bundle_id: str
    cutoff_time: datetime | None
    cutoff_basis: CutoffBasis
    snapshot_sha: str
    artifact_classes: tuple[SourceType, ...]
    search_query_or_path: str
    tool_version: str
    search_started_utc: datetime | None
    search_completed_utc: datetime | None
    retrieval_outcome: RetrievalOutcome
    returned_count: int | None = None
    failure_or_exclusion_reason: str | None = None

    def __post_init__(self) -> None:
        for field in ("search_id", "case_id", "assumption_id", "evidence_bundle_id",
                      "search_query_or_path", "tool_version"):
            _required_text(getattr(self, field), field)
        object.__setattr__(self, "cutoff_time", _timestamp(self.cutoff_time, "cutoff_time"))
        object.__setattr__(
            self, "cutoff_basis", _enum(self.cutoff_basis, CutoffBasis, "cutoff_basis")
        )
        object.__setattr__(
            self, "snapshot_sha", _sha(self.snapshot_sha, "snapshot_sha", required=True)
        )
        object.__setattr__(
            self,
            "artifact_classes",
            _enum_tuple(self.artifact_classes, SourceType, "artifact_classes"),
        )
        if not self.artifact_classes:
            raise ValidationError("artifact_classes must not be empty")
        object.__setattr__(
            self, "search_started_utc", _timestamp(self.search_started_utc, "search_started_utc")
        )
        object.__setattr__(
            self,
            "search_completed_utc",
            _timestamp(self.search_completed_utc, "search_completed_utc"),
        )
        object.__setattr__(
            self,
            "retrieval_outcome",
            _enum(self.retrieval_outcome, RetrievalOutcome, "retrieval_outcome"),
        )
        if self.returned_count is not None and (
            not isinstance(self.returned_count, int) or isinstance(self.returned_count, bool)
            or self.returned_count < 0
        ):
            raise ValidationError("returned_count must be a nonnegative integer or None")
        _optional_text(self.failure_or_exclusion_reason, "failure_or_exclusion_reason")
        if self.cutoff_basis is CutoffBasis.UNKNOWN and self.cutoff_time is not None:
            raise ValidationError("cutoff_time must be None when cutoff_basis is UNKNOWN")
        if self.cutoff_basis is not CutoffBasis.UNKNOWN and self.cutoff_time is None:
            raise ValidationError("cutoff_time is required for a known cutoff_basis")
        if (
            self.search_started_utc is not None
            and self.search_completed_utc is not None
            and self.search_completed_utc < self.search_started_utc
        ):
            raise ValidationError("search_completed_utc cannot precede search_started_utc")
        if self.retrieval_outcome is RetrievalOutcome.NO_EVIDENCE_FOUND and self.returned_count not in (0,):
            raise ValidationError("NO_EVIDENCE_FOUND requires returned_count=0")
        if self.retrieval_outcome is RetrievalOutcome.COMPLETED_WITH_RESULTS and (
            self.returned_count is None or self.returned_count < 1
        ):
            raise ValidationError("COMPLETED_WITH_RESULTS requires a positive returned_count")

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "SearchOutcome":
        data = dict(_mapping(value))
        data["cutoff_basis"] = _enum(
            data.get("cutoff_basis"), CutoffBasis, "cutoff_basis"
        )
        data["artifact_classes"] = tuple(
            _enum(item, SourceType, "artifact_classes")
            for item in data.get("artifact_classes", ())
        )
        data["retrieval_outcome"] = _enum(
            data.get("retrieval_outcome"),
            RetrievalOutcome,
            "retrieval_outcome",
        )
        return _construct(cls, data)

    def to_dict(self) -> dict[str, Any]:
        return _serialize(asdict(self))


@dataclass(frozen=True)
class EvidenceBundle:
    evidence_bundle_id: str
    assumption: Assumption
    evidence: tuple[EvidenceArtifact, ...]
    relations: tuple[EvidenceRelation, ...]
    search_outcomes: tuple[SearchOutcome, ...]
    cutoff_time: datetime | None
    cutoff_basis: CutoffBasis
    snapshot_sha: str
    rationale: str
    provenance: str
    aggregate_status: AggregateStatus | None = None

    def __post_init__(self) -> None:
        _required_text(self.evidence_bundle_id, "evidence_bundle_id")
        if not isinstance(self.assumption, Assumption):
            raise ValidationError("assumption must be an Assumption")
        object.__setattr__(
            self, "evidence", _tuple_of(self.evidence, EvidenceArtifact, "evidence")
        )
        object.__setattr__(
            self, "relations", _tuple_of(self.relations, EvidenceRelation, "relations")
        )
        object.__setattr__(
            self,
            "search_outcomes",
            _tuple_of(self.search_outcomes, SearchOutcome, "search_outcomes"),
        )
        object.__setattr__(self, "cutoff_time", _timestamp(self.cutoff_time, "cutoff_time"))
        object.__setattr__(
            self, "cutoff_basis", _enum(self.cutoff_basis, CutoffBasis, "cutoff_basis")
        )
        object.__setattr__(
            self, "snapshot_sha", _sha(self.snapshot_sha, "snapshot_sha", required=True)
        )
        _required_text(self.rationale, "rationale")
        _required_text(self.provenance, "provenance")
        if self.cutoff_basis is CutoffBasis.UNKNOWN and self.cutoff_time is not None:
            raise ValidationError("cutoff_time must be None when cutoff_basis is UNKNOWN")
        if self.cutoff_basis is not CutoffBasis.UNKNOWN and self.cutoff_time is None:
            raise ValidationError("cutoff_time is required for a known cutoff_basis")
        evidence_ids = {item.evidence_id for item in self.evidence}
        if len(evidence_ids) != len(self.evidence):
            raise ValidationError("evidence_id values must be unique within the bundle")
        search_ids = {item.search_id for item in self.search_outcomes}
        if len(search_ids) != len(self.search_outcomes):
            raise ValidationError("search_id values must be unique within the bundle")
        annotation_ids = {item.annotation_id for item in self.relations}
        if len(annotation_ids) != len(self.relations):
            raise ValidationError("annotation_id values must be unique within the bundle")
        relation_ids = {item.evidence_id for item in self.relations}
        if not relation_ids <= evidence_ids:
            raise ValidationError("every relation must reference evidence in the bundle")
        if any(item.assumption_id != self.assumption.assumption_id for item in self.relations):
            raise ValidationError("every relation must reference the bundle assumption")
        if any(item.case_id != self.assumption.case_id for item in self.relations):
            raise ValidationError("every relation must reference the bundle case")
        if any(item.evidence_bundle_id != self.evidence_bundle_id for item in self.relations):
            raise ValidationError("relations must reference the bundle")
        if any(item.search_id not in search_ids for item in self.relations):
            raise ValidationError("every relation must reference a search in the bundle")
        evidence_by_id = {item.evidence_id: item for item in self.evidence}
        if any(
            evidence_by_id[item.evidence_id].search_id != item.search_id
            for item in self.relations
        ):
            raise ValidationError("relation search_id must match the evidence search_id")
        if any(item.assumption_id != self.assumption.assumption_id for item in self.search_outcomes):
            raise ValidationError("every search outcome must reference the bundle assumption")
        if any(item.case_id != self.assumption.case_id for item in self.search_outcomes):
            raise ValidationError("every search outcome must reference the bundle case")
        if any(item.evidence_bundle_id != self.evidence_bundle_id for item in self.search_outcomes):
            raise ValidationError("search outcomes must reference the bundle")
        if any(
            item.cutoff_basis is not self.cutoff_basis
            or item.cutoff_time != self.cutoff_time
            for item in self.search_outcomes
        ):
            raise ValidationError("search outcomes must use the bundle cutoff")
        if self.aggregate_status is not None:
            object.__setattr__(
                self,
                "aggregate_status",
                _enum(self.aggregate_status, AggregateStatus, "aggregate_status"),
            )

    def to_dict(self) -> dict[str, Any]:
        return _serialize(asdict(self))

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "EvidenceBundle":
        data = dict(_mapping(value))
        data["assumption"] = Assumption.from_dict(data.get("assumption"))
        data["evidence"] = tuple(
            EvidenceArtifact.from_dict(item) for item in data.get("evidence", ())
        )
        data["relations"] = tuple(
            EvidenceRelation.from_dict(item) for item in data.get("relations", ())
        )
        data["search_outcomes"] = tuple(
            SearchOutcome.from_dict(item)
            for item in data.get("search_outcomes", ())
        )
        data["cutoff_basis"] = _enum(
            data.get("cutoff_basis"), CutoffBasis, "cutoff_basis"
        )
        data["aggregate_status"] = (
            None
            if data.get("aggregate_status") is None
            else _enum(data.get("aggregate_status"), AggregateStatus, "aggregate_status")
        )
        return _construct(cls, data)

    @classmethod
    def from_json(cls, value: str) -> "EvidenceBundle":
        try:
            decoded = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValidationError("bundle JSON is invalid") from exc
        return cls.from_dict(decoded)
