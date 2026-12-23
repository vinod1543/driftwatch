"""Persistent execution records; no credentials or model-provider behavior."""

from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(UTC)


def aware(value: datetime) -> datetime:
    return value.replace(tzinfo=value.tzinfo or UTC).astimezone(UTC)


def iso(value: datetime | None) -> str | None:
    return None if value is None else aware(value).isoformat()


class Base(DeclarativeBase):
    pass


class Job(Base):
    __tablename__ = "assessment_jobs"
    __table_args__ = (
        UniqueConstraint("workspace_id", "idempotency_key", name="uq_job_idempotency"),
        Index("ix_job_claim", "status", "lease_until", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(100), index=True)
    idempotency_key: Mapped[str] = mapped_column(String(128))
    request_hash: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict] = mapped_column(JSON)
    kind: Mapped[str] = mapped_column(String(50), default="offline_assessment")
    status: Mapped[str] = mapped_column(String(20), default="QUEUED")
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    attempt_limit: Mapped[int] = mapped_column(Integer, default=3)
    last_replay_attempt: Mapped[int | None] = mapped_column(Integer, nullable=True)
    run_after: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    lease_token: Mapped[str | None] = mapped_column(String(64), nullable=True)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    def public(self, *, include_input: bool = False) -> dict:
        record = {
            "id": self.id,
            "status": self.status,
            "kind": self.kind,
            "attempts": self.attempts,
            "attempt_limit": self.attempt_limit,
            "run_after": iso(self.run_after),
            "created_at": iso(self.created_at),
            "updated_at": iso(self.updated_at),
            "request_hash": self.request_hash,
            "result": self.result,
            "error": None
            if self.error_code is None
            else {"code": self.error_code, "message": self.error_message},
        }
        if include_input:
            record["input"] = self.payload
        elif self.kind == "local_repository_import" and self.result:
            record["result"] = {
                key: self.result[key]
                for key in (
                    "schema_version",
                    "input_kind",
                    "repository_id",
                    "snapshot_sha",
                    "review_state",
                    "aggregate_status",
                    "coverage",
                )
            }
        elif not include_input and self.kind == "reviewed_source_assessment" and self.result:
            record["result"] = {
                key: self.result[key]
                for key in (
                    "schema_version",
                    "state",
                    "aggregate_status",
                    "blocking_reasons",
                    "knowledge_as_of",
                    "review_sequence",
                    "temporal_scope",
                )
            }
        elif not include_input and self.kind == "local_source_lineage" and self.result:
            record["result"] = {
                key: self.result[key]
                for key in (
                    "schema_version",
                    "previous_snapshot_sha",
                    "target_snapshot_sha",
                    "history_relation",
                    "counts",
                )
            }
        return record


class JobAttempt(Base):
    __tablename__ = "job_attempts"
    __table_args__ = (UniqueConstraint("job_id", "number", name="uq_job_attempt_number"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    job_id: Mapped[str] = mapped_column(
        ForeignKey("assessment_jobs.id", ondelete="CASCADE"), index=True
    )
    workspace_id: Mapped[str] = mapped_column(String(100), index=True)
    number: Mapped[int] = mapped_column(Integer)
    state: Mapped[str] = mapped_column(String(20))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    heartbeat_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(80), nullable=True)


class Schedule(Base):
    __tablename__ = "execution_schedules"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(100), index=True)
    name: Mapped[str] = mapped_column(String(100))
    payload: Mapped[dict] = mapped_column(JSON)
    request_hash: Mapped[str] = mapped_column(String(64))
    interval_seconds: Mapped[int] = mapped_column(Integer)
    catch_up_seconds: Mapped[int] = mapped_column(Integer)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    next_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ScheduleWindow(Base):
    __tablename__ = "schedule_windows"
    __table_args__ = (UniqueConstraint("schedule_id", "scheduled_for", name="uq_schedule_window"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(100), index=True)
    schedule_id: Mapped[str] = mapped_column(
        ForeignKey("execution_schedules.id", ondelete="CASCADE"), index=True
    )
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    through: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    disposition: Mapped[str] = mapped_column(String(20))
    slot_count: Mapped[int] = mapped_column(Integer, default=1)
    job_id: Mapped[str | None] = mapped_column(
        ForeignKey("assessment_jobs.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class OutboxEvent(Base):
    __tablename__ = "execution_outbox"
    __table_args__ = (UniqueConstraint("workspace_id", "dedupe_key", name="uq_outbox_dedupe"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(100), index=True)
    job_id: Mapped[str] = mapped_column(
        ForeignKey("assessment_jobs.id", ondelete="CASCADE"), index=True
    )
    dedupe_key: Mapped[str] = mapped_column(String(200))
    event_type: Mapped[str] = mapped_column(String(80))
    payload: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20), default="PENDING", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    attempt_limit: Mapped[int] = mapped_column(Integer, default=3)
    last_replay_attempt: Mapped[int | None] = mapped_column(Integer, nullable=True)
    run_after: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    lease_token: Mapped[str | None] = mapped_column(String(64), nullable=True)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(80), nullable=True)


class DeliveryReceipt(Base):
    __tablename__ = "local_delivery_receipts"
    event_id: Mapped[str] = mapped_column(
        ForeignKey("execution_outbox.id", ondelete="CASCADE"), primary_key=True
    )
    workspace_id: Mapped[str] = mapped_column(String(100), index=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ProcessHeartbeat(Base):
    __tablename__ = "process_heartbeats"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(100), index=True)
    role: Mapped[str] = mapped_column(String(30))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    state: Mapped[str] = mapped_column(String(20))


class ReviewRecord(Base):
    """Append-only source interpretations, original reviews and resolutions."""

    __tablename__ = "source_review_records"
    __table_args__ = (
        UniqueConstraint("workspace_id", "idempotency_key", name="uq_review_request"),
        UniqueConstraint("import_job_id", "sequence_number", name="uq_review_sequence"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(100), index=True)
    import_job_id: Mapped[str] = mapped_column(
        ForeignKey("assessment_jobs.id", ondelete="CASCADE"), index=True
    )
    claim_id: Mapped[str | None] = mapped_column(
        ForeignKey("source_review_records.id", ondelete="CASCADE"), nullable=True, index=True
    )
    kind: Mapped[str] = mapped_column(String(20))
    sequence_number: Mapped[int] = mapped_column(Integer)
    actor_label: Mapped[str] = mapped_column(String(100))
    idempotency_key: Mapped[str] = mapped_column(String(128))
    request_hash: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class RuntimeAssumption(Base):
    """An assumption taken from an ADR, tracked against runtime evidence."""

    __tablename__ = "runtime_assumptions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(100), index=True)
    text: Mapped[str] = mapped_column(Text)
    source_title: Mapped[str] = mapped_column(String(300))
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    service: Mapped[str] = mapped_column(String(100))
    environment: Mapped[str] = mapped_column(String(100))
    context: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RuntimeCheckSpec(Base):
    """One versioned interpretation (ACS) of an assumption; humans approve before monitoring."""

    __tablename__ = "runtime_check_specs"
    __table_args__ = (
        Index("ix_spec_assumption", "assumption_id", "version"),
        UniqueConstraint("assumption_id", "version", name="uq_spec_version"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(100), index=True)
    assumption_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("runtime_assumptions.id", ondelete="CASCADE")
    )
    version: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20))  # DRAFT|APPROVED|RETIRED|NOT_CHECKABLE|INVALID
    origin: Mapped[str] = mapped_column(String(120))
    spec: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # How often the monitor evaluates this check once approved (seconds).
    interval_seconds: Mapped[int] = mapped_column(Integer, default=60)


class RuntimeVerdict(Base):
    """One evaluation of an approved spec; ``changed`` marks a status transition (alert)."""

    __tablename__ = "runtime_verdicts"
    __table_args__ = (Index("ix_verdict_spec_time", "spec_id", "evaluated_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(100), index=True)
    spec_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("runtime_check_specs.id", ondelete="CASCADE")
    )
    assumption_id: Mapped[str] = mapped_column(String(36), index=True)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(String(60))
    previous_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    changed: Mapped[bool] = mapped_column(Boolean, default=False)
    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    detail: Mapped[dict] = mapped_column(JSON)


class RuntimeRecovery(Base):
    """Historical reassessment, independent of scheduled monitoring and alerts."""

    __tablename__ = "runtime_recoveries"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    verdict_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("runtime_verdicts.id", ondelete="CASCADE"), index=True
    )
    requested_by: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    result: Mapped[dict] = mapped_column(JSON)


class RuntimeDecisionReview(Base):
    """An append-only human decision linked to the exact evidence reviewed."""

    __tablename__ = "runtime_decision_reviews"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    verdict_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("runtime_verdicts.id", ondelete="CASCADE"), index=True
    )
    reviewed_by: Mapped[str] = mapped_column(String(100))
    outcome: Mapped[str] = mapped_column(String(24))
    rationale: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class GitHubRepository(Base):
    """A GitHub repository connected read-only for ADR discovery."""

    __tablename__ = "github_repositories"
    __table_args__ = (UniqueConstraint("workspace_id", "owner", "name", name="uq_github_repo"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(100), index=True)
    owner: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(100))
    default_branch: Mapped[str | None] = mapped_column(String(200), nullable=True)
    last_commit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class GitHubAdrDocument(Base):
    """One ADR file as seen at the repository's last synced commit."""

    __tablename__ = "github_adr_documents"
    __table_args__ = (UniqueConstraint("repo_id", "path", name="uq_github_adr_path"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    repo_id: Mapped[str] = mapped_column(String(36), ForeignKey("github_repositories.id", ondelete="CASCADE"))
    path: Mapped[str] = mapped_column(String(1000))
    commit: Mapped[str] = mapped_column(String(64))
    blob_sha: Mapped[str] = mapped_column(String(64))
    change: Mapped[str] = mapped_column(String(20))  # NEW|CHANGED|UNCHANGED|DELETED
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class UserAccount(Base):
    """A person who can sign in to the web app (passwords stored only as scrypt hashes)."""

    __tablename__ = "user_accounts"
    __table_args__ = (UniqueConstraint("workspace_id", "email", name="uq_user_email"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(100), index=True)
    email: Mapped[str] = mapped_column(String(254))
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class UserSession(Base):
    """A signed-in browser session; only the SHA-256 of the cookie token is stored."""

    __tablename__ = "user_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("user_accounts.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
