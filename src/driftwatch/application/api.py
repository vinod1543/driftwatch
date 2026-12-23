"""Authenticated, loopback-first API for the first assessment vertical slice."""

import hmac
import os
from contextlib import asynccontextmanager
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .accounts import (
    COOKIE,
    SESSION_DAYS,
    AccountError,
    Accounts,
    LoginInput,
    PasswordInput,
    SetupInput,
)
from .config import Settings
from .contracts import AssessmentInput
from .demo import demo_input
from .github_sources import GitHubSources, RepoInput
from .local_git import LocalRepositoryError, RepositoryImport, registry, resolve_head
from .models import Job
from .operations import Operations
from .reviewed_assessment import AssessmentRequest, AssessmentSpecInput, ReviewedAssessments
from .reviews import ClaimInput, RelationInput, ResolutionInput, ReviewInvalid, Reviews
from .reviews import public as public_review
from .runtime_checks import (
    ApproveInput,
    AssumptionInput,
    DecisionReviewInput,
    RecoveryInput,
    RuntimeCheckError,
    RuntimeChecks,
    RuntimeNotFound,
    SpecInput,
)
from .runtime_checks import ScheduleInput as RuntimeScheduleInput
from .source_lineage import LineageRequest, prepare_lineage
from .storage import CapacityExceeded, IdempotencyConflict, JobStateConflict, JobStore


class ScheduleInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100, pattern=r"\S")
    payload: AssessmentInput
    start_at: AwareDatetime
    interval_seconds: int = Field(ge=10, le=86400)
    catch_up_seconds: int = Field(default=3600, ge=0, le=604800)


class ReplayInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_attempt: int = Field(ge=1)


class ScheduleState(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool


class RequestBoundary:
    """Reject oversized or foreign-origin writes before JSON decoding."""

    def __init__(self, app, max_bytes: int = 1_048_576):
        self.app, self.max_bytes = app, max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        if scope["method"] in {"POST", "PUT", "PATCH", "DELETE"}:
            headers = dict(scope["headers"])
            origin = headers.get(b"origin")
            if origin and origin not in {
                b"http://127.0.0.1:8000",
                b"http://localhost:8000",
                b"http://127.0.0.1:8010",
                b"http://localhost:8010",
                b"http://127.0.0.1:5173",
                b"http://localhost:5173",
            }:
                return await JSONResponse({"detail": "Origin not allowed"}, status_code=403)(
                    scope, receive, send
                )
            chunks, size = [], 0
            while True:
                event = await receive()
                if event["type"] == "http.disconnect":
                    return
                chunk = event.get("body", b"")
                size += len(chunk)
                if size > self.max_bytes:
                    return await JSONResponse({"detail": "Request exceeds 1 MiB"}, status_code=413)(
                        scope, receive, send
                    )
                chunks.append(chunk)
                if not event.get("more_body", False):
                    break
            consumed = False

            async def replay():
                nonlocal consumed
                if consumed:
                    return await receive()
                consumed = True
                return {
                    "type": "http.request",
                    "body": b"".join(chunks),
                    "more_body": False,
                }

            return await self.app(scope, replay, send)
        return await self.app(scope, receive, send)


def create_app(settings: Settings | None = None, runtime_factory=None, github_factory=None) -> FastAPI:
    settings = settings or Settings.from_env()
    store = JobStore(settings)
    operations = Operations(store)
    reviews = Reviews(store)
    reviewed_assessments = ReviewedAssessments(store)
    runtime = (runtime_factory or RuntimeChecks)(store)
    accounts = Accounts(store)
    github = (github_factory or GitHubSources)(store)

    @asynccontextmanager
    async def lifespan(app):
        yield
        store.close()

    app = FastAPI(
        title="DriftWatch",
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )
    app.state.store = store
    app.add_middleware(RequestBoundary)
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )
    bearer = HTTPBearer(auto_error=False)

    def authorize(
        request: Request,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ):
        """Scripts send the local API key; people send their sign-in cookie."""
        if credentials is not None and hmac.compare_digest(
            credentials.credentials.encode(), settings.api_key.encode()
        ):
            return {"id": "api-key", "name": "API key", "email": ""}
        user = accounts.user_for(request.cookies.get(COOKIE))
        if user is None:
            raise HTTPException(
                401,
                "Please sign in.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return user

    def session_cookie(response: JSONResponse, token: str) -> JSONResponse:
        response.set_cookie(
            COOKIE,
            token,
            max_age=SESSION_DAYS * 86400,
            httponly=True,
            samesite="strict",
            secure=os.environ.get("DRIFTWATCH_COOKIE_SECURE", "").lower() == "true",
            path="/",
        )
        return response

    @app.exception_handler(AccountError)
    async def account_error(_request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=exc.status)

    # ---------- Sign-in (web app accounts) ----------
    @app.get("/api/v1/auth/status")
    def auth_status(request: Request):
        return {
            "setup_required": accounts.user_count() == 0,
            "user": accounts.user_for(request.cookies.get(COOKIE)),
        }

    @app.post("/api/v1/auth/setup", status_code=201)
    def auth_setup(body: SetupInput):
        user, token = accounts.setup(body)
        return session_cookie(JSONResponse({"user": user}, status_code=201), token)

    @app.post("/api/v1/auth/login")
    def auth_login(body: LoginInput):
        user, token = accounts.login(body)
        return session_cookie(JSONResponse({"user": user}), token)

    @app.post("/api/v1/auth/logout")
    def auth_logout(request: Request):
        accounts.logout(request.cookies.get(COOKIE))
        response = JSONResponse({"signed_out": True})
        response.delete_cookie(COOKIE, path="/")
        return response

    @app.get("/api/v1/auth/users")
    def auth_users(_user: Annotated[dict, Depends(authorize)]):
        return {"items": accounts.list_users()}

    @app.post("/api/v1/auth/users", status_code=201)
    def auth_add_user(body: SetupInput, _user: Annotated[dict, Depends(authorize)]):
        return accounts.add_user(body)

    @app.post("/api/v1/auth/password")
    def auth_password(
        body: PasswordInput, request: Request, user: Annotated[dict, Depends(authorize)]
    ):
        if user["id"] == "api-key":
            raise HTTPException(400, "Sign in as a person to change a password.")
        accounts.change_password(user["id"], body, request.cookies.get(COOKIE))
        return {"changed": True}

    @app.middleware("http")
    async def response_headers(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'"
        )
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, exc):
        return JSONResponse(
            {"detail": "Database unavailable; no successful assessment was implied"},
            status_code=503,
        )

    @app.exception_handler(CapacityExceeded)
    async def queue_full(request, exc):
        return JSONResponse(
            {"detail": "Workspace queue capacity reached"},
            status_code=429,
            headers={"Retry-After": "5"},
        )

    @app.exception_handler(LocalRepositoryError)
    async def repository_configuration_error(request, exc):
        return JSONResponse(
            {"detail": "Local repository configuration is unavailable; inspect server setup"},
            status_code=503,
        )

    @app.exception_handler(JobStateConflict)
    async def state_conflict(request, exc):
        return JSONResponse(
            {"detail": "State or attempt changed; refresh before replay"}, status_code=409
        )

    @app.exception_handler(ReviewInvalid)
    async def review_error(request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=422)

    @app.exception_handler(IdempotencyConflict)
    async def review_request_conflict(request, exc):
        return JSONResponse(
            {"detail": "Idempotency key belongs to different content"}, status_code=409
        )

    @app.get("/api/v1/repository-imports/{job_id}/reviews", dependencies=[Depends(authorize)])
    def review_export(job_id: UUID):
        value = reviews.export(str(job_id))
        if value is None:
            raise HTTPException(404, "Source import not found")
        return value

    ReviewKey = Annotated[
        str, Header(alias="Idempotency-Key", min_length=1, max_length=128, pattern=r"^[!-~]+$")
    ]

    @app.post(
        "/api/v1/repository-imports/{job_id}/claims",
        status_code=201,
        dependencies=[Depends(authorize)],
    )
    def create_claim(job_id: UUID, payload: ClaimInput, idempotency_key: ReviewKey):
        value = reviews.create_claim(str(job_id), payload, idempotency_key)
        if value is None:
            raise HTTPException(404, "Source import not found")
        return value

    @app.post(
        "/api/v1/claims/{claim_id}/annotations", status_code=201, dependencies=[Depends(authorize)]
    )
    def annotate(claim_id: UUID, payload: RelationInput, idempotency_key: ReviewKey):
        value = reviews.annotate(str(claim_id), payload, idempotency_key)
        if value is None:
            raise HTTPException(404, "Source interpretation not found")
        return value

    @app.post(
        "/api/v1/claims/{claim_id}/resolutions", status_code=201, dependencies=[Depends(authorize)]
    )
    def adjudicate(claim_id: UUID, payload: ResolutionInput, idempotency_key: ReviewKey):
        value = reviews.resolve(str(claim_id), payload, idempotency_key)
        if value is None:
            raise HTTPException(404, "Source interpretation not found")
        return value

    def found(value):
        if value is None:
            raise HTTPException(404, "Record not found")
        return value

    @app.post(
        "/api/v1/claims/{claim_id}/assessment-specs",
        status_code=201,
        dependencies=[Depends(authorize)],
    )
    def assessment_spec(claim_id: UUID, payload: AssessmentSpecInput, idempotency_key: ReviewKey):
        return found(reviewed_assessments.create_spec(str(claim_id), payload, idempotency_key))

    @app.get("/api/v1/claims/{claim_id}/assessment-context", dependencies=[Depends(authorize)])
    def assessment_context(claim_id: UUID):
        descriptor = found(reviewed_assessments.prepare(str(claim_id)))
        with Session(store.engine) as session:
            records = reviews._records(session, str(descriptor.import_job_id))
            spec = next((r for r in records if r.id == str(descriptor.spec_id)), None)
            runs = session.scalars(
                select(Job)
                .where(
                    Job.workspace_id == settings.workspace_id,
                    Job.kind == "reviewed_source_assessment",
                    Job.payload["claim_id"].as_string() == str(claim_id),
                )
                .order_by(Job.created_at.desc(), Job.id)
                .limit(10)
            ).all()
            return {
                "descriptor": descriptor.model_dump(mode="json"),
                "current_spec": public_review(spec) if spec else None,
                "runs": [
                    {
                        "job": r.public(),
                        "matches_current_review_set": r.payload.get("review_digest")
                        == descriptor.review_digest,
                    }
                    for r in runs
                ],
            }

    @app.post(
        "/api/v1/claims/{claim_id}/assessments", status_code=202, dependencies=[Depends(authorize)]
    )
    def reviewed_assessment(claim_id: UUID, payload: AssessmentRequest):
        descriptor = found(reviewed_assessments.prepare(str(claim_id), payload.spec_id))
        result, created = store.enqueue_reviewed_assessment(descriptor)
        return JSONResponse(
            result,
            status_code=202 if created else 200,
            headers={"Location": f"/api/v1/jobs/{result['id']}"},
        )

    @app.post(
        "/api/v1/repository-imports/{job_id}/lineage",
        status_code=202,
        dependencies=[Depends(authorize)],
    )
    def source_lineage(job_id: UUID, payload: LineageRequest):
        descriptor = found(prepare_lineage(store, str(payload.previous_import_id), str(job_id)))
        result, created = store.enqueue_lineage(descriptor)
        return JSONResponse(
            result,
            status_code=202 if created else 200,
            headers={"Location": f"/api/v1/jobs/{result['id']}"},
        )

    @app.get("/api/v1/operations/health", dependencies=[Depends(authorize)])
    def operation_health():
        return operations.health()

    @app.get("/api/v1/jobs/{job_id}/attempts", dependencies=[Depends(authorize)])
    def attempts(job_id: UUID):
        return {"items": found(store.attempts(str(job_id)))}

    @app.post("/api/v1/jobs/{job_id}/replay", dependencies=[Depends(authorize)])
    def replay(job_id: UUID, payload: ReplayInput):
        return found(store.replay(str(job_id), payload.expected_attempt))

    @app.get("/api/v1/schedules", dependencies=[Depends(authorize)])
    def schedules():
        return {"items": operations.schedules()}

    @app.post("/api/v1/schedules", status_code=201, dependencies=[Depends(authorize)])
    def create_schedule(payload: ScheduleInput):
        try:
            return operations.create_schedule(
                payload.name,
                payload.payload,
                payload.start_at,
                payload.interval_seconds,
                payload.catch_up_seconds,
            )
        except ValueError:
            raise HTTPException(422, "Schedule specification or workspace limit invalid") from None

    @app.patch("/api/v1/schedules/{schedule_id}", dependencies=[Depends(authorize)])
    def schedule_state(schedule_id: UUID, payload: ScheduleState):
        return found(operations.set_enabled(str(schedule_id), payload.enabled))

    @app.get("/api/v1/schedules/{schedule_id}/windows", dependencies=[Depends(authorize)])
    def windows(schedule_id: UUID):
        return {"items": found(operations.windows(str(schedule_id)))}

    @app.get("/api/v1/outbox", dependencies=[Depends(authorize)])
    def outbox(limit: int = Query(default=50, ge=1, le=100)):
        return {"items": operations.events(limit)}

    @app.post("/api/v1/outbox/{event_id}/replay", dependencies=[Depends(authorize)])
    def replay_event(event_id: UUID, payload: ReplayInput):
        return found(operations.replay_event(str(event_id), payload.expected_attempt))

    # ---------- runtime assumption monitoring ----------
    @app.exception_handler(RuntimeCheckError)
    async def runtime_invalid(_request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=422)

    @app.exception_handler(RuntimeNotFound)
    async def runtime_missing(_request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=404)

    @app.get("/api/v1/runtime/assumptions", dependencies=[Depends(authorize)])
    def runtime_list():
        return {"items": runtime.list_assumptions()}

    @app.post("/api/v1/runtime/assumptions", status_code=201, dependencies=[Depends(authorize)])
    def runtime_create(body: AssumptionInput):
        return runtime.create_assumption(body)

    @app.get("/api/v1/runtime/assumptions/{assumption_id}", dependencies=[Depends(authorize)])
    def runtime_get(assumption_id: str):
        return runtime.get_assumption(assumption_id)

    @app.get("/api/v1/runtime/assumptions/{assumption_id}/measurements", dependencies=[Depends(authorize)])
    def runtime_measurements(assumption_id: str):
        return {"items": runtime.measurement_options(assumption_id)}

    @app.get("/api/v1/runtime/assumptions/{assumption_id}/report", dependencies=[Depends(authorize)])
    def runtime_report(assumption_id: str):
        from fastapi.responses import PlainTextResponse

        return PlainTextResponse(runtime.report_markdown(assumption_id), media_type="text/markdown")

    @app.get("/api/v1/runtime/assumptions/{assumption_id}/verdicts", dependencies=[Depends(authorize)])
    def runtime_history(assumption_id: str, limit: int = 200):
        return {"items": runtime.history(assumption_id, limit)}

    @app.post("/api/v1/runtime/verdicts/{verdict_id}/recoveries", status_code=201)
    def runtime_recovery(verdict_id: str, body: RecoveryInput, user: Annotated[dict, Depends(authorize)]):
        return runtime.reassess(verdict_id, body, user["name"])

    @app.post("/api/v1/runtime/verdicts/{verdict_id}/reviews", status_code=201)
    def runtime_review(verdict_id: str, body: DecisionReviewInput, user: Annotated[dict, Depends(authorize)]):
        return runtime.review(verdict_id, body, user["name"])

    @app.post(
        "/api/v1/runtime/assumptions/{assumption_id}/draft", status_code=201,
        dependencies=[Depends(authorize)],
    )
    def runtime_draft(assumption_id: str):
        return runtime.draft_with_llm(assumption_id)

    @app.post(
        "/api/v1/runtime/assumptions/{assumption_id}/specs", status_code=201,
        dependencies=[Depends(authorize)],
    )
    def runtime_save_spec(assumption_id: str, body: SpecInput):
        return runtime.save_spec(assumption_id, body)

    @app.post("/api/v1/runtime/specs/{spec_id}/approve")
    def runtime_approve(spec_id: str, body: ApproveInput, user: Annotated[dict, Depends(authorize)]):
        if user["id"] != "api-key":
            body = body.model_copy(update={"approved_by": user["name"]})
        return runtime.approve(spec_id, body)

    @app.post("/api/v1/runtime/specs/{spec_id}/schedule", dependencies=[Depends(authorize)])
    def runtime_schedule(spec_id: str, body: RuntimeScheduleInput):
        return runtime.set_schedule(spec_id, body)

    @app.post("/api/v1/runtime/specs/{spec_id}/evaluate", dependencies=[Depends(authorize)])
    def runtime_evaluate(spec_id: str):
        return runtime.evaluate_spec(spec_id)

    @app.get("/api/v1/runtime/privacy", dependencies=[Depends(authorize)])
    def runtime_privacy():
        from ..runtime.llm import data_flow

        return data_flow()

    @app.get("/api/v1/runtime/alerts", dependencies=[Depends(authorize)])
    def runtime_alerts(include_acknowledged: bool = False):
        return {"items": runtime.alerts(include_acknowledged)}

    @app.post("/api/v1/runtime/alerts/{verdict_id}/acknowledge", dependencies=[Depends(authorize)])
    def runtime_ack(verdict_id: str):
        return runtime.acknowledge(verdict_id)

    # ---------- GitHub ADR sources (read-only) ----------
    @app.get("/api/v1/github/repositories", dependencies=[Depends(authorize)])
    def github_list():
        return {"items": github.list()}

    @app.post("/api/v1/github/repositories", status_code=201, dependencies=[Depends(authorize)])
    def github_connect(body: RepoInput):
        return github.connect(body)

    @app.post("/api/v1/github/repositories/{repo_id}/sync", dependencies=[Depends(authorize)])
    def github_sync(repo_id: str):
        return github.sync(repo_id)

    @app.get("/api/v1/github/repositories/{repo_id}/adrs", dependencies=[Depends(authorize)])
    def github_adrs(repo_id: str):
        return {"items": github.documents(repo_id)}

    @app.post("/api/v1/github/adrs/{doc_id}/infer", dependencies=[Depends(authorize)])
    def github_infer(doc_id: str):
        return github.infer(doc_id)

    @app.post("/api/v1/github/adrs/{doc_id}/extract", dependencies=[Depends(authorize)])
    def github_extract(doc_id: str):
        return github.extract(doc_id)

    @app.get("/health/live")
    def live():
        return {"status": "ok", "service": "driftwatch", "version": "0.1.0"}

    @app.get("/health/ready")
    def ready():
        if not store.ready():
            raise HTTPException(503, "Database migrations are not current")
        return {"status": "ready"}

    @app.get("/api/v1/demo-case", dependencies=[Depends(authorize)])
    def demo_case():
        return demo_input().model_dump(mode="json")

    @app.get("/api/v1/repositories", dependencies=[Depends(authorize)])
    def repositories():
        items = []
        for name, root in registry(settings).items():
            try:
                items.append({"id": name, "head_sha": resolve_head(root), "state": "AVAILABLE"})
            except (LocalRepositoryError, OSError, UnicodeError):
                items.append({"id": name, "head_sha": None, "state": "UNAVAILABLE"})
        return {"items": items}

    @app.post("/api/v1/repository-imports", status_code=202, dependencies=[Depends(authorize)])
    def import_repository(payload: RepositoryImport):
        if payload.repository_id not in registry(settings):
            raise HTTPException(404, "Approved repository not found")
        result, created = store.enqueue_repository(payload)
        return JSONResponse(result, status_code=202 if created else 200)

    @app.get("/api/v1/repository-imports/{job_id}/export", dependencies=[Depends(authorize)])
    def export_repository(job_id: UUID):
        result = found(store.get(str(job_id)))
        if result["kind"] != "local_repository_import" or result["status"] != "SUCCEEDED":
            raise HTTPException(409, "A completed repository import is required")
        return JSONResponse(
            result["result"],
            headers={"Content-Disposition": f'attachment; filename="repository-{job_id}.json"'},
        )

    @app.get("/api/v1/jobs", dependencies=[Depends(authorize)])
    def jobs(
        limit: int = Query(default=25, ge=1, le=100),
        kind: Literal[
            "offline_assessment",
            "local_repository_import",
            "reviewed_source_assessment",
            "local_source_lineage",
        ]
        | None = None,
    ):
        return {"items": store.recent(limit, kind)}

    @app.get("/api/v1/jobs/{job_id}", dependencies=[Depends(authorize)])
    def job(job_id: UUID):
        result = store.get(str(job_id))
        if result is None:
            raise HTTPException(404, "Job not found")
        return result

    @app.post("/api/v1/assessment-jobs", status_code=202, dependencies=[Depends(authorize)])
    def submit(
        payload: AssessmentInput,
        idempotency_key: str | None = Header(
            default=None, max_length=128, min_length=1, pattern=r"^[!-~]+$"
        ),
    ):
        try:
            result, created = store.enqueue(payload, idempotency_key or str(uuid4()))
        except IdempotencyConflict:
            raise HTTPException(409, "Idempotency key already belongs to different input") from None
        return JSONResponse(
            result,
            status_code=202 if created else 200,
            headers={"Location": f"/api/v1/jobs/{result['id']}"},
        )

    if settings.web_dir.is_dir():
        app.mount("/", StaticFiles(directory=settings.web_dir, html=True), name="web")
    return app
