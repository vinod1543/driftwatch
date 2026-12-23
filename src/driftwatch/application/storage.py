"""Transactional queue with bounded retries, attempt history and fencing."""

import secrets
from dataclasses import dataclass
from datetime import timedelta
from uuid import uuid4

from sqlalchemy import and_, create_engine, event, func, or_, select, text
from sqlalchemy.orm import Session

from .config import Settings
from .contracts import AssessmentInput
from .models import Base as Base
from .models import Job as Job
from .models import JobAttempt, OutboxEvent, aware, iso, utcnow

REVISION = "0009_evidence_recovery"


class IdempotencyConflict(Exception):
    pass


class CapacityExceeded(Exception):
    pass


class JobStateConflict(Exception):
    pass


@dataclass(frozen=True)
class ClaimedJob:
    id: str
    token: str
    payload: dict
    kind: str = "offline_assessment"
    number: int = 0


def lock_workspace(session: Session, workspace: str) -> None:
    """Short transaction lock; never held while handlers/network work run."""
    if session.bind.dialect.name == "sqlite":
        session.execute(text("BEGIN IMMEDIATE"))
    else:
        session.execute(text("SET LOCAL lock_timeout = '3s'"))
        session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
            {"key": "queue:" + workspace},
        )


def new_job(
    settings: Settings, payload, key: str, *, now=None, run_after=None, kind="offline_assessment"
) -> Job:
    now = now or utcnow()
    return Job(
        id=str(uuid4()),
        workspace_id=settings.workspace_id,
        idempotency_key=key,
        request_hash=payload.fingerprint(),
        payload=payload.model_dump(mode="json"),
        kind=kind,
        status="QUEUED",
        attempts=0,
        attempt_limit=settings.max_attempts,
        run_after=run_after or now,
        created_at=now,
        updated_at=now,
    )


class JobStore:
    def __init__(self, settings: Settings):
        self.settings = settings
        args = (
            {"check_same_thread": False, "timeout": 15}
            if settings.database_url.startswith("sqlite:")
            else {
                "connect_timeout": 5,
                "options": "-c statement_timeout=10000 -c lock_timeout=3000",
            }
        )
        self.engine = create_engine(settings.database_url, pool_pre_ping=True, connect_args=args)
        if self.engine.dialect.name == "sqlite":

            @event.listens_for(self.engine, "connect")
            def foreign_keys(connection, record):
                connection.execute("PRAGMA foreign_keys=ON")

    def close(self) -> None:
        self.engine.dispose()

    def ready(self) -> bool:
        with self.engine.connect() as connection:
            return (
                connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
                == REVISION
            )

    def pending_count(self, session: Session) -> int:
        return session.scalar(
            select(func.count())
            .select_from(Job)
            .where(
                Job.workspace_id == self.settings.workspace_id,
                Job.status.in_(["QUEUED", "RUNNING", "RETRY_WAIT"]),
            )
        )

    def enqueue(self, payload: AssessmentInput, key: str) -> tuple[dict, bool]:
        return self._enqueue(payload, key, "offline_assessment")

    def enqueue_repository(self, payload) -> tuple[dict, bool]:
        return self._enqueue(
            payload, "repository:" + payload.fingerprint(), "local_repository_import"
        )

    def enqueue_reviewed_assessment(self, payload):
        return self._enqueue(
            payload, "reviewed:" + payload.fingerprint(), "reviewed_source_assessment"
        )

    def enqueue_lineage(self, payload):
        return self._enqueue(payload, "lineage:" + payload.fingerprint(), "local_source_lineage")

    def _enqueue(self, payload, key, kind) -> tuple[dict, bool]:
        with Session(self.engine) as session, session.begin():
            lock_workspace(session, self.settings.workspace_id)
            old = session.scalar(
                select(Job).where(
                    Job.workspace_id == self.settings.workspace_id, Job.idempotency_key == key
                )
            )
            if old:
                if old.request_hash != payload.fingerprint() or old.kind != kind:
                    raise IdempotencyConflict
                return old.public(include_input=True), False
            if self.pending_count(session) >= self.settings.max_queued_jobs:
                raise CapacityExceeded
            job = new_job(self.settings, payload, key, kind=kind)
            session.add(job)
            session.flush()
            return job.public(include_input=True), True

    def get(self, job_id: str) -> dict | None:
        with Session(self.engine) as session:
            job = session.scalar(
                select(Job).where(Job.id == job_id, Job.workspace_id == self.settings.workspace_id)
            )
            return None if job is None else job.public(include_input=True)

    def recent(self, limit: int = 25, kind: str | None = None) -> list[dict]:
        with Session(self.engine) as session:
            return [
                j.public()
                for j in session.scalars(
                    select(Job)
                    .where(
                        Job.workspace_id == self.settings.workspace_id,
                        *([Job.kind == kind] if kind else []),
                    )
                    .order_by(Job.created_at.desc(), Job.id.desc())
                    .limit(limit)
                )
            ]

    def _attempt_end(self, session: Session, job: Job, state: str, code: str | None, now) -> None:
        attempt = session.scalar(
            select(JobAttempt).where(JobAttempt.job_id == job.id, JobAttempt.number == job.attempts)
        )
        if attempt is not None and attempt.state == "RUNNING":
            attempt.state, attempt.error_code, attempt.finished_at = state, code, now

    def _append_terminal_event(self, session: Session, job: Job, now) -> None:
        session.add(
            OutboxEvent(
                id=str(uuid4()),
                workspace_id=job.workspace_id,
                job_id=job.id,
                dedupe_key=f"{job.id}:{job.attempts}:{job.status}",
                event_type=(
                    {
                        "local_repository_import": "repository.import.",
                        "reviewed_source_assessment": "reviewed.assessment.",
                        "local_source_lineage": "source.lineage.",
                    }.get(job.kind, "assessment.")
                )
                + job.status.lower(),
                payload={
                    "schema_version": "execution-event-v1",
                    "job_id": job.id,
                    "job_kind": job.kind,
                    "status": job.status,
                    "attempt": job.attempts,
                    "request_hash": job.request_hash,
                    "result": job.result,
                    "error_code": job.error_code,
                    "recorded_at": iso(now),
                },
                status="PENDING",
                attempts=0,
                attempt_limit=self.settings.max_attempts,
                run_after=now,
                created_at=now,
            )
        )

    def claim(self) -> ClaimedJob | None:
        with Session(self.engine) as session, session.begin():
            lock_workspace(session, self.settings.workspace_id)
            now = utcnow()
            eligible = or_(
                and_(Job.status.in_(["QUEUED", "RETRY_WAIT"]), Job.run_after <= now),
                and_(Job.status == "RUNNING", Job.lease_until <= now),
            )
            exhausted = session.scalars(
                select(Job)
                .where(
                    Job.workspace_id == self.settings.workspace_id,
                    eligible,
                    Job.attempts >= Job.attempt_limit,
                )
                .with_for_update(skip_locked=True)
                .limit(25)
            ).all()
            for job in exhausted:
                self._attempt_end(session, job, "LEASE_EXPIRED", "LEASE_EXPIRED", now)
                job.status, job.error_code = "FAILED", "ATTEMPTS_EXHAUSTED"
                job.error_message, job.updated_at = "Execution attempt limit reached", now
                job.lease_token, job.lease_until = None, None
                self._append_terminal_event(session, job, now)
            session.flush()
            running = session.scalar(
                select(func.count())
                .select_from(Job)
                .where(
                    Job.workspace_id == self.settings.workspace_id,
                    Job.status == "RUNNING",
                    Job.lease_until > now,
                )
            )
            if running >= self.settings.max_running_jobs:
                return None
            job = session.scalar(
                select(Job)
                .where(
                    Job.workspace_id == self.settings.workspace_id,
                    eligible,
                    Job.attempts < Job.attempt_limit,
                )
                .order_by(Job.created_at, Job.id)
                .with_for_update(skip_locked=True)
                .limit(1)
            )
            if job is None:
                return None
            if job.status == "RUNNING":
                self._attempt_end(session, job, "LEASE_EXPIRED", "LEASE_EXPIRED", now)
            job.attempts += 1
            job.status, job.lease_token = "RUNNING", secrets.token_hex(24)
            job.lease_until, job.updated_at = (
                now + timedelta(seconds=self.settings.lease_seconds),
                now,
            )
            job.error_code, job.error_message = None, None
            session.add(
                JobAttempt(
                    id=str(uuid4()),
                    job_id=job.id,
                    workspace_id=job.workspace_id,
                    number=job.attempts,
                    state="RUNNING",
                    started_at=now,
                    heartbeat_at=now,
                )
            )
            return ClaimedJob(job.id, job.lease_token, job.payload, job.kind, job.attempts)

    def _owned_claim(self, session: Session, claim: ClaimedJob) -> Job | None:
        job = session.scalar(
            select(Job)
            .where(
                Job.id == claim.id,
                Job.workspace_id == self.settings.workspace_id,
                Job.status == "RUNNING",
                Job.lease_token == claim.token,
            )
            .with_for_update()
        )
        return job if job is not None and aware(job.lease_until) > utcnow() else None

    def renew(self, claim: ClaimedJob) -> bool:
        with Session(self.engine) as session, session.begin():
            job = self._owned_claim(session, claim)
            if job is None:
                return False
            now = utcnow()
            job.lease_until = now + timedelta(seconds=self.settings.lease_seconds)
            attempt = session.scalar(
                select(JobAttempt).where(
                    JobAttempt.job_id == job.id, JobAttempt.number == job.attempts
                )
            )
            if attempt is not None:
                attempt.heartbeat_at = now
            return True

    def finish(
        self,
        claim: ClaimedJob,
        *,
        result: dict | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
    ) -> bool:
        if (result is None) == (error_code is None):
            raise ValueError("Provide exactly one successful result or failure code")
        with Session(self.engine) as session, session.begin():
            job = self._owned_claim(session, claim)
            if job is None:
                return False
            now = utcnow()
            job.status = "SUCCEEDED" if error_code is None else "FAILED"
            job.result, job.error_code, job.error_message = result, error_code, error_message
            job.lease_token, job.lease_until, job.updated_at = None, None, now
            self._attempt_end(session, job, job.status, error_code, now)
            self._append_terminal_event(session, job, now)
            return True

    def retry(
        self, claim: ClaimedJob, *, delay_seconds: float, code: str = "TRANSIENT_FAILURE"
    ) -> bool:
        with Session(self.engine) as session, session.begin():
            job = self._owned_claim(session, claim)
            if job is None:
                return False
            now = utcnow()
            terminal = job.attempts >= job.attempt_limit
            job.status = "FAILED" if terminal else "RETRY_WAIT"
            job.error_code = "ATTEMPTS_EXHAUSTED" if terminal else code
            job.error_message = "Transient processing failed; bounded retry policy applies"
            job.result = None
            job.run_after = now + timedelta(
                seconds=max(0, min(delay_seconds, self.settings.retry_max_seconds))
            )
            job.updated_at, job.lease_token, job.lease_until = now, None, None
            self._attempt_end(session, job, job.status, job.error_code, now)
            if terminal:
                self._append_terminal_event(session, job, now)
            return True

    def replay(self, job_id: str, expected_attempt: int) -> dict | None:
        with Session(self.engine) as session, session.begin():
            lock_workspace(session, self.settings.workspace_id)
            job = session.scalar(
                select(Job)
                .where(Job.id == job_id, Job.workspace_id == self.settings.workspace_id)
                .with_for_update()
            )
            if job is None:
                return None
            if job.last_replay_attempt == expected_attempt:
                return job.public(include_input=True)
            if job.status != "FAILED" or job.attempts != expected_attempt:
                raise JobStateConflict
            if self.pending_count(session) >= self.settings.max_queued_jobs:
                raise CapacityExceeded
            job.last_replay_attempt = expected_attempt
            job.attempt_limit = job.attempts + self.settings.max_attempts
            job.status, job.run_after, job.updated_at = "QUEUED", utcnow(), utcnow()
            job.error_code, job.error_message = None, None
            return job.public(include_input=True)

    def attempts(self, job_id: str) -> list[dict] | None:
        if self.get(job_id) is None:
            return None
        with Session(self.engine) as session:
            return [
                {
                    "number": a.number,
                    "state": a.state,
                    "started_at": iso(a.started_at),
                    "heartbeat_at": iso(a.heartbeat_at),
                    "finished_at": iso(a.finished_at),
                    "error_code": a.error_code,
                }
                for a in session.scalars(
                    select(JobAttempt)
                    .where(
                        JobAttempt.job_id == job_id,
                        JobAttempt.workspace_id == self.settings.workspace_id,
                    )
                    .order_by(JobAttempt.number)
                )
            ]
