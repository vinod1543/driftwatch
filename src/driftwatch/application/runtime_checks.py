"""Runtime assumption monitoring service: the product wrapper around ``driftwatch.runtime``.

Flow: register an ADR assumption -> LLM drafts an ACS (or a human writes one) ->
a human approves exactly one version -> the monitor evaluates approved specs on a
schedule -> verdict history; a status change is flagged as an in-app alert.
The LLM never approves anything, and verdicts come only from the deterministic
evaluator.
"""

from __future__ import annotations

import logging
import os
import re
import time
import uuid
from datetime import datetime
from typing import Any, Callable
from urllib.parse import unquote

from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..experiment.policy import policy_text
from ..runtime.acs import AssumptionCheckSpec, SpecError
from ..runtime.evaluator import MetricsSource, QueryError, evaluate
from ..runtime.forecast import forecast
from ..runtime.llm import ChatClient, product_client_from_env
from ..runtime.prometheus import PrometheusSource
from ..runtime.recommend import recommend
from ..runtime.translator import translate, validate_against_catalog
from .models import (
    GitHubAdrDocument,
    GitHubRepository,
    RuntimeAssumption,
    RuntimeCheckSpec,
    RuntimeVerdict,
    aware,
    iso,
    utcnow,
)

logger = logging.getLogger(__name__)

CATALOG_NOISE = ("go_", "process_", "nodejs_", "prometheus_", "scrape_", "net_conntrack", "promhttp", "up")


class RuntimeCheckError(ValueError):
    """Invalid request for the runtime-check workflow (HTTP 422)."""


class RuntimeNotFound(LookupError):
    """Unknown assumption, spec or alert in this workspace (HTTP 404)."""


class AssumptionInput(BaseModel):
    text: str = Field(min_length=5, max_length=4000)
    source_title: str = Field(min_length=1, max_length=300)
    source_url: str | None = Field(default=None, max_length=1000)
    service: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_.:-]+$")
    environment: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_.:-]+$")
    context: str = Field(default="", max_length=4000)


class SpecInput(BaseModel):
    spec: dict[str, Any]
    note: str = Field(default="", max_length=2000)


SCHEDULES = {"minute": 60, "hourly": 3600, "daily": 86400, "weekly": 604800}


class ApproveInput(BaseModel):
    approved_by: str = Field(min_length=1, max_length=100)
    schedule: str = Field(default="minute", pattern="^(minute|hourly|daily|weekly)$")


class ScheduleInput(BaseModel):
    schedule: str = Field(pattern="^(minute|hourly|daily|weekly)$")


def default_metrics() -> MetricsSource:
    return PrometheusSource(os.environ.get("DRIFTWATCH_PROMETHEUS_URL", "http://127.0.0.1:9090"))


def default_llm() -> ChatClient:
    return product_client_from_env()


class RuntimeChecks:
    def __init__(
        self,
        store,
        *,
        metrics: Callable[[], MetricsSource] = default_metrics,
        llm: Callable[[], ChatClient] = default_llm,
        clock: Callable[[], datetime] = utcnow,
    ) -> None:
        self.engine, self.workspace = store.engine, store.settings.workspace_id
        self.metrics, self.llm, self.clock = metrics, llm, clock

    # ---------- queries ----------
    def _assumption(self, session: Session, assumption_id: str) -> RuntimeAssumption:
        row = session.scalar(
            select(RuntimeAssumption).where(
                RuntimeAssumption.id == assumption_id, RuntimeAssumption.workspace_id == self.workspace
            )
        )
        if row is None:
            raise RuntimeNotFound("assumption not found")
        return row

    def _spec(self, session: Session, spec_id: str) -> RuntimeCheckSpec:
        row = session.scalar(
            select(RuntimeCheckSpec).where(
                RuntimeCheckSpec.id == spec_id, RuntimeCheckSpec.workspace_id == self.workspace
            )
        )
        if row is None:
            raise RuntimeNotFound("check spec not found")
        return row

    def _latest_verdict(self, session: Session, assumption_id: str) -> RuntimeVerdict | None:
        return session.scalar(
            select(RuntimeVerdict)
            .where(RuntimeVerdict.assumption_id == assumption_id, RuntimeVerdict.workspace_id == self.workspace)
            .order_by(RuntimeVerdict.evaluated_at.desc())
            .limit(1)
        )

    def _specs(self, session: Session, assumption_id: str) -> list[RuntimeCheckSpec]:
        return list(
            session.scalars(
                select(RuntimeCheckSpec)
                .where(RuntimeCheckSpec.assumption_id == assumption_id)
                .order_by(RuntimeCheckSpec.version)
            )
        )

    def list_assumptions(self) -> list[dict]:
        with Session(self.engine) as session:
            rows = session.scalars(
                select(RuntimeAssumption)
                .where(RuntimeAssumption.workspace_id == self.workspace)
                .order_by(RuntimeAssumption.created_at.desc())
            ).all()
            return [self._summary(session, row) for row in rows]

    def get_assumption(self, assumption_id: str) -> dict:
        with Session(self.engine) as session:
            row = self._assumption(session, assumption_id)
            out = self._summary(session, row)
            out["specs"] = [spec_public(s) for s in self._specs(session, assumption_id)]
            return out

    def history(self, assumption_id: str, limit: int = 200) -> list[dict]:
        with Session(self.engine) as session:
            self._assumption(session, assumption_id)
            rows = session.scalars(
                select(RuntimeVerdict)
                .where(RuntimeVerdict.assumption_id == assumption_id)
                .order_by(RuntimeVerdict.evaluated_at.desc())
                .limit(max(1, min(limit, 1000)))
            ).all()
            return [verdict_public(v) for v in rows]

    def report_markdown(self, assumption_id: str) -> str:
        """A self-contained evidence report for a decision review (no new computation)."""

        a = self.get_assumption(assumption_id)
        history = self.history(assumption_id, limit=50)
        lines = [f"# DriftWatch evidence report: {a['source_title']}", "",
                 f"- **Assumption:** {a['text']}",
                 f"- **Source:** {a['source_url'] or 'n/a'}",
                 f"- **Scope:** service `{a['service']}`, environment `{a['environment']}`",
                 f"- **Generated:** {iso(self.clock())}", ""]
        approved = next((s for s in reversed(a["specs"]) if s["status"] == "APPROVED"), None)
        if approved:
            spec = approved["spec"] or {}
            lines += ["## Approved check", "",
                      f"- Version {approved['version']} ({approved['origin']}), approved by "
                      f"{approved['approved_by']} at {approved['approved_at']}; checked every {approved.get('schedule')}",
                      f"- Must hold: `{spec.get('metric')}` ({spec.get('aggregation')}) "
                      f"{spec.get('comparator')} {spec.get('threshold')} {spec.get('unit')}",
                      f"- Scope labels: {spec.get('scope')}; violation must persist "
                      f"{spec.get('persistence_seconds')} s; stale after {spec.get('max_staleness_seconds')} s; "
                      f"minimum coverage {spec.get('min_coverage')}", ""]
        else:
            lines += ["## Approved check", "", "_No approved check: this assumption is not monitored._", ""]
        latest = a.get("latest_verdict")
        lines += ["## Current status", "",
                  f"**{latest['status']}** ({latest['reason']}) at {latest['evaluated_at']}" if latest
                  else "_Never evaluated._", ""]
        if a.get("recommendations"):
            lines += ["## Recommendations", ""]
            lines += [f"- **[{r['priority']}] {r['title']}**: {r['action']}" for r in a["recommendations"]]
            lines.append("")
        if history:
            lines += ["## Verdict history (latest 50)", "", "| Time | Status | Reason | Observed max | Coverage |",
                      "|---|---|---|---|---|"]
            for v in history:
                d = v.get("detail") or {}
                cov = d.get("coverage")
                lines.append(f"| {v['evaluated_at']} | {v['status']} | {v['reason']} | {d.get('observed_max')} | "
                             f"{'' if cov is None else f'{cov:.0%}'} |")
            lines.append("")
        lines += ["---", "Verdicts are computed by deterministic code from measured metrics; the AI only drafted "
                  "the check, which a person approved. UNCERTAIN means the evidence could not decide."]
        return "\n".join(lines) + "\n"

    def alerts(self, include_acknowledged: bool = False) -> list[dict]:
        with Session(self.engine) as session:
            query = select(RuntimeVerdict).where(
                RuntimeVerdict.workspace_id == self.workspace, RuntimeVerdict.changed.is_(True)
            )
            if not include_acknowledged:
                query = query.where(RuntimeVerdict.acknowledged.is_(False))
            rows = session.scalars(query.order_by(RuntimeVerdict.evaluated_at.desc()).limit(200)).all()
            return [verdict_public(v) for v in rows]

    def acknowledge(self, verdict_id: str) -> dict:
        with Session(self.engine) as session, session.begin():
            row = session.scalar(
                select(RuntimeVerdict).where(
                    RuntimeVerdict.id == verdict_id, RuntimeVerdict.workspace_id == self.workspace
                )
            )
            if row is None:
                raise RuntimeNotFound("alert not found")
            row.acknowledged = True
            return verdict_public(row)

    def _summary(self, session: Session, row: RuntimeAssumption) -> dict:
        specs = self._specs(session, row.id)
        approved = next((s for s in reversed(specs) if s.status == "APPROVED"), None)
        latest = self._latest_verdict(session, row.id)
        return {
            "id": row.id,
            "text": row.text,
            "source_title": row.source_title,
            "source_url": row.source_url,
            "service": row.service,
            "environment": row.environment,
            "context": row.context,
            "created_at": iso(row.created_at),
            "spec_count": len(specs),
            "approved_spec_id": approved.id if approved else None,
            "monitoring": approved is not None,
            "latest_verdict": verdict_public(latest) if latest else None,
            "recommendations": self._recommendations(session, row, latest),
        }

    def _recommendations(self, session: Session, row: RuntimeAssumption, latest) -> list[dict]:
        recs = self._adr_change_recommendations(session, row)
        if latest is None:
            return recs
        spec = session.scalar(select(RuntimeCheckSpec).where(RuntimeCheckSpec.id == latest.spec_id))
        return recs + recommend(latest.detail or {}, (spec.spec or {}) if spec else {}, adr_title=row.source_title)

    def _adr_change_recommendations(self, session: Session, row: RuntimeAssumption) -> list[dict]:
        """If the ADR this assumption was taken from changed or was deleted on GitHub after the
        commit it was read at, ask a human to re-confirm the assumption."""

        match = _BLOB.match(row.source_url or "")
        if not match:
            return []
        owner, name, commit, path = match.groups()
        doc = session.scalar(
            select(GitHubAdrDocument)
            .join(GitHubRepository, GitHubRepository.id == GitHubAdrDocument.repo_id)
            .where(GitHubRepository.workspace_id == self.workspace, GitHubRepository.owner == owner,
                   GitHubRepository.name == name, GitHubAdrDocument.path == unquote(path))
        )
        if doc is None or doc.commit == commit or doc.change == "UNCHANGED":
            return []
        verb = "was deleted" if doc.change == "DELETED" else "changed"
        return [{
            "priority": "high" if doc.change == "DELETED" else "medium",
            "kind": "ADR_CHANGED",
            "title": f"The source ADR {verb} after this assumption was recorded",
            "action": f"'{unquote(path)}' {verb} in commit {doc.commit[:10]} (assumption read at {commit[:10]}). "
                      "Re-read the ADR and re-confirm or retire this assumption; the approved check is unchanged.",
            "evidence": {"recorded_commit": commit, "latest_commit": doc.commit, "change": doc.change,
                         "url": f"https://github.com/{owner}/{name}/blob/{doc.commit}/{path}"},
            "version": "recommend-v1",
        }]

    # ---------- commands ----------
    def create_assumption(self, body: AssumptionInput) -> dict:
        with Session(self.engine) as session, session.begin():
            row = RuntimeAssumption(
                id=str(uuid.uuid4()),
                workspace_id=self.workspace,
                created_at=self.clock(),
                **body.model_dump(),
            )
            session.add(row)
            session.flush()
            return self._summary(session, row)

    def _add_spec(self, session, assumption_id, *, status, origin, spec, note) -> RuntimeCheckSpec:
        version = (
            session.scalar(
                select(func.max(RuntimeCheckSpec.version)).where(RuntimeCheckSpec.assumption_id == assumption_id)
            )
            or 0
        ) + 1
        row = RuntimeCheckSpec(
            id=str(uuid.uuid4()),
            workspace_id=self.workspace,
            assumption_id=assumption_id,
            version=version,
            status=status,
            origin=origin,
            spec=spec,
            note=note[:2000],
            created_at=self.clock(),
        )
        session.add(row)
        session.flush()
        return row

    def draft_with_llm(self, assumption_id: str) -> dict:
        """Ask the LLM for a draft ACS. Never auto-approves."""

        with Session(self.engine) as session:
            assumption = self._assumption(session, assumption_id)
            text, context = assumption.text, self._context(assumption)
        try:
            catalog = self.metrics().metric_catalog(exclude_prefixes=CATALOG_NOISE)  # type: ignore[attr-defined]
        except (QueryError, ValueError) as exc:
            raise RuntimeCheckError(f"metrics backend unavailable: {exc}") from exc
        result = translate(
            self.llm(), assumption_id=assumption_id, assumption_text=text, catalog=catalog, context=context
        )
        status = {"SPEC": "DRAFT", "NOT_CHECKABLE": "NOT_CHECKABLE"}.get(result.status.value, "INVALID")
        note = result.reason or "; ".join(result.errors)
        with Session(self.engine) as session, session.begin():
            row = self._add_spec(
                session,
                assumption_id,
                status=status,
                origin=f"LLM:{result.completions[-1].model}" if result.completions else "LLM",
                spec=result.spec.to_dict() if result.spec else None,
                note=note,
            )
            return spec_public(row)

    def save_spec(self, assumption_id: str, body: SpecInput, origin: str = "HUMAN") -> dict:
        """Store a human-written or human-edited draft after full validation."""

        fields = dict(body.spec)
        fields.update(assumption_id=assumption_id, origin=origin)
        fields.setdefault("spec_id", f"{assumption_id}:human:{uuid.uuid4().hex[:8]}")
        with Session(self.engine) as session:
            assumption = self._assumption(session, assumption_id)
            fields.setdefault("assumption_text", assumption.text)
        try:
            spec = AssumptionCheckSpec.from_dict(fields)
        except SpecError as exc:
            raise RuntimeCheckError(str(exc)) from exc
        # Fail closed: a spec is only stored after it validates against the live catalogue.
        try:
            catalog = self.metrics().metric_catalog(exclude_prefixes=CATALOG_NOISE)  # type: ignore[attr-defined]
        except (QueryError, ValueError) as exc:
            raise RuntimeCheckError(f"cannot validate against metrics catalogue: {exc}") from exc
        errors = validate_against_catalog(spec, catalog)
        if errors:
            raise RuntimeCheckError("; ".join(errors))
        with Session(self.engine) as session, session.begin():
            row = self._add_spec(
                session, assumption_id, status="DRAFT", origin=origin, spec=spec.to_dict(), note=body.note
            )
            return spec_public(row)

    def approve(self, spec_id: str, body: ApproveInput) -> dict:
        with Session(self.engine) as session, session.begin():
            row = self._spec(session, spec_id)
            if row.status != "DRAFT" or not row.spec:
                raise RuntimeCheckError(f"only DRAFT specs can be approved (status {row.status})")
            for other in self._specs(session, row.assumption_id):
                if other.status == "APPROVED":
                    other.status = "RETIRED"
            row.status, row.approved_at, row.approved_by = "APPROVED", self.clock(), body.approved_by
            row.interval_seconds = SCHEDULES[body.schedule]
            return spec_public(row)

    def set_schedule(self, spec_id: str, body: ScheduleInput) -> dict:
        with Session(self.engine) as session, session.begin():
            row = self._spec(session, spec_id)
            if row.status != "APPROVED":
                raise RuntimeCheckError("only APPROVED specs have a monitoring schedule")
            row.interval_seconds = SCHEDULES[body.schedule]
            return spec_public(row)

    def evaluate_spec(self, spec_id: str, at: datetime | None = None) -> dict:
        at = at or self.clock()
        with Session(self.engine) as session:
            row = self._spec(session, spec_id)
            if row.status != "APPROVED":
                raise RuntimeCheckError("only APPROVED specs are monitored")
            spec = AssumptionCheckSpec.from_dict(row.spec)
            assumption_id = row.assumption_id
        try:
            source = self.metrics()
        except ValueError as exc:  # e.g. a malformed DRIFTWATCH_PROMETHEUS_URL
            raise RuntimeCheckError(f"metrics backend misconfigured: {exc}") from exc
        verdict = evaluate(spec, source, at.timestamp())
        detail = verdict.to_dict()
        if verdict.status.value == "SUPPORTED":  # early warning only while the assumption holds
            detail["forecast"] = forecast(spec, source, at.timestamp())
        with Session(self.engine) as session, session.begin():
            previous = self._latest_verdict(session, assumption_id)
            prev_status = previous.status if previous else None
            record = RuntimeVerdict(
                id=str(uuid.uuid4()),
                workspace_id=self.workspace,
                spec_id=spec_id,
                assumption_id=assumption_id,
                evaluated_at=at,
                status=verdict.status.value,
                reason=verdict.reason.value,
                previous_status=prev_status,
                changed=prev_status is not None and prev_status != verdict.status.value,
                acknowledged=False,
                detail=detail,
            )
            session.add(record)
            session.flush()
            return verdict_public(record)

    def evaluate_due(self) -> int:
        """Evaluate every approved spec once (called by the monitor loop).

        One failing spec never stops the others; failures are logged and retried
        on the next cycle. Evidence problems are verdicts (UNCERTAIN), not failures.
        """

        now = self.clock()
        with Session(self.engine) as session:
            specs = session.scalars(
                select(RuntimeCheckSpec).where(
                    RuntimeCheckSpec.workspace_id == self.workspace, RuntimeCheckSpec.status == "APPROVED"
                )
            ).all()
            ids = []
            for spec in specs:  # only checks whose schedule interval has elapsed
                last = session.scalar(
                    select(func.max(RuntimeVerdict.evaluated_at)).where(RuntimeVerdict.spec_id == spec.id)
                )
                if last is None or (now - aware(last)).total_seconds() >= (spec.interval_seconds or 60) - 1:
                    ids.append(spec.id)
        done = 0
        for spec_id in ids:
            try:
                self.evaluate_spec(spec_id)
                done += 1
            except Exception:  # noqa: BLE001
                logger.exception("evaluation failed for spec %s", spec_id)
        return done

    @staticmethod
    def _context(assumption: RuntimeAssumption) -> str:
        scope = (
            f"This assumption concerns the '{assumption.service}' service in the "
            f"'{assumption.environment}' environment."
        )
        return "\n\n".join(x for x in (scope, assumption.context, policy_text()) if x)


def spec_public(row: RuntimeCheckSpec) -> dict:
    return {
        "id": row.id,
        "assumption_id": row.assumption_id,
        "version": row.version,
        "status": row.status,
        "origin": row.origin,
        "spec": row.spec,
        "note": row.note,
        "created_at": iso(row.created_at),
        "approved_at": iso(row.approved_at),
        "approved_by": row.approved_by,
        "interval_seconds": row.interval_seconds,
        "schedule": next((k for k, v in SCHEDULES.items() if v == row.interval_seconds), "custom"),
    }


def verdict_public(row: RuntimeVerdict) -> dict:
    return {
        "id": row.id,
        "spec_id": row.spec_id,
        "assumption_id": row.assumption_id,
        "evaluated_at": iso(row.evaluated_at),
        "status": row.status,
        "reason": row.reason,
        "previous_status": row.previous_status,
        "changed": row.changed,
        "acknowledged": row.acknowledged,
        "detail": row.detail,
    }



GITHUB_SYNC_SECONDS = 3600
_BLOB = re.compile(r"^https://github\.com/([^/]+)/([^/]+)/blob/([0-9a-f]{7,64})/([^#]+)")


def _sync_github(store) -> None:
    from .github_sources import GitHubSources

    sources = GitHubSources(store)
    for repo in sources.list():
        try:
            sources.sync(repo["id"])
        except Exception:  # noqa: BLE001 - one repository never stops monitoring
            logger.exception("GitHub sync failed for %s/%s", repo.get("owner"), repo.get("name"))


def run_monitor(store, *, interval: int = 60, once: bool = False) -> None:
    """Evaluate approved checks every ``interval`` seconds until interrupted."""

    service = RuntimeChecks(store)
    last_sync = 0.0
    while True:
        started = time.monotonic()
        count = service.evaluate_due()
        logger.info("runtime monitor evaluated %d approved checks", count)
        if started - last_sync >= GITHUB_SYNC_SECONDS or once:  # ADRs drift too: re-sync hourly
            last_sync = started
            _sync_github(store)
        if once:
            return
        time.sleep(max(1.0, interval - (time.monotonic() - started)))
