# DriftWatch project status

## Update, 17 November 2026: research pivot (current authority)

Research direction and scope now follow [the strategy review](docs/planning/RESEARCH_STRATEGY_REVIEW_2026-11-17.md) and decision D-2026-11-17-01. The primary paper checks the runtime-dependent assumptions behind real ADRs with executable Assumption Check Specifications. Grading uses execution-based ground truth. The paper builds on the stated limitations of Su et al. (ICSA 2026).

**Implemented and verified:** package `src/driftwatch/runtime/` (standard library only), covered by 23 new tests in `tests/test_runtime_acs.py`:
- ACS schema `acs-v1`;
- injection-safe PromQL builder;
- abstaining evaluator `acs-eval-v1` with reason codes;
- Prometheus client;
- OpenAI-compatible LLM adapter (Gemini/Groq/OpenRouter/Ollama) with JSONL record/replay;
- catalogue-validated translator `translate-v1` with a repair step;
- deterministic template baseline `template-v1`.

The full suite gives 133 tests OK on SQLite, and Ruff is clean.

**Data:** the Su et al. replication package is stored with provenance in `data/external/su2026/` (CC BY 4.0).

**Not yet done:**
- No live LLM call has been made.
- No testbed is running.
- No assumption has been selected.
- No experiment has run.
- No result exists.

**Testbed (also 17 November):** a Sock Shop prod + staging testbed with Prometheus, k6 and a scenario controller (`testbed/`) is running and verified with engineering smoke runs only. A live Gemini call (`gemini-3.1-flash-lite`) produced a valid ACS. Tests: 134 OK.

**Next:**
1. ~~Testbed~~ Done.
2. Selection of the runtime-checkable assumption sample from the Su et al. decisions.
3. Direct-LLM and raw-PromQL baselines.
4. Experiment runner.

The text below describes the state on 3 November and remains for history.

**Updated:** 3 November 2026. This file describes current evidence, not historical intermediate states.

## Current direction

Build the complete college-pitched product: all GitHub inputs, six analysis stages, relational/vector storage, scheduled monitoring, external model integration, and a web application with ADRs, assumptions, evidence, history, recommendations and alerts. Runtime telemetry extends the original diagram for traffic/workload assumptions.

**Research and publication are required now as a parallel workstream. RP-01 is PENDING:** at least one peer-reviewed DriftWatch paper must be published through a credible open-access route. Product completion, a preprint, submission or acceptance alone does not close this requirement. No publication is claimed to exist.

One developer has approximately one month of coding-assistant access remaining and several months until college completion. There is no existing deployed application to monitor. The target is a four-week integrated prototype with literature/protocol/pilot/baseline/manuscript work running alongside it, followed by expanded evaluation, hardening and paper completion/review/publication. The exact expiry, academic deadline and provider/hosting budget remain unconfirmed.

Read the [master plan](docs/planning/MASTER_PLAN.md), [delivery requirements](docs/planning/FULL_SYSTEM_DELIVERY_PLAN.md), [architecture](docs/architecture/FULL_SYSTEM_ARCHITECTURE.md) and [research design](docs/research/FULL_SYSTEM_RESEARCH_PLAN.md). The [documentation guide](docs/README.md) explains authority and history.

## Implemented foundation

### Current increment: P2a IN_PROGRESS, real owned repository

The project lead requested real data and confirmed no other owned repository is available. The active product flow now uses DriftWatch's actual committed Git history; no GitHub or LLM credentials are needed for this phase. Existing deterministic fixtures remain isolated engineering tests, not product evidence or paper data.

**Latest increment:** frozen reviewed-assessment checks and imported-file lineage are implemented. The actual owned-source check is **BLOCKED with no aggregate status** because a human-confirmed specification, verified time boundary and finalized human relations are missing; some potentially in-scope patches are unavailable. The existing AI documentary label is not promoted to human evidence. The app can import an actual earlier commit, compare exact file versions and export the result without carrying interpretations/labels across snapshots.

- [Assessment bridge](src/driftwatch/application/reviewed_assessment.py) captures source/review digests, sequence, current spec and actual information-availability boundary in a durable job. Historical results retain their original records; content/time/sequence tampering and stale spec selection are rejected. Explicit reviewed scope/checkability/atomicity are required. A verified first-parent file-addition proxy is available only when the quoted passage was present then; it is never labelled actual adoption time. Only finalized human relations may reach the unchanged legacy conservative evaluator.
- [Lineage service](src/driftwatch/application/source_lineage.py) verifies ancestry and compares object/mode identities from two real imports. The live initial-to-current historical comparison found **62 unchanged and 3 modified files**, with no added/deleted/renamed files in this actual case. A path containing spaces survived the comparison/export. Modified-rename and broader mutation cases are not claimed verified.
- [Assessment UI](web/src/AssessmentPanel.tsx), [source comparison UI](web/src/SourceLineagePanel.tsx), authenticated context/spec/job routes and import-history filtering are available. BLOCKED check execution is separate from an assumption status. Current versus historical review-set markers and frozen exports retain audit context.
- **Latest validation:** 110 tests passed on PostgreSQL and 43 application/operations/repository/review/bridge checks passed on SQLite, with zero failures/errors/skips. Ruff, frontend type/build, real-source restart/export and both browser workflows passed. Source manifest `32add69d187ea8bed2e8c6df40f42bfe5ef3e8f70a74afd02637412a52daabf9`, migration remains `0003_source_reviews`; evidence `artifacts/phase-gates/foundation/20261103T125721Z/`. The live bridge export has no aggregate status and zero finalized human relations. The historical import has zero copied review records. No new Git history or human judgments were invented for these checks.

- [Read-only importer](src/driftwatch/application/local_git.py) reads a pinned commit from a server allowlist using an isolated Git object view. Compose mounts only this repository's `.git` read-only. It does not execute repository code/config/hooks, check out files or fetch remotes.
- Authenticated APIs queue idempotent real-source imports, persist snapshots/documents/patches in durable job results and export exact source. The [dashboard](web/src/main.tsx) shows real imports, source bytes/spans/fingerprints, commit metadata and unreviewed patches; it hides the old synthetic demonstration history/action.
- Observed at commit `3dfd8449d2f395f9eb145c2c87bf25c3de75bdf4`: **65 files, five eligible decision-related documents, four commits, zero supported explicit assumption entries**. Existing committed documents remain verbatim. No assumptions, relation labels, reviewed outcomes or traffic measurements were invented.
- [Real-history integration checks](tests/test_local_repository.py) create no artificial Git history. Live API/browser checks import/export the real source and distinguish successful import from any assessment. The [operating guide](docs/development/REAL_REPOSITORY_IMPORT.md) documents scope and limits.
- [Source-review service](src/driftwatch/application/reviews.py), migration `0003_source_reviews` and the [review UI](web/src/ReviewPanel.tsx) now persist exact source-span interpretations, original relation annotations, explicit revisions and adjudication records. Append-only per-import sequence numbers, idempotency and expected-review digests protect history and stale resolution. AI-origin records never count as human agreement; local actor names remain self-declared and independence unverified.
- **One genuine project-lead confirmation is saved:** “DriftWatch must retain the original source passage and keep human labels separate from model suggestions.” The project lead explicitly confirmed it in chat; Codex recorded it on their behalf through the live UI, against line 45 of the actual committed architecture document. Its original quote, entry method and confirmation context are preserved. This is a design rule, not verified runtime compliance or independent research annotation. Adoption time stays unknown. All 37 materialized-patch review tasks remain MISSING_REVIEW; no human patch labels or adjudications were invented.
- The project lead then delegated one patch-label choice. Codex recorded **SUPPORTS** for the actual commit that adds the documented rule, with origin **AI_ASSISTED_ENGINEERING_REVIEW**, not HUMAN_DECLARED. The real-source rationale is about the documented requirement, not runtime compliance. The UI displays/links/exports both originals; both survived an API restart. The AI judgment contributes zero human annotation IDs, leaves all 37 tasks MISSING_REVIEW and produces no aggregate status.
- **Previous review-increment verification:** 103 PostgreSQL tests and 36 SQLite checks passed at source manifest `eb37628c1a2076a3fd296c7d8f741ddfbd5e9725f8675cf3a7bc2ebe87fe20e1`; evidence `artifacts/phase-gates/foundation/20261103T120731Z/`. A real PostgreSQL dump/restore preserved the genuine confirmation and isolated snapshot rows, then resumed a real queued import; evidence `artifacts/phase-gates/P2a/20261103T120932Z-review-restore/`. Subsequent delegated-AI-review UI/restart evidence is in `artifacts/phase-gates/P2a/20261103T121438Z-delegated-ai-review/`.
- **Previous importer verification:** 96 PostgreSQL tests and 29 SQLite checks passed at source manifest `c23f5bcb8a819db38f39cdbedb42d975a5b047a6d82b3758059209515171d949`; evidence `artifacts/phase-gates/foundation/20261103T113320Z/`. Host/container source outputs matched. That earlier import had no relation labels; the subsequent explicitly AI-authored judgment above is a separate review record.
- **Still open in P2a:** semantic assumption/claim lineage and explicit re-confirmation across imports; live positive finalized-human assessment and human disagreement/adjudication verification; the complete rename/delete/malformed/path/large-content/security/time/failure matrix. The bridge adapter and file-version comparison are implemented, but their entire acceptance matrix is not passed. P2a remains IN_PROGRESS; P2b cannot start. Existing missing judgments stay missing rather than fabricated.

Earlier P0/P1 gate evidence below applies to its recorded source. The current acceptance UI intentionally replaces the synthetic demonstration with real-source inspection following the user's instruction. The legacy evaluator remains under regression tests; real imports are never reported as evaluated assumptions.

### Application increment: P0/P1a/P1b PASS

- [Package configuration](pyproject.toml) installs the core independently, with optional app/dev dependencies and a CLI. The legacy evaluator/domain/CSV semantics remain unchanged.
- [FastAPI service](src/driftwatch/application/api.py) provides health/readiness, authenticated synthetic-case retrieval, durable job submission, bounded lists and inspectable job results. It enforces a local API key, request-size/origin/Host limits and idempotency conflicts.
- [SQL persistence](src/driftwatch/application/storage.py) and [Alembic migration](src/driftwatch/application/migrations/versions/0001_assessment_jobs.py) store input, state, provenance references, results and failures in PostgreSQL. A [separate worker](src/driftwatch/application/worker.py) processes the real offline evaluator with lease recovery, attempt limits and fencing of obsolete workers.
- The [versioned HTTP envelope](src/driftwatch/application/contracts.py) preserves the v1 lower decision boundary and adds an explicit upper knowledge boundary with declared evidence-availability checks. It accepts only labeled synthetic engineering inputs in this first increment; it is not the planned complete runtime v2 schema.
- The original React increment supported synthetic offline assessment. The current interface replaces that action with real repository imports, automatic progress updates, source inspection and export; it publishes no assessment status for unreviewed imports.
- [Compose](compose.yaml), a [pinned multi-stage image](Dockerfile) and [Windows startup script](scripts/dev.ps1) run PostgreSQL, a migration job, API, independent worker, scheduler and local outbox dispatcher. Database and API ports are loopback-only. Local data uses a named Docker volume; secrets are generated into ignored `.env` without being printed or overwritten.
- [Development instructions](docs/development/LOCAL_DEVELOPMENT.md), [restart/failure acceptance script](scripts/verify_local.py), [browser checks](scripts/browser_smoke.py) and a [CI configuration](.github/workflows/ci.yml) are present. Hosted CI has not been run.

P1 is complete in its declared local scope; durable execution is described below. This is not full-product completion. Single-operator key authentication remains; GitHub/user membership authorization, repository-connected jobs, online service/deployment scope and remaining gates are still open.

### Durable execution increment: P1b verified

- [Execution models](src/driftwatch/application/models.py), [operations](src/driftwatch/application/operations.py) and [migration v2](src/driftwatch/application/migrations/versions/0002_durable_operations.py) add immutable schedules/windows, visible missed gaps, attempt history, transactional outbox and process heartbeats. Populated v1 upgrades preserve input/results without inventing history.
- Workers renew fenced leases, use bounded jittered retries and enforce queue/concurrency limits. Failed jobs and dead letters have explicit idempotent replay with preserved history.
- Independent scheduler/dispatcher processes and authenticated workspace-scoped operations endpoints support inspection. The dispatcher records durable local receipts; external notifications remain planned. UI polling handles `RETRY_WAIT`.
- [Recovery drill](scripts/verify_recovery.py) uses new isolated synthetic databases, actual abrupt child exits and pg_dump/pg_restore. The [runbook](docs/development/LOCAL_DEVELOPMENT.md) documents commands and limits. All three live execution roles were observed healthy.
- [Research execution metadata](docs/research/EXECUTION_METADATA.md) separates source availability, schedule slots, queue/attempt/retry/dispatch delays and snapshot loss. These are engineering findings, not paper results.

### Existing offline core

- [Domain contracts](src/driftwatch/domain.py), [CSV contracts](src/driftwatch/csv_contracts.py), [adapters](src/driftwatch/csv_adapters.py) and [integrity checks](src/driftwatch/integrity.py) validate existing offline records.
- [Discovery](src/driftwatch/discovery.py) extracts explicitly formatted assumptions and ranks later local-Git evidence. Its extractor currently supports the exact `## Assumptions` section and `- [stable-id] text` entries.
- [Materialization](src/driftwatch/materialization.py) preserves per-file patches and fingerprints; the [candidate bridge](src/driftwatch/candidate_bridge.py) exports unlabelled candidate evidence.
- [Review workloads](src/driftwatch/workload.py), [annotation ingestion](src/driftwatch/annotation_ingestion.py) and the [finalized assessment bridge](src/driftwatch/finalized_assessment.py) preserve independent labels and adjudication.
- [Assessment](src/driftwatch/assessment.py) and [workflow](src/driftwatch/workflow.py) produce conservative offline statuses with provenance.
- The [offline demonstration](examples/synthetic_offline_demo/README.md) uses clearly labeled synthetic fixtures.

These components now feed the local web application. They do not yet collect GitHub/runtime signals or establish an evaluated research method.

## Verification

- **91 tests passed** on dedicated PostgreSQL: 67 existing regressions, 13 application and 11 operations tests; zero failures/errors/skips. The 13 application and 11 operations tests also passed on SQLite. Final source manifest `8b9ce89e622ca59508efde5acae41cfe35ab2ef8947a9945062fe4638c924aef`; migration `0002_durable_operations`.
- Actual child processes crashed at claim/precommit/postcommit/local-receipt boundaries and recovered. Three competing schedulers and three workers preserved unique windows/effects. Real isolated PostgreSQL dump/restore matched all snapshot rows/revision and resumed queued work: zero unexpected saved rows lost; one deliberate post-snapshot job absent as expected. Local restore-plus-resume took 0.5619 seconds on this small fixture, not a production recovery target. See the [gate log](docs/planning/PHASE_GATE_LOG.md).
- TypeScript/React production build and scoped Ruff checks passed. Desktop/mobile browser checks passed for key rejection, submission, computed result/evidence, layout and disconnect. Screenshots are local ignored engineering artifacts.
- The Compose stack built and became healthy. An actual stopped-worker/API-restart check preserved a queued job, then completed it after the independent worker restarted; an invalid-reference job failed without publishing a conclusion. This is engineering acceptance, not research accuracy.
- Docker Desktop's Linux engine was started successfully during implementation. PostgreSQL is healthy; the app is served at **http://127.0.0.1:8010**. Port 8000 could not be bound on the host, so it remains internal to the container. Python 3.13.9 and Node 20.19.0 were used on the host.
- Earlier cleanup verification is historical in the [cleanup manifest](docs/archive/2026-11-03/CLEANUP_MANIFEST.json). Source/pilot data and M0 were retained; the offline demo README's incorrect "before cutoff" description was corrected to "after cutoff" to match the unchanged fixture and evaluator.

## Still planned

GitHub/user authorization and remote collection; repository-discovery jobs/review in the UI; pgvector indexing/search; online runtime/deployment contracts; external LLM pipeline; telemetry connector; recommendations; external notifications; full retention/deletion/production-backup hardening and remaining release checks are still planned. The PostgreSQL image includes pgvector, but no vector-search feature is claimed implemented.

Research feasibility, independent reference labels, controlled comparative experiments, calibration, novelty, paper submission, acceptance and publication are not established. No benchmark accuracy or real-traffic result exists. Planned acceptance checks and performance targets are not passed checks.

## Research records retained

The original repository pilot remains **NOT STARTED**. Its last recorded preflight is **6 PASS / 10 UNRESOLVED / 0 FAIL**, not a fresh readiness determination. [M0](docs/planning/M0_DECISION_RECORD.md), [pilot contracts](docs/research/PILOT_DATA_DICTIONARY.md), [preflight](docs/research/PILOT_PREFLIGHT_CHECKLIST.md) and [raw metadata discovery](data/pilot/metadata_discovery/2026-10-18/) remain preserved.

The raw `initial`/retry files and license/path audits carry provenance and are retained. No repository-content pilot, annotation study or runtime experiment was executed in this cleanup. Earlier source/data prerequisites are not implicitly cleared. Controlled testbed measurements will be labeled separately from public-repository observations and organic production traffic.

The project previously committed to pursue a credible open-access publication route, investigating options without mandatory publication fees first. A specific venue, eligibility, registration cost and publication arrangement remain unverified.

## Next implementation milestone

1. **Continue P2a:** semantic claim re-confirmation/lineage across source imports, positive finalized-human assessment verification and the remaining mutation/provenance/failure matrix. File comparisons and guarded assessment jobs now work; this does not close the full phase. Evidence is in the [gate log](docs/planning/PHASE_GATE_LOG.md).
2. Complete every P2a checklist and test before recording PASS and starting P2b identity/GitHub installation.
3. Proceed through P2c remote collection and subsequent gates, testing and recording PASS at each boundary.
4. Follow the remaining runtime/retrieval/model/UI/release gates in the [detailed phase guide](docs/planning/FULL_SYSTEM_DELIVERY_PLAN.md). Research outputs are required throughout; its formal branch advances when its own prerequisites pass. RP-01 remains mandatory.

The phase guide contains 20 testable steps and 79 required verification scenarios, retaining all 32 requirement IDs and A01-A13. Subsequent implementation and actual verification closed P0/P1a/P1b; later boxes remain unchecked. The current 91-test and recovery evidence is recorded above and in the gate log.

Every original diagram capability remains required at final completion. The [delivery plan](docs/planning/FULL_SYSTEM_DELIVERY_PLAN.md) defines the order and the evidence needed to close each requirement.

## Status vocabulary

**Planned:** specified. **Implemented:** code exists. **Verified:** a named check passed. **Research-evaluated:** measured under the study protocol. **Submitted**, **accepted** and **published** are separate publication states.
