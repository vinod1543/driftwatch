# Local application foundation

## Implemented scope

The active React/FastAPI flow imports real committed Git history through PostgreSQL-backed jobs and an independent worker. It displays exact decision documents, commits and unreviewed patches with fingerprints and exports. It does not invent assumptions or assign assessment outcomes to an unreviewed import. See [real repository import](REAL_REPOSITORY_IMPORT.md) for configuration, actual observations and limits. The existing offline evaluator remains under isolated automated regression tests.

It is a single-operator local installation. The local API key does not implement user accounts, GitHub installation authorization or production multi-user tenancy. Durable schedules, retries and an outbox with a local receipt sink are available. Runtime collection, semantic search, external models, external notifications and recommendation generation remain later increments. The HTTP envelope is `offline-assessment-request-v1`; it is not the proposed full runtime v2 domain schema.

## Start on Windows

Prerequisites: Python 3.11+ and Docker Desktop with a running Linux engine. Node is needed for frontend development on the host; the container build supplies its own pinned Node base.

From the repository root:

```powershell
.\scripts\dev.ps1
```

The script installs locked dependencies in `.venv`, installs the local package, creates `.env` only if absent, builds the frontend/application image, starts PostgreSQL, applies migrations and waits for API readiness. Existing `.env` credentials and named data volumes are retained.

Open **http://127.0.0.1:8010**. Copy the value of `DRIFTWATCH_API_KEY` from the ignored local `.env` file into the connection form. Keys are not printed by setup and the UI holds the key only in tab memory. Select the approved `driftwatch` repository and import its committed history. Inspect source documents, actual commits and unreviewed patches, then export the snapshot. No GitHub or model key is needed for local Git reading.

Port 8010 is the host application port; 8000 is internal to the API container. PostgreSQL is exposed only on loopback at port 54329. Data is stored in the named `driftwatch-postgres` volume, not a OneDrive database file. Credentials, local builds and generated acceptance artifacts are ignored by Git.

To stop services without deleting data:

```powershell
.\scripts\dev.ps1 -Stop
```

For diagnosis, use `docker compose ps` and `docker compose logs api worker scheduler dispatcher migrate`. Do not publish `.env` or output from commands that expand secret configuration. Do not remove volumes to repair a startup failure.

## Manual setup and execution

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-app.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m driftwatch.application.cli init-local
docker compose up --build -d --wait
```

For host development, keep only the database container running, apply migrations, and start API and worker in separate terminals:

```powershell
docker compose up -d db
.\.venv\Scripts\python.exe -m driftwatch.application.cli migrate
.\.venv\Scripts\python.exe -m driftwatch.application.cli serve
# Separate terminal:
.\.venv\Scripts\python.exe -m driftwatch.application.cli worker
# Separate terminals when schedules/local delivery are needed:
.\.venv\Scripts\python.exe -m driftwatch.application.cli scheduler
.\.venv\Scripts\python.exe -m driftwatch.application.cli dispatcher
```

Do not run a host API and a container API on the same host port. The API serves `web/dist` when that directory exists. For frontend development, run `npm ci` then `npm run dev` inside `web`; Vite proxies API calls to the host API on 8010. The build command is `npm run build`.

## API behavior

- `GET /openapi.json`: API schema without credentials or stored inputs. CDN-dependent Swagger/ReDoc pages are disabled; the local UI and API schema work without external scripts.
- `GET /health/live`: process health; `GET /health/ready`: database migration readiness. Neither implies worker availability or successful analysis.
- Authenticated `GET /api/v1/repositories`, `POST /api/v1/repository-imports`, and `GET /api/v1/repository-imports/{job_id}/export` provide approved source IDs, durable real imports and exact snapshot export. Arbitrary filesystem paths are not HTTP inputs.
- Legacy `/api/v1/demo-case` and `/api/v1/assessment-jobs` remain compatibility/test endpoints for the old offline slice. The active UI does not invoke them or display fixture assessments as real evidence.
- Authenticated `POST /api/v1/assessment-jobs`: persist input and return `202` with a job ID. No assessment runs inside the request handler.
- Authenticated `GET /api/v1/jobs` and `GET /api/v1/jobs/{id}`: progress and persisted results/input. Lists are bounded and exclude full input.
- `Authorization: Bearer ...` is required for application endpoints. An optional `Idempotency-Key` repeats the same canonical request without duplicating it; reusing it with different input returns `409`.
- Malformed HTTP envelopes return `422`. Invalid CSV relationships or inadmissible declared evidence times produce a persisted `FAILED` job, with no conclusion. Failed processing is separate from an actual `UNCERTAIN` assessment.
- Body size is limited to 1 MiB, with bounded row counts. Foreign-origin writes and untrusted Host headers are rejected. User content is rendered as text, not injected HTML.

Both API and worker scope queries by configured workspace. This internal boundary is tested but does not substitute for the future membership/authentication model.

## Durable execution and time semantics

The worker claims eligible queued/retry work or expired work with a renewable lease. PostgreSQL uses short workspace advisory locks for admission/capacity and row locking with `SKIP LOCKED`; a token and expiry fence obsolete workers. Lease renewal runs during processing. Default limits are three attempts per batch, eight active jobs and 1,000 pending jobs per workspace. Bounded exponential backoff with jitter ranges from one to 60 seconds. Repeated failures end visibly; invalid assessment records fail immediately. The UI continues polling during `RETRY_WAIT`.

Attempt history and terminal outbox events persist with the result in one transaction. The dispatcher delivers to a durable local receipt keyed by event ID. A crash between receipt and acknowledgment can repeat delivery without duplicating this local effect. This is at-least-once transport; external email/webhook behavior is not implemented. No raw provider exception or configured credential is placed in execution error fields.

Schedules persist immutable input/specification, next due cursor and one job per slot. A tick considers up to ten due schedules, up to 25 windows each and 50 jobs total, subject to queue capacity. Older slots outside the configured catch-up horizon become compressed visible `GAP` ranges. Capacity does not advance an unmaterialized eligible slot. A scheduled offline fixture repeats the same frozen assessment; it does not collect new repository content or traffic.

Authenticated operations endpoints (also described in `/openapi.json`):

- `GET /api/v1/operations/health`: process heartbeats, roles and actual job/outbox state counts. Heartbeats expire after 15 seconds; these infrastructure states are separate from assessment status.
- `GET /api/v1/jobs/{id}/attempts` and `POST /api/v1/jobs/{id}/replay`: inspect attempts or explicitly replay a failed job using `{"expected_attempt": N}`. Stale state returns `409`; identical replay requests are idempotent. Replay grants one bounded attempt batch and preserves old history/events.
- `GET/POST /api/v1/schedules`: create using `name`, `payload` (the existing assessment envelope), timezone-aware `start_at`, `interval_seconds` (10-86,400) and `catch_up_seconds` (0-604,800; default 3,600). Up to 100 schedules per workspace.
- `PATCH /api/v1/schedules/{id}` with `{"enabled": false}` or `true`; `GET /api/v1/schedules/{id}/windows` exposes materialized slots and gaps. Changed specifications require a new schedule.
- `GET /api/v1/outbox` and `POST /api/v1/outbox/{id}/replay` with `expected_attempt` inspect or requeue dead letters. Lists and all lookups are workspace scoped. A full job queue returns `429` with `Retry-After`.

Worker, scheduler and dispatcher have independent heartbeat-based Compose health checks. The CLI supports their `--once` mode, and `health --role worker` (or scheduler/dispatcher) returns a nonzero exit code for stale/missing role heartbeats. API readiness checks schema connectivity only. A brief stale-health grace period after abrupt process death is intentional.

The wrapper requires an explicit upper `knowledge_as_of` and declared availability for each evidence record, and rejects future events/versions/retrievals/search completion. The underlying `cutoff_time` remains the legacy lower decision boundary. Availability is supplied by the synthetic fixture, not independently established historical availability. No runtime service/deployment claim is made by this increment.

## Verification commands

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m ruff check src/driftwatch/application tests/test_application.py scripts/browser_smoke.py scripts/verify_local.py
```

Application tests use an isolated temporary SQLite database by default. Set `DRIFTWATCH_TEST_DATABASE_URL` to a dedicated PostgreSQL test database to exercise PostgreSQL; each test uses a unique workspace. Do not point tests at research or production data. The legacy core remains dependency-free; application tests skip when application dependencies are absent. The full suite requires the app/dev extras.

With the Compose application running:

```powershell
.\.venv\Scripts\python.exe scripts/verify_local.py
.\.venv\Scripts\python.exe scripts/browser_smoke.py --channel chrome
```

The first command stops the worker, submits/reuses a real-source import, restarts the API, verifies persisted identity/state, resumes processing, verifies idempotency and rejects an actual blob ID where a commit is required. Its report distinguishes newly queued from previously completed work. It writes `artifacts/local-acceptance.json`. The browser command uses installed Chrome to check authentication, real import, source display/export, mobile overflow and disconnect, with local ignored screenshots/JSON under `artifacts/`. Without installed Chrome, install a Playwright browser and omit `--channel chrome`.

These are engineering checks, not research experiments or benchmark performance. CI is configured in the repository but its hosted run is not verified until actually executed after a push.

## Isolated crash and restore drill

```powershell
.\.venv\Scripts\python.exe scripts/check_foundation.py
.\.venv\Scripts\python.exe scripts/verify_recovery.py
```

The first command captures regression/build/browser/restart evidence and source hashes. The second creates fresh `dw_recovery_<random>` and `dw_restore_<random>` databases on the local Compose PostgreSQL server, containing only synthetic engineering records. It tests populated forward migrations on PostgreSQL/SQLite, abruptly exits child workers at claim/precommit/postcommit/receipt boundaries, runs competing scheduler/worker processes, and performs actual `pg_dump -Fc` and `pg_restore` into the newly created, verified empty restore database.

The drill compares all saved rows and the migration revision, checks expected loss of a deliberate post-snapshot job, resumes a restored queued job, and records archive SHA-256 and measured durations. Reports/dump are ignored under `artifacts/phase-gates/P1b/`. Isolated databases are retained for inspection; the drill never drops, truncates or restores over application/research data. It rejects a non-loopback source configuration. Do not change its destination to an existing database.

Startup applies forward migration `0003_source_reviews` after the original jobs/operations migrations; it never downgrades automatically. Source review records and their explicit version history are documented in the [real repository guide](REAL_REPOSITORY_IMPORT.md). Existing v1 inputs/results are preserved without inventing earlier attempt/event history. Restore from a verified backup for rollback; the explicit migration downgrade discards new operations history and is not a recovery procedure. This local snapshot drill does not establish a production backup service, point-in-time recovery or production RPO/RTO. See [execution metadata](../research/EXECUTION_METADATA.md) for time and reproducibility limits.
