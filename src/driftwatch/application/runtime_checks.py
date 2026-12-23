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
from typing import Any, Callable, Literal
from urllib.parse import unquote

from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..experiment.policy import policy_text
from ..runtime.acs import AssumptionCheckSpec, SpecError
from ..runtime.archive import Archive
from ..runtime.evaluator import MetricsSource, QueryError
from ..runtime.forecast import forecast
from ..runtime.gap_analysis import explain
from ..runtime.grounding import ground_limit, scope_problem
from ..runtime.llm import ChatClient, product_client_from_env
from ..runtime.prometheus import PrometheusSource
from ..runtime.promql import scope_match
from ..runtime.recommend import recommend
from ..runtime.recovery import freeze, recover
from ..runtime.timed_range import timed_recover
from ..runtime.translator import translate_v4, validate_against_catalog
from .models import (
    GitHubAdrDocument,
    GitHubRepository,
    RuntimeAssumption,
    RuntimeCheckSpec,
    RuntimeDecisionReview,
    RuntimeRecovery,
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


class RecoveryInput(BaseModel, extra="forbid"):
    strategy: Literal["selective", "timed_range", "span"] = "selective"
    max_calls: int = Field(default=6, ge=2, le=20, strict=True)
    max_bytes: int = Field(default=16384, ge=1, le=1048576, strict=True)


class DecisionReviewInput(BaseModel):
    outcome: Literal["INVESTIGATE", "RETAIN", "REVISE", "SUPERSEDE"]
    rationale: str = Field(min_length=1, max_length=2000, pattern=r"\S")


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

    def _latest_verdict(self, session: Session, spec_id: str) -> RuntimeVerdict | None:
        return session.scalar(
            select(RuntimeVerdict)
            .where(RuntimeVerdict.spec_id == spec_id, RuntimeVerdict.workspace_id == self.workspace)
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
            out["archive_enabled"] = bool(os.getenv("DRIFTWATCH_ARCHIVE_URL"))
            recoveries = session.execute(
                select(RuntimeRecovery, RuntimeVerdict)
                .join(RuntimeVerdict, RuntimeRecovery.verdict_id == RuntimeVerdict.id)
                .where(RuntimeVerdict.workspace_id == self.workspace, RuntimeVerdict.assumption_id == assumption_id)
                .order_by(RuntimeRecovery.created_at.desc()).limit(50)
            )
            out["recoveries"] = [
                dict(id=r.id, requested_by=r.requested_by, created_at=iso(r.created_at),
                     verdict_id=v.id, spec_id=v.spec_id, evaluated_at=iso(v.evaluated_at),
                     recovered_count=len(r.result["recovered"]),
                     strategy=r.result.get("strategy", "selective"),
                     max_bytes=r.result["max_bytes"],
                     ranges=[[q["offset_seconds"], round(q["end"]-v.detail["window_start"], 3)]
                             for q in r.result["requests"]],
                     offsets=[q["offset_seconds"] for q in r.result["requests"]],
                     accepted_offsets=[round(t-v.detail["window_start"], 3)
                                       for t, _, _ in r.result["recovered"]],
                     **{k: r.result[k] for k in ("status", "reason", "calls", "body_bytes", "stop")})
                for r, v in recoveries
            ]
            reviews = session.execute(
                select(RuntimeDecisionReview, RuntimeVerdict)
                .join(RuntimeVerdict, RuntimeDecisionReview.verdict_id == RuntimeVerdict.id)
                .where(RuntimeVerdict.workspace_id == self.workspace, RuntimeVerdict.assumption_id == assumption_id)
                .order_by(RuntimeDecisionReview.created_at.desc())
            )
            out["reviews"] = [
                dict(id=r.id, outcome=r.outcome, rationale=r.rationale, reviewed_by=r.reviewed_by,
                     created_at=iso(r.created_at), verdict_id=v.id, spec_id=v.spec_id,
                     status=v.status, reason=v.reason, evaluated_at=iso(v.evaluated_at))
                for r, v in reviews
            ]
            return out

    def reassess(self, verdict_id: str, body: RecoveryInput, user: str) -> dict:
        with Session(self.engine) as session:
            verdict = session.scalar(select(RuntimeVerdict).where(
                RuntimeVerdict.id == verdict_id, RuntimeVerdict.workspace_id == self.workspace
            ))
            if verdict is None:
                raise RuntimeNotFound("verdict not found")
            row = self._spec(session, verdict.spec_id)
            detail = verdict.detail
            if (not row.approved_at or row.assumption_id != verdict.assumption_id
                    or verdict.status != "UNCERTAIN" or not detail.get("_snapshot")
                    or round(aware(verdict.evaluated_at).timestamp(), 3) != detail["evaluated_at"]):
                raise RuntimeCheckError("This verdict has no eligible frozen evidence")
            spec = AssumptionCheckSpec.from_dict(row.spec)
            assumption = self._assumption(session, verdict.assumption_id)
            issue = scope_problem(spec, assumption.service, assumption.environment)
            if issue:
                raise RuntimeCheckError(issue)
        url = os.getenv("DRIFTWATCH_ARCHIVE_URL")
        if not url:
            raise RuntimeCheckError("No historical archive configured")
        try:
            source = detail.get("source", "")
            live = (source.removeprefix("prometheus:") if source.startswith("prometheus:")
                    else os.getenv("DRIFTWATCH_PROMETHEUS_URL", "http://127.0.0.1:9090"))
            archive = Archive(url, max_calls=body.max_calls, max_bytes=body.max_bytes, live=live)
            result = (timed_recover(spec, detail, archive) if body.strategy == "timed_range"
                      else recover(spec, detail, archive, strategy=body.strategy))
        except ValueError as exc:
            raise RuntimeCheckError(str(exc)) from exc
        with Session(self.engine) as session, session.begin():
            record = RuntimeRecovery(id=str(uuid.uuid4()), verdict_id=verdict_id, result=result,
                                     requested_by=user, created_at=self.clock())
            session.add(record)
            return dict(id=record.id, verdict_id=verdict_id, result=result)

    def review(self, verdict_id: str, body: DecisionReviewInput, reviewer: str) -> dict:
        with Session(self.engine) as session, session.begin():
            evidence = session.scalar(select(RuntimeVerdict).where(
                RuntimeVerdict.id == verdict_id, RuntimeVerdict.workspace_id == self.workspace
            ))
            if evidence is None:
                raise RuntimeNotFound("verdict not found")
            review = RuntimeDecisionReview(
                id=str(uuid.uuid4()), verdict_id=evidence.id, reviewed_by=reviewer, created_at=self.clock(),
                outcome=body.outcome, rationale=body.rationale.strip(),
            )
            session.add(review)
            return {"id": review.id, "verdict_id": evidence.id}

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
        versions = {s["id"]: s["version"] for s in a["specs"]}
        lines = [f"# DriftWatch evidence report: {a['source_title']}", "",
                 f"- **Assumption:** {a['text']}",
                 f"- **Source:** {a['source_url'] or 'n/a'}",
                 f"- **Scope:** service `{a['service']}`, environment `{a['environment']}`",
                 f"- **Generated:** {iso(self.clock())}", ""]
        approved = next((s for s in reversed(a["specs"]) if s["status"] == "APPROVED"), None)
        if approved:
            spec = approved["spec"] or {}
            lines += ["## Approved check", "",
                      f"- Limit source and rationale — {approved['note'] or 'Legacy check, no source recorded'}",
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
        if latest:
            detail = latest.get("detail") or {}
            lines += [f"- Evaluator — {detail.get('evaluator_version', 'unknown')}",
                      f"- Longest observed breach — {detail.get('longest_violation_seconds', 0)} s",
                      f"- Usable points — {detail.get('sample_count', 0)} of {detail.get('expected_samples', 0)}",
                      f"- Discarded derived points — {detail.get('discarded_points', 0)}",
                      f"- Query — `{detail.get('query', '')}`", ""]
            if detail.get("grid"):
                lines += ["### Sensitivity to missing samples", ""]
                lines.extend("- " + line for line in explain(detail["grid"]))
                lines.append("")
        if a.get("recommendations"):
            lines += ["## Recommendations", ""]
            lines += [f"- **[{r['priority']}] {r['title']}**: {r['action']}" for r in a["recommendations"]]
            lines.append("")
        if a["recoveries"]:
            lines += ["## Historical reassessments (latest 50)", "",
                      "Original monitoring verdicts and alerts remain unchanged.", ""]
            for r in a["recoveries"]:
                lines += [f"- {r['created_at']} by {r['requested_by']} on version {versions[r['spec_id']]} "
                          f"at {r['evaluated_at']} · evidence `{r['verdict_id']}` · **{r['status']}** "
                          f"({r['reason']}) · {r['stop']} · {r['recovered_count']} points · "
                          f"{r['strategy']} · {r['calls']} requests · {r['body_bytes']} response bytes "
                          f"(limit {r['max_bytes']})",
                          f"  Seconds from window start, queried {r['ranges']}, accepted {r['accepted_offsets']}.", ""]
        if a["reviews"]:
            lines += ["## Architecture reviews", ""]
            for review in a["reviews"]:
                lines += [f"- {review['created_at']} · {review['reviewed_by']} · **{review['outcome']}** "
                          f"on version {versions[review['spec_id']]} · {review['status']} "
                          f"({review['reason']}) at {review['evaluated_at']} · evidence `{review['verdict_id']}`",
                          f"  {review['rationale']}", ""]
        if history:
            lines += ["## Verdict history (latest 50)", "", "| Time | Version | Status | Reason | Observed max | Coverage |",
                      "|---|---|---|---|---|---|"]
            for v in history:
                d = v.get("detail") or {}
                cov = d.get("coverage")
                lines.append(f"| {v['evaluated_at']} | {versions[v['spec_id']]} | {v['status']} | {v['reason']} | {d.get('observed_max')} | "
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
        latest = self._latest_verdict(session, approved.id) if approved else None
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
        session.execute(select(RuntimeAssumption.id).where(
            RuntimeAssumption.id == assumption_id).with_for_update())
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

    def measurement_options(self, assumption_id: str) -> list[dict]:
        """Offer only metrics observed for this exact service and environment."""
        with Session(self.engine) as session:
            a = self._assumption(session, assumption_id)
        try:
            source = self.metrics()
            catalog = source.metric_catalog(exclude_prefixes=CATALOG_NOISE)
            end = self.clock().timestamp()
            options = []
            for entry in catalog:
                labels = set(entry.get("labels", []))
                kind = entry["type"]
                if kind not in ("counter", "histogram", "gauge") or "service" not in labels:
                    continue
                for env in ("env", "environment"):
                    if env not in labels:
                        continue
                    metric = entry["name"] + ("_bucket" if kind == "histogram" else "")
                    match = f'{metric}{{service="{a.service}",{env}="{a.environment}"}}'
                    if source.series_exists(match, end - 3600, end):
                        options.append({**entry, "scope": {"service": a.service, env: a.environment}})
                        break
            return options
        except (QueryError, ValueError) as exc:
            raise RuntimeCheckError(f"Could not load service measurements: {exc}") from exc

    def draft_with_llm(self, assumption_id: str) -> dict:
        """Ask the LLM for a draft ACS. Never auto-approves."""

        with Session(self.engine) as session:
            assumption = self._assumption(session, assumption_id)
            text, context = assumption.text, self._context(assumption)
        try:
            catalog = self.metrics().metric_catalog(exclude_prefixes=CATALOG_NOISE)  # type: ignore[attr-defined]
        except (QueryError, ValueError) as exc:
            raise RuntimeCheckError(f"metrics backend unavailable: {exc}") from exc
        result = translate_v4(
            self.llm(), assumption_id=assumption_id, assumption_text=text, catalog=catalog, context=context
        )
        status = {"SPEC": "DRAFT", "NOT_CHECKABLE": "NOT_CHECKABLE"}.get(result.status.value, "INVALID")
        note = result.reason or "; ".join(result.errors)
        grounded = None
        if result.spec is not None:
            try:
                issue = scope_problem(result.spec, assumption.service, assumption.environment)
                if issue:
                    raise ValueError(issue)
                grounded, note = ground_limit(result.spec, text, assumption.context)
            except ValueError as exc:
                status, note = "NEEDS_INPUT", str(exc)
        with Session(self.engine) as session, session.begin():
            row = self._add_spec(
                session,
                assumption_id,
                status=status,
                origin=f"LLM:{result.completions[-1].model}" if result.completions else "LLM",
                spec=grounded.to_dict() if grounded else None,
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
            fields["assumption_text"] = assumption.text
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
        issue = scope_problem(spec, assumption.service, assumption.environment)
        if issue:
            errors.append(issue)
        if errors:
            raise RuntimeCheckError("; ".join(errors))
        with Session(self.engine) as session, session.begin():
            row = self._add_spec(
                session, assumption_id, status="DRAFT", origin=origin, spec=spec.to_dict(),
                note=f"Operator supplied {spec.comparator.value} {spec.threshold} {spec.unit}. {body.note}".strip()
            )
            return spec_public(row)

    def approve(self, spec_id: str, body: ApproveInput) -> dict:
        with Session(self.engine) as session, session.begin():
            row = self._spec(session, spec_id)
            if row.status != "DRAFT" or not row.spec:
                raise RuntimeCheckError(f"only DRAFT specs can be approved (status {row.status})")
            assumption = self._assumption(session, row.assumption_id)
            spec = AssumptionCheckSpec.from_dict(row.spec)
            issue = scope_problem(spec, assumption.service, assumption.environment)
            if issue:
                raise RuntimeCheckError(issue)
            if row.origin.startswith("LLM"):
                try:
                    verified, note = ground_limit(spec, assumption.text, assumption.context)
                except ValueError as exc:
                    raise RuntimeCheckError(str(exc)) from exc
                if verified != spec or note != row.note:
                    raise RuntimeCheckError("Redraft this older AI suggestion or specify the limit manually.")
            try:
                source = self.metrics()
                errors = validate_against_catalog(spec, source.metric_catalog(exclude_prefixes=CATALOG_NOISE))
                if errors:
                    raise RuntimeCheckError("; ".join(errors))
                now = self.clock().timestamp()
                if not source.series_exists(scope_match(spec), now - 3600, now):
                    raise RuntimeCheckError("No matching series in the last hour. Check instrumentation and scope.")
            except QueryError as exc:
                raise RuntimeCheckError(f"Cannot verify this measurement: {exc}") from exc
            session.execute(select(RuntimeAssumption.id).where(
                RuntimeAssumption.id == row.assumption_id).with_for_update())
            session.refresh(row)
            if row.status != "DRAFT":
                raise RuntimeCheckError("This check has already been reviewed. Reload the current version.")
            for other in self._specs(session, row.assumption_id):
                if other.version > row.version and other.status in ("DRAFT", "APPROVED", "RETIRED"):
                    raise RuntimeCheckError("A newer check exists. Reload and review the latest version.")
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
            a = self._assumption(session, assumption_id)
            issue = scope_problem(spec, a.service, a.environment)
            if issue:
                raise RuntimeCheckError(issue)
        try:
            source = self.metrics()
        except ValueError as exc:  # e.g. a malformed DRIFTWATCH_PROMETHEUS_URL
            raise RuntimeCheckError(f"metrics backend misconfigured: {exc}") from exc
        detail = freeze(spec, source, round(at.timestamp(), 3))
        if detail["status"] == "SUPPORTED":  # early warning only while the assumption holds
            detail["forecast"] = forecast(spec, source, at.timestamp())
        with Session(self.engine) as session, session.begin():
            if self._spec(session, spec_id).status != "APPROVED":
                raise RuntimeCheckError("Check replaced during evaluation. Please use the active version.")
            previous = self._latest_verdict(session, spec_id)
            prev_status = previous.status if previous else None
            record = RuntimeVerdict(
                id=str(uuid.uuid4()),
                workspace_id=self.workspace,
                spec_id=spec_id,
                assumption_id=assumption_id,
                evaluated_at=at,
                status=detail["status"],
                reason=detail["reason"],
                previous_status=prev_status,
                changed=prev_status is not None and prev_status != detail["status"],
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
        "recoverable": bool(row.detail.get("_snapshot")),
        "detail": {k: v for k, v in row.detail.items() if k != "_snapshot"},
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
