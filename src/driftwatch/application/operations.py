"""Bounded schedule materialization and leased transactional-outbox delivery."""

import math
import secrets
from dataclasses import dataclass
from datetime import timedelta
from uuid import uuid4

from sqlalchemy import and_, func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from .contracts import AssessmentInput
from .models import (
    DeliveryReceipt,
    Job,
    OutboxEvent,
    ProcessHeartbeat,
    Schedule,
    ScheduleWindow,
    aware,
    iso,
    utcnow,
)
from .storage import JobStateConflict, JobStore, lock_workspace, new_job


@dataclass(frozen=True)
class EventClaim:
    id: str
    token: str
    event_type: str
    payload: dict
    number: int


class Operations:
    def __init__(self, store: JobStore):
        self.store, self.settings, self.engine = store, store.settings, store.engine

    def create_schedule(
        self,
        name: str,
        payload: AssessmentInput,
        start_at,
        interval_seconds: int,
        catch_up_seconds: int,
    ) -> dict:
        if (
            not name.strip()
            or len(name) > 100
            or not 10 <= interval_seconds <= 86400
            or not 0 <= catch_up_seconds <= 604800
        ):
            raise ValueError("Invalid bounded schedule specification")
        schedule = Schedule(
            id=str(uuid4()),
            workspace_id=self.settings.workspace_id,
            name=name,
            payload=payload.model_dump(mode="json"),
            request_hash=payload.fingerprint(),
            interval_seconds=interval_seconds,
            catch_up_seconds=catch_up_seconds,
            enabled=True,
            next_due_at=aware(start_at),
            created_at=utcnow(),
        )
        with Session(self.engine) as session, session.begin():
            lock_workspace(session, self.settings.workspace_id)
            count = session.scalar(
                select(func.count())
                .select_from(Schedule)
                .where(Schedule.workspace_id == self.settings.workspace_id)
            )
            if count >= 100:
                raise ValueError("The local workspace schedule limit is 100")
            session.add(schedule)
            session.flush()
            return self._schedule_public(schedule)

    @staticmethod
    def _schedule_public(schedule: Schedule) -> dict:
        return {
            "id": schedule.id,
            "name": schedule.name,
            "request_hash": schedule.request_hash,
            "interval_seconds": schedule.interval_seconds,
            "catch_up_seconds": schedule.catch_up_seconds,
            "enabled": schedule.enabled,
            "next_due_at": iso(schedule.next_due_at),
            "created_at": iso(schedule.created_at),
            "spec_version": 1,
        }

    def schedules(self) -> list[dict]:
        with Session(self.engine) as session:
            return [
                self._schedule_public(s)
                for s in session.scalars(
                    select(Schedule)
                    .where(Schedule.workspace_id == self.settings.workspace_id)
                    .order_by(Schedule.created_at, Schedule.id)
                    .limit(100)
                )
            ]

    def set_enabled(self, schedule_id: str, enabled: bool) -> dict | None:
        with Session(self.engine) as session, session.begin():
            lock_workspace(session, self.settings.workspace_id)
            schedule = session.scalar(
                select(Schedule)
                .where(
                    Schedule.id == schedule_id, Schedule.workspace_id == self.settings.workspace_id
                )
                .with_for_update()
            )
            if schedule is None:
                return None
            schedule.enabled = enabled
            return self._schedule_public(schedule)

    def windows(self, schedule_id: str) -> list[dict] | None:
        with Session(self.engine) as session:
            exists = session.scalar(
                select(Schedule.id).where(
                    Schedule.id == schedule_id, Schedule.workspace_id == self.settings.workspace_id
                )
            )
            if exists is None:
                return None
            return [
                {
                    "scheduled_for": iso(w.scheduled_for),
                    "through": iso(w.through),
                    "disposition": w.disposition,
                    "slot_count": w.slot_count,
                    "job_id": w.job_id,
                }
                for w in session.scalars(
                    select(ScheduleWindow)
                    .where(
                        ScheduleWindow.schedule_id == schedule_id,
                        ScheduleWindow.workspace_id == self.settings.workspace_id,
                    )
                    .order_by(ScheduleWindow.scheduled_for.desc())
                    .limit(100)
                )
            ]

    def tick(self, *, now=None) -> int:
        now = aware(now or utcnow())
        made = 0
        with Session(self.engine) as session, session.begin():
            lock_workspace(session, self.settings.workspace_id)
            schedules = session.scalars(
                select(Schedule)
                .where(
                    Schedule.workspace_id == self.settings.workspace_id,
                    Schedule.enabled.is_(True),
                    Schedule.next_due_at <= now,
                )
                .order_by(Schedule.next_due_at, Schedule.id)
                .with_for_update(skip_locked=True)
                .limit(10)
            ).all()
            remaining = self.settings.max_queued_jobs - self.store.pending_count(session)
            for schedule in schedules:
                cursor = aware(schedule.next_due_at)
                step = timedelta(seconds=schedule.interval_seconds)
                cutoff = now - timedelta(seconds=schedule.catch_up_seconds)
                if cursor < cutoff:
                    skipped = math.ceil(
                        (cutoff - cursor).total_seconds() / schedule.interval_seconds
                    )
                    session.add(
                        ScheduleWindow(
                            id=str(uuid4()),
                            workspace_id=schedule.workspace_id,
                            schedule_id=schedule.id,
                            scheduled_for=cursor,
                            through=cursor + step * (skipped - 1),
                            disposition="GAP",
                            slot_count=skipped,
                            job_id=None,
                            created_at=now,
                        )
                    )
                    cursor += step * skipped
                for _ in range(self.settings.schedule_batch_size):
                    if cursor > now or remaining <= 0 or made >= 50:
                        break
                    payload = AssessmentInput.model_validate(schedule.payload)
                    job = new_job(
                        self.settings,
                        payload,
                        f"schedule:{schedule.id}:v1:{iso(cursor)}",
                        now=now,
                        run_after=cursor,
                    )
                    session.add(job)
                    session.flush()
                    session.add(
                        ScheduleWindow(
                            id=str(uuid4()),
                            workspace_id=schedule.workspace_id,
                            schedule_id=schedule.id,
                            scheduled_for=cursor,
                            through=cursor,
                            disposition="MATERIALIZED",
                            slot_count=1,
                            job_id=job.id,
                            created_at=now,
                        )
                    )
                    made += 1
                    remaining -= 1
                    cursor += step
                schedule.next_due_at = cursor
        return made

    def claim_event(self) -> EventClaim | None:
        with Session(self.engine) as session, session.begin():
            lock_workspace(session, self.settings.workspace_id)
            now = utcnow()
            eligible = or_(
                and_(
                    OutboxEvent.status.in_(["PENDING", "RETRY_WAIT"]), OutboxEvent.run_after <= now
                ),
                and_(OutboxEvent.status == "DELIVERING", OutboxEvent.lease_until <= now),
            )
            exhausted = session.scalars(
                select(OutboxEvent)
                .where(
                    OutboxEvent.workspace_id == self.settings.workspace_id,
                    eligible,
                    OutboxEvent.attempts >= OutboxEvent.attempt_limit,
                )
                .with_for_update(skip_locked=True)
                .limit(50)
            ).all()
            for item in exhausted:
                item.status, item.error_code = "DEAD_LETTER", "DELIVERY_ATTEMPTS_EXHAUSTED"
                item.lease_token, item.lease_until = None, None
            session.flush()
            item = session.scalar(
                select(OutboxEvent)
                .where(
                    OutboxEvent.workspace_id == self.settings.workspace_id,
                    eligible,
                    OutboxEvent.attempts < OutboxEvent.attempt_limit,
                )
                .order_by(OutboxEvent.created_at, OutboxEvent.id)
                .with_for_update(skip_locked=True)
                .limit(1)
            )
            if item is None:
                return None
            item.status, item.lease_token = "DELIVERING", secrets.token_hex(24)
            item.lease_until = now + timedelta(seconds=self.settings.lease_seconds)
            item.attempts += 1
            return EventClaim(
                item.id, item.lease_token, item.event_type, item.payload, item.attempts
            )

    def _owned_event(self, session: Session, claim: EventClaim) -> OutboxEvent | None:
        item = session.scalar(
            select(OutboxEvent)
            .where(
                OutboxEvent.id == claim.id,
                OutboxEvent.workspace_id == self.settings.workspace_id,
                OutboxEvent.status == "DELIVERING",
                OutboxEvent.lease_token == claim.token,
            )
            .with_for_update()
        )
        return item if item is not None and aware(item.lease_until) > utcnow() else None

    def renew_event(self, claim: EventClaim) -> bool:
        with Session(self.engine) as session, session.begin():
            item = self._owned_event(session, claim)
            if item is None:
                return False
            item.lease_until = utcnow() + timedelta(seconds=self.settings.lease_seconds)
            return True

    def record_receipt(self, claim: EventClaim) -> bool:
        with Session(self.engine) as session, session.begin():
            item = self._owned_event(session, claim)
            if item is None:
                return False
            insert = sqlite_insert if self.engine.dialect.name == "sqlite" else pg_insert
            session.execute(
                insert(DeliveryReceipt)
                .values(event_id=item.id, workspace_id=item.workspace_id, recorded_at=utcnow())
                .on_conflict_do_nothing(index_elements=["event_id"])
            )
            return True

    def acknowledge(self, claim: EventClaim) -> bool:
        with Session(self.engine) as session, session.begin():
            item = self._owned_event(session, claim)
            if item is None:
                return False
            item.status, item.delivered_at = "DELIVERED", utcnow()
            item.error_code, item.lease_token, item.lease_until = None, None, None
            return True

    def event_retry(
        self, claim: EventClaim, *, delay_seconds: float, permanent: bool = False
    ) -> bool:
        with Session(self.engine) as session, session.begin():
            item = self._owned_event(session, claim)
            if item is None:
                return False
            dead = permanent or item.attempts >= item.attempt_limit
            item.status = "DEAD_LETTER" if dead else "RETRY_WAIT"
            item.error_code = "DELIVERY_FAILED" if permanent else "DELIVERY_TRANSIENT_FAILURE"
            item.run_after = utcnow() + timedelta(
                seconds=max(0, min(delay_seconds, self.settings.retry_max_seconds))
            )
            item.lease_until, item.lease_token = None, None
            return True

    def replay_event(self, event_id: str, expected_attempt: int) -> dict | None:
        with Session(self.engine) as session, session.begin():
            item = session.scalar(
                select(OutboxEvent)
                .where(
                    OutboxEvent.id == event_id,
                    OutboxEvent.workspace_id == self.settings.workspace_id,
                )
                .with_for_update()
            )
            if item is None:
                return None
            if item.last_replay_attempt != expected_attempt:
                if item.status != "DEAD_LETTER" or item.attempts != expected_attempt:
                    raise JobStateConflict
                item.last_replay_attempt = expected_attempt
                item.status, item.error_code, item.run_after = "PENDING", None, utcnow()
                item.attempt_limit = item.attempts + self.settings.max_attempts
            return self._event_public(item)

    @staticmethod
    def _event_public(item: OutboxEvent) -> dict:
        return {
            "id": item.id,
            "job_id": item.job_id,
            "event_type": item.event_type,
            "status": item.status,
            "attempts": item.attempts,
            "attempt_limit": item.attempt_limit,
            "created_at": iso(item.created_at),
            "run_after": iso(item.run_after),
            "delivered_at": iso(item.delivered_at),
            "error_code": item.error_code,
        }

    def events(self, limit: int = 50) -> list[dict]:
        with Session(self.engine) as session:
            return [
                self._event_public(item)
                for item in session.scalars(
                    select(OutboxEvent)
                    .where(OutboxEvent.workspace_id == self.settings.workspace_id)
                    .order_by(OutboxEvent.created_at.desc(), OutboxEvent.id.desc())
                    .limit(limit)
                )
            ]

    def pulse(self, process_id: str, role: str, *, stopped: bool = False) -> None:
        now = utcnow()
        with Session(self.engine) as session, session.begin():
            record = session.scalar(
                select(ProcessHeartbeat).where(ProcessHeartbeat.id == process_id).with_for_update()
            )
            if record is None:
                record = ProcessHeartbeat(
                    id=process_id,
                    workspace_id=self.settings.workspace_id,
                    role=role,
                    started_at=now,
                    last_seen_at=now,
                    state="RUNNING",
                )
                session.add(record)
            if record.workspace_id != self.settings.workspace_id or record.role != role:
                raise JobStateConflict
            if record.state == "STOPPED" and not stopped:
                return
            record.last_seen_at, record.state = now, "STOPPED" if stopped else "RUNNING"

    def health(self) -> dict:
        now = utcnow()
        with Session(self.engine) as session:
            processes = [
                {
                    "id": p.id,
                    "role": p.role,
                    "last_seen_at": iso(p.last_seen_at),
                    "state": "STOPPED"
                    if p.state == "STOPPED"
                    else "ALIVE"
                    if now - aware(p.last_seen_at) < timedelta(seconds=15)
                    else "STALE",
                }
                for p in session.scalars(
                    select(ProcessHeartbeat)
                    .where(ProcessHeartbeat.workspace_id == self.settings.workspace_id)
                    .order_by(ProcessHeartbeat.last_seen_at.desc())
                    .limit(100)
                )
            ]
            jobs = dict(
                session.execute(
                    select(Job.status, func.count())
                    .where(Job.workspace_id == self.settings.workspace_id)
                    .group_by(Job.status)
                ).all()
            )
            outbox = dict(
                session.execute(
                    select(OutboxEvent.status, func.count())
                    .where(OutboxEvent.workspace_id == self.settings.workspace_id)
                    .group_by(OutboxEvent.status)
                ).all()
            )
            enabled = session.scalar(
                select(func.count())
                .select_from(Schedule)
                .where(
                    Schedule.workspace_id == self.settings.workspace_id, Schedule.enabled.is_(True)
                )
            )
            return {
                "processes": processes,
                "jobs_by_state": jobs,
                "outbox_by_state": outbox,
                "enabled_schedules": enabled,
                "observed_at": iso(now),
                "roles": {
                    role: any(p["role"] == role and p["state"] == "ALIVE" for p in processes)
                    for role in ("worker", "scheduler", "dispatcher")
                },
            }
