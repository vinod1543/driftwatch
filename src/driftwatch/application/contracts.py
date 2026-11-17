"""Versioned HTTP envelope; historical CSV/domain contracts stay unchanged."""

import hashlib
import json
from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from driftwatch.domain import ValidationError
from driftwatch.workflow import assess_csv_rows

Row = dict[str, Annotated[str, Field(max_length=16000)]]


class AssessmentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["offline-assessment-request-v1"] = "offline-assessment-request-v1"
    input_kind: Literal["SYNTHETIC_ENGINEERING_FIXTURE"]
    assumption: Row
    searches: list[Row] = Field(max_length=100)
    evidence: list[Row] = Field(max_length=500)
    annotations: list[Row] = Field(max_length=500)
    knowledge_as_of: AwareDatetime
    evidence_available_at: dict[str, AwareDatetime]
    rationale: str = Field(min_length=1, max_length=2000)
    provenance: str = Field(min_length=1, max_length=2000)
    evidence_bundle_id: str | None = Field(default=None, max_length=200)
    snapshot_sha: str | None = Field(default=None, pattern="^[0-9a-fA-F]{40}$")

    @model_validator(mode="after")
    def bounded_records(self) -> "AssessmentInput":
        if any(
            len(row) > 40
            for row in [
                self.assumption,
                *self.searches,
                *self.evidence,
                *self.annotations,
            ]
        ):
            raise ValueError("A record may not contain more than 40 fields")
        if any(
            len(key) > 100
            for row in [
                self.assumption,
                *self.searches,
                *self.evidence,
                *self.annotations,
            ]
            for key in row
        ):
            raise ValueError("Record field names must be at most 100 characters")
        if len(self.evidence_available_at) > 500:
            raise ValueError("At most 500 evidence availability timestamps are allowed")
        return self

    def fingerprint(self) -> str:
        canonical = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode()).hexdigest()

    def assess(self) -> dict:
        """Enforce the upper knowledge bound, then delegate to the v1 evaluator.

        These are declared fixture availability timestamps, not verified
        historical availability or a runtime/deployment assessment.
        """
        ids = [row.get("evidence_id") for row in self.evidence]
        if None in ids or len(ids) != len(set(ids)):
            raise ValidationError("Evidence IDs must be present and unique")
        if set(ids) != set(self.evidence_available_at):
            raise ValidationError("Each evidence item requires exactly one availability timestamp")
        for available in self.evidence_available_at.values():
            if available > self.knowledge_as_of:
                raise ValidationError("Evidence was not available at knowledge_as_of")
        for row in self.searches:
            completed = row.get("search_completed_utc", "")
            if completed and _instant(completed) > self.knowledge_as_of:
                raise ValidationError("Search completed after knowledge_as_of")
        for row in self.evidence:
            for field in ("event_time", "retrieved_time", "updated_time"):
                value = row.get(field, "")
                if value and _instant(value) > self.knowledge_as_of:
                    raise ValidationError(
                        "Evidence event/version/retrieval occurred after knowledge_as_of"
                    )
            event = row.get("event_time", "")
            if event and self.evidence_available_at[row["evidence_id"]] < _instant(event):
                raise ValidationError("Evidence availability predates its event")
        result = assess_csv_rows(
            self.assumption,
            self.searches,
            self.evidence,
            self.annotations,
            rationale=self.rationale,
            provenance=self.provenance,
            evidence_bundle_id=self.evidence_bundle_id,
            snapshot_sha=self.snapshot_sha,
        )
        return {
            **result.to_dict(),
            "input_kind": self.input_kind,
            "knowledge_as_of": self.knowledge_as_of.astimezone(UTC).isoformat(),
            "time_policy": "declared-availability-upper-bound-v1",
            "cutoff_semantics": "lower_decision_boundary",
            "assessment_mode": "OFFLINE_ANNOTATED_EVIDENCE",
        }


def _instant(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("timezone missing")
        return parsed
    except ValueError as exc:
        raise ValidationError("Evidence timestamps must be timezone-aware ISO 8601") from exc
