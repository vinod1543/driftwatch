# DriftWatch full-system architecture

**Planning date:** 3 November 2026.  
**State:** Selected implementation direction for the full college product; not a claim of implementation, deployment, security certification, research validity, or novelty.  
**Scope authority:** The user's 3 November instruction requires every functional block of the original pitched diagram. This expands the earlier repository-only research prototype. Historical study protocols and collected-record contracts must remain identifiable by version.  
**Delivery constraints:** One developer, one month of remaining Codex subscription, several months to the college deadline, and no existing deployed application access. Target a four-week integrated local prototype followed by research and hardening. The prototype's complete feature coverage is distinct from production maturity.

## 1. Product boundary and architectural approach

Research is a mandatory parallel workstream from week one. Implement the provenance/export contracts, baseline interfaces and experiment logging alongside product features so the research plan can be executed. The overall project retains required publication milestone RP-01 until a peer-reviewed paper is published; a running application does not close it. Unresolved research findings can change the method/study but do not make research optional.

DriftWatch tracks explicit assumptions behind architecture decisions and presents time-bounded, source-linked assessments. It combines repository evidence with optional runtime evidence from an application owner. Repository connection alone enables repository assessment; it never implies access to application traffic. A contradicted assumption prompts review of the decision rather than proving the decision is wrong.

Build a **modular Python/FastAPI application, a separate durable worker, and a scheduler**, sharing one versioned domain package. Use **React with TypeScript** for the web application and **PostgreSQL with pgvector** for authoritative records and vector retrieval. Use a **Prometheus read-only connector** for runtime measurements and OpenTelemetry-compatible instrumentation in the evaluation applications. External language models sit behind an explicit provider adapter and data-egress policy.

This arrangement implements the complete diagram while keeping deployment small enough for a college team. Separation of modules and processes provides clear responsibilities without requiring microservices, Kafka, Kubernetes, or an agent swarm. Introduce those only after a measured bottleneck or deployment requirement justifies them.

The initial supported release is a single organization/private pilot installation, with tenant identifiers and authorization boundaries designed from the beginning. Public multi-tenant hosting requires an additional isolation and operational review. A single VM pilot is not a highly available service.

## 2. Complete diagram mapping

Every pitched block has a delivery responsibility:

1. **Input layer:** GitHub App access to selected repositories; Markdown ADRs; source files; commits/pushes; pull requests; issues/comments; discussions; configuration; documentation; and tests. Each connector reports supported, disabled, denied, unavailable, and failed states separately.
2. **Data ingestion:** verified webhooks and authenticated scan requests, initial snapshots, incremental API collection, immutable artifact versions, ADR parsing, and scheduled reconciliation.
3. **Change detection and relevance filtering:** content/version comparison, path and symbol hints, explicit assumption links, lexical retrieval, semantic retrieval, and optional LLM relevance classification. Filtering is recorded and evaluated for missed evidence.
4. **Evidence retrieval:** combined lexical and vector retrieval over eligible source versions, with exact source spans and access/scope constraints. Runtime evidence is retrieved as structured observations rather than embedded raw time series.
5. **Assumption analysis:** schema-constrained LLM proposals for textual evidence, deterministic evaluation for approved numeric checks, and reviewer confirmation/override with separate provenance.
6. **Result aggregation:** versioned policies produce `SUPPORTED`, `CONTRADICTED`, or `UNCERTAIN`, plus freshness, conflict, coverage, and processing-health information. History is append-only.
7. **Recommendation engine:** evidence-linked investigation suggestions, missing-instrumentation guidance, and ADR review/update drafts. Recommendations do not execute changes.
8. **Storage layer:** relational records and a logical vector store, plus encrypted raw-artifact storage and references to time-series data.
9. **Scheduled monitoring:** daily/weekly repository reconciliation, configurable runtime evaluation, evidence expiry checks, missed-job recovery, and stale-connection reporting.
10. **External LLM:** configurable provider/model for extraction, relevance proposals, textual assessment, explanations, and recommendation wording. Model outputs remain distinct from evidence.
11. **Web output:** GitHub authorization/repository selection, ADR and assumption browser, review workflow, dashboard, evidence explanations, historical trends, connection health, alerts, and notifications.

The runtime connector is an additional input supporting traffic/workload assumptions. It complements rather than replaces the originally pitched GitHub inputs.

## 3. Deployment and data flow

```mermaid
flowchart TD
    GH[GitHub App: selected repositories and webhooks] --> API[FastAPI: authentication, configuration, ingestion]
    UI[React web application] --> API
    API --> DB[(PostgreSQL: domain records, jobs, outbox, pgvector)]
    SCH[Scheduler and reconciliation] --> DB
    DB --> WORK[Durable worker: versioned pipeline stages]
    WORK --> COLLECT[GitHub collectors and immutable snapshots]
    COLLECT --> STORE[Encrypted artifact storage]
    COLLECT --> DB
    WORK --> RET[Scope and time filtering; lexical and vector retrieval]
    RET --> ANA[Evidence analysis and deterministic aggregation]
    ANA --> LLM[Policy-controlled model adapter]
    LLM --> ANA
    ANA --> DB
    LOAD[Repeatable workload generator] --> APPS[Project-owned demo application; later pilot apps]
    APPS --> PROM[Prometheus time-series backend]
    APPS -. optional export profile .-> OTEL[OpenTelemetry Collector]
    OTEL --> PROM
    PROM --> OBS[Read-only observations connector]
    WORK --> OBS
    OBS --> ANA
    DB --> NOTIFY[Notification dispatcher]
    NOTIFY --> INAPP[In-app alerts; configured external channel]
    API --> UI
```

The worker makes authorized outbound requests; a model response cannot issue network requests, change connector destinations, or run repository code. The API responds from persisted data and job state rather than waiting for an entire scan. The diagram's engine is one logical backend, implemented as separately restartable API and worker processes.

## 4. Architecture decisions

### A-01: One Python domain package, separate process roles

Retain useful domain, extraction, materialization, annotation, and export functions. Add application services around them. API handlers validate access and inputs, initiate transactions, and expose state; they do not contain research algorithms. Long-running scans, embeddings, model calls, and telemetry queries run in workers. FastAPI describes in-process background tasks and points to larger task systems for distributed work; our durable jobs must survive API restarts. [FastAPI background-task documentation](https://fastapi.tiangolo.com/tutorial/background-tasks/)

Suggested module boundaries are `identity`, `connectors`, `ingestion`, `assumptions`, `retrieval`, `assessment`, `runtime`, `recommendations`, `notifications`, `research`, and `operations`. Shared domain records have no HTTP or database dependency. Schema migrations use Alembic; persistence uses SQLAlchemy. Pin compatible dependency versions in a lockfile when implementation begins and record the evaluated versions.

### A-02: PostgreSQL plus pgvector

Use PostgreSQL for transactions, referential integrity, full-text retrieval, versioned history, and job/outbox storage. pgvector implements the vector-database capability in the diagram. Qdrant and Chroma were examples in the pitch; a second database is not needed to deliver semantic search. Keep a `VectorIndex` interface so migration to Qdrant remains possible if measured scale warrants it.

Start with exact vector search on the authorized, time-eligible candidate set. Add approximate indexes only after recall and latency measurement. Approximate pgvector searches can return fewer results after filters; the official documentation discusses iterative scans and tenant partitioning. An empty filtered ANN result is not proof that relevant evidence is absent. [pgvector documentation](https://github.com/pgvector/pgvector#filtering)

Every vector row includes tenant, repository, artifact version, source span, embedding model/version, dimensions, content fingerprint, and embedding-policy version. New embedding models create a new index namespace; never compare incompatible embedding spaces. Enforce authorization in SQL and again on retrieved artifact IDs. Partition tenant data before approximate indexes if shared indexes affect isolation or recall.

### A-03: Durable database jobs first

Use a small PostgreSQL-backed queue with a documented job contract, bounded concurrency, leases, and retry policy. Claim jobs transactionally with `FOR UPDATE SKIP LOCKED`; PostgreSQL explicitly identifies queue-like access as a suitable use of this feature. Commit the claim before making network calls. [PostgreSQL SELECT documentation](https://www.postgresql.org/docs/current/sql-select.html)

Keep `JobQueue` as an interface. Revisit a managed queue or Celery-backed deployment only if measurements show sustained contention or queue operational needs beyond the implemented contract. The initial design must pass crash/replay tests; choosing PostgreSQL does not itself guarantee correct queue behavior.

### A-04: GitHub App, least privilege

Use installation-scoped repository access, restricted to repositories the owner selects. Request read access to contents, pull requests, issues, and discussions where used; deployments read access only when deployment mapping uses that source. Confirm the exact API/webhook permission matrix during connector implementation. Do not request repository write or administration permissions for analysis. GitHub documents permissions by API and webhook capability. [GitHub App permissions](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/choosing-permissions-for-a-github-app)

Browser sign-in and installation authorization are separate checks: a signed-in user is not automatically entitled to every repository installed on an organization. Maintain explicit tenant memberships and repository grants, refresh them, and revoke access on uninstall, membership removal, or repository removal.

### A-05: Metrics first, traces/logs as extensible evidence

Prometheus is the first runtime connector. Instrument the evaluation apps using OpenTelemetry-compatible metrics or a Prometheus client with documented names/units. DriftWatch queries bounded historical ranges through the read-only query API and stores the result used for each assessment. The Prometheus API provides query endpoints; adapter tests must cover warnings, partial responses, errors, and empty results. [Prometheus HTTP API](https://prometheus.io/docs/prometheus/latest/querying/api/)

Traces and logs can be linked as supporting evidence but building a general observability backend is outside this system. Keep high-volume raw telemetry in the monitoring backend; preserve bounded aggregates and necessary samples for reproducibility. Public GitHub activity, repository views, synthetic uptime checks, and CPU usage are not substitutes for application request counts.

### A-06: Deterministic evaluation, constrained model proposals

The model proposes candidate assumptions, semantic relevance, text relations, grounded explanations, and monitoring mappings. It cannot manufacture a threshold omitted from the ADR, choose an environment silently, infer absent metrics, execute a query directly, or rewrite reference labels. Numeric computations, unit checks, time boundaries, authorization, citation resolution, deduplication, and aggregation are deterministic.

Model-generated monitor proposals require human confirmation before activation. An approved template compiler produces queries from a typed check specification. Unsupported functions, arbitrary external URLs, unavailable metrics, ambiguous units, or unbounded queries fail validation. A constrained draft may be shown for revision; it does not silently become an operational monitor.

### A-07: User-facing confidence must mean something

The diagram's confidence-score capability is implemented through separate measured indicators: retrieval relevance, evidence coverage, mapping review state, observation quality, and empirical classifier confidence where calibration supports it. An LLM's self-reported number is not a probability of truth. Display `not calibrated` until a held-out calibration study exists. Record the calibration dataset/version and error where a probability is displayed; do not combine unrelated indicators into an unexplained single score.

## 5. Core records and versioning

The following are proposed relational entities, not existing tables:

- **Identity:** `Tenant`, `User`, `Membership`, `RepositoryGrant`, `GitHubInstallation`, `SecretReference`.
- **Sources:** `Repository`, `SourceSnapshot`, `Artifact`, immutable `ArtifactVersion`, `ArtifactSpan`, `ConnectorCursor`, `WebhookDelivery`, and `CollectionRun`.
- **Decisions:** `ADR`, immutable `ADRVersion`, `Decision`, `Assumption`, immutable `AssumptionVersion`, `AssumptionScope`, `ReviewRecord`, and `SupersessionLink`.
- **Runtime:** `Service`, `Environment`, `Deployment`, `TelemetryConnection`, `MetricCatalogVersion`, `MonitorSpecVersion`, `ObservationWindow`, and `ObservationResult`.
- **Inference:** `RetrievalRun`, `CandidateEvidence`, `AnalysisRun`, `EvidenceRelation`, `Assessment`, `AssessmentEvidenceLink`, `Recommendation`, and `ModelInvocation`.
- **Operations:** `Job`, `JobAttempt`, `OutboxEvent`, `NotificationDelivery`, `Schedule`, `AuditEvent`, and `RetentionPolicy`.
- **Research:** `DatasetManifest`, `SplitAssignment`, `Annotation`, `Adjudication`, `ExperimentRun`, and `EvaluationResult`, isolated from operational predictions.

Use tenant-scoped foreign keys where possible, not tenant IDs carried only in JSON. Immutable version rows have a content hash and source locator. Generated identifiers are deterministic where stable inputs permit; an opaque record ID must not expose repository content. Store references to encrypted credentials, never credentials in domain records or exports.

An assessment references exactly one assumption version, scope, evaluation window, evidence set, run configuration, and aggregation policy. Human overrides append a review event and new assessment rather than overwriting the original prediction. ADR edits create new versions; changing the assumption or check starts a new history segment. Old charts remain attached to the old definition.

## 6. Temporal and scope semantics

### Distinct clocks

Store UTC instants internally, preserving timestamp precision and source basis. Display in the user's chosen timezone. Define:

- `decision_effective_at`: evidenced decision adoption, or an explicitly labelled ADR-record proxy.
- `source_event_at`: when the event occurred according to the source; commits retain author and committer times independently.
- `source_version_at`: time a particular artifact content version became valid, where known.
- `available_at`: when that exact version became available to DriftWatch; prospective runs record actual receipt time.
- `retrieved_at`: when this collection obtained it.
- `knowledge_as_of`: latest information the run is allowed to use.
- `observation_start`, `observation_end`: measured runtime interval.
- `assessed_at`: when the assessment was calculated.

Eligibility is predicate-specific. A post-decision-change question requires evidence after the decision boundary. A current-state question can use a source version created earlier if it is still applicable. Historical replay can use only versions known by its declared `knowledge_as_of`; retrieving an edited issue today does not establish its historical wording. Backfilled evidence without reliable historical availability can support retrospective analysis, but not a claimed prospective detection delay.

Runtime queries use explicit interval boundaries, query step, collection delay, and clock-skew tolerance. Mixed or partial windows remain distinguishable. Freshness is a per-evidence/per-check policy; a repo fact need not expire at the same rate as a runtime measurement. Expiry triggers reassessment even if no new source event arrives.

### Deployment identity

Bind runtime checks to `(tenant, repository, service namespace/name, environment, deployment/version)` and a declared scope such as a route group. Maintain a reviewed mapping from deployment version to source commit or build artifact. OpenTelemetry defines service identity/version and deployment environment attributes; actual exported Prometheus labels need a tested adapter mapping. [Service conventions](https://opentelemetry.io/docs/specs/semconv/resource/service/), [Deployment conventions](https://opentelemetry.io/docs/specs/semconv/resource/deployment-environment/)

Do not assume the default branch is deployed. During rolling deployment, partition version-specific checks by version or explicitly define a fleet-level check. If telemetry cannot distinguish mixed versions, the result can describe the fleet observation but cannot establish which commit caused it. Concurrent releases, external dependency changes, and workload changes prevent unsupported causal attribution.

### Existing contract migration

The inspected `assessment.py` uses `cutoff_time` as a **lower decision boundary**: evidence at or before it is non-decisive. Existing discovery/materialization and the finalized annotation bridge follow the same later-evidence idea. Some older documentation describes the opposite boundary. This ambiguity must be resolved before new online features use the contracts.

Preserve the offline `conservative-unanimous-v1` policy and archived fixtures. Introduce a versioned online schema with explicit clocks and a documented adapter; never reinterpret old `cutoff_time` silently. Add `RUNTIME_OBSERVATION` as a typed new-schema artifact, not `OTHER` with hidden semantics. Test boundary equality, timezone normalization, edited sources, late arrival, future evidence, force pushes, restored snapshots, and replay availability. Historical research exports retain their schema and policy version.

## 7. Monitoring specification and evidence quality

Each approved `MonitorSpecVersion` must specify:

1. Original assumption span and version; explicit or inferred classification; responsible reviewer.
2. Predicate type: bounded numerical aggregate, current configuration fact, existence claim, or textual-evidence assessment. Unsupported predicates remain review-only.
3. Service/environment/version and route/workload filters, with excluded health checks and known synthetic traffic where applicable.
4. Metric identity, instrument type, unit, transformation, aggregation scope, and expected dimensions.
5. Threshold and comparison operator; their source or explicitly documented developer interpretation.
6. Window length, query step, evaluation cadence, allowed delay, missingness policy, minimum valid samples, minimum request count when needed, and maximum stale age.
7. Violation persistence, recovery condition, hysteresis, alert severity, and duplicate/cooldown policy.
8. Evidence sources required to assess the predicate and sources that are contextual only.
9. Query timeout, maximum range, maximum returned series/samples, and budget limits.

Start with a restricted catalog: request rate, request payload size where instrumented, read/write workload ratio, and latency conditional on a declared workload. Keep desired performance requirements distinguishable from assumptions explaining an architecture choice. For numerical checks, unit conversion is allowed only for compatible dimensions with a recorded conversion; unknown units are a validation error. Histograms require compatible bucket definitions. Do not average per-instance percentiles or mistake a counter's absolute value for a request rate. HTTP instrumentation conventions provide metric types and units, but the connector must verify what the application actually exports. [OpenTelemetry HTTP metrics](https://opentelemetry.io/docs/specs/semconv/http/http-metrics/)

No request observations are different from a healthy counter showing zero increments. Error ratios and latency estimates with no qualifying requests are undefined. Minimum sample thresholds are selected in the pilot per check; they are not universal statistical guarantees. Store scrape health, observed/expected sample counts, dropped data, NaN/infinite results, warnings, and measurement provenance with each observation.

The first observed request is only the first within retained, connected telemetry. A range aggregate can establish an interval containing activity, not necessarily an exact first-request timestamp. Absolute first-ever traffic requires historical request-level evidence.

## 8. Analysis and aggregation policy

Preserve the diagram's three aggregate statuses, with mandatory qualifiers. `SUPPORTED` means the available admissible evidence supports the predicate within the declared scope and interval; it does not certify all workloads or future operation.

Proposed `scoped-evidence-v2` behavior, to be implemented and evaluated:

1. Reject invalid tenant/source joins, unapproved check mappings, malformed units, and inadmissible time scopes before inference. Report a processing failure separately from the last successful assessment.
2. Evaluate each evidence item using the mechanism appropriate to its type. A passing or failing runtime predicate becomes an observation relation with the full numerical result. Textual proposals retain quoted spans and model provenance.
3. Exclude irrelevant or out-of-scope artifacts from the decisive set while preserving why they were excluded. A staging observation cannot contradict a production-scoped predicate.
4. Within a single finite check, apply its declared coverage and persistence rules. A valid counterexample can contradict an explicitly universal claim even if other optional evidence is missing; missing coverage prevents a general support claim. A mean/rate/percentile claim requires the specified window coverage rather than an arbitrary isolated sample.
5. Contradictory admissible observations about the same proposition, scope, and time yield `UNCERTAIN` with `CONFLICTING_EVIDENCE` until reviewed or resolved by a documented source-authority rule. An ADR's intended traffic ceiling or configuration rationale is context, not an observation proving that actual traffic stayed below it; such intent cannot cancel a valid runtime counterexample. Record each evidence source's role as observation, reported observation, specification, or context before aggregation. Do not vote by number of duplicated comments.
6. No evidence, failed required retrieval, stale required measurements, unresolved interpretation, or unknown deployment mapping yields `UNCERTAIN` with the relevant reason. An optional connector failure does not suppress a valid assessment that never required that source.
7. Assess atomic assumptions separately. Composite decision summaries show counts and links rather than collapsing different propositions into one unexplained verdict.

Represent uncertainty reasons, evidence health, and current status separately. A previously contradicted assumption remains visible in history when telemetry disconnects; the current state becomes unknown if the predicate needs fresh data. Notifications distinguish an assumption violation from a monitoring failure.

## 9. Pipeline, recovery, and consistency

### Webhook and collection path

Validate webhook signature against the raw request body, limit payload size, check event/action, and deduplicate by installation plus delivery ID. Commit `WebhookDelivery` and a collection job in one transaction, then acknowledge. Target acknowledgement well inside GitHub's documented 10-second deadline. Redelivery uses the same delivery ID, and periodic reconciliation is needed for missed events. [GitHub webhook best practices](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks)

Treat webhook payloads as triggers, not complete authoritative snapshots. Fetch the relevant immutable commit or version, respect rate-limit responses, and persist pagination progress. Advance the connector cursor only after the corresponding source data and next jobs are committed. A source with missing pages is `PARTIAL`, never a successful empty search. Repository rename, deletion, force push, and archived/discussion-disabled states have explicit handlers.

### Job contract

Each job records tenant, stage, versioned input reference, idempotency key, schedule/due time, attempt count, lease expiry, worker token, state, and last error. Stages are `QUEUED`, `RUNNING`, `SUCCEEDED`, `RETRY_WAIT`, `FAILED`, or `CANCELLED`. Use renewable leases and fencing tokens so a timed-out worker cannot commit after a new worker owns the job. Do not hold database locks during HTTP/model requests.

Use unique output keys for each `(tenant, assumption version, source-set hash, policy/model version, window)`. Retrying an external model request may incur duplicate cost, but must not duplicate assessment records. Retry transient network/rate-limit errors with bounded exponential backoff and jitter; honor provider retry hints. Invalid credentials and malformed schemas require operator action rather than endless retries. After the configured attempt limit, preserve the dead-letter record and surface it in connection/run health.

The scheduler leases due schedules, materializes stable time-window jobs, and records missed windows. On restart, catch up within a bounded horizon; mark older skipped intervals as gaps. Per-repository concurrency prevents overlapping reconciliation from corrupting cursors. The UI reports job lag and last complete scan.

### Status publication and notifications

Commit the new assessment, status-transition event, and outbox item together. The dispatcher sends at least once and records attempts. Deduplicate logical alerts by assumption version, scope, incident/transition, and channel. Use a provider idempotency key where supported; a crash after sending but before recording acknowledgement can still duplicate an external message, so the system must not claim exactly-once delivery.

Only sustained, policy-qualified transitions create violation alerts. Acknowledgement, snooze, resolution, cooldown, and recovery are explicit states. In-app notifications are required; one configured external channel completes external notification delivery. User consent and destination verification precede external messages.

## 10. API and interface contract

Use a versioned `/api/v1` HTTP API with typed request/response schemas and stable error codes. Minimum endpoint groups:

- Session/login callback and installation/tenant membership.
- Repository connection, selected source types, connector health, and manual scan creation.
- ADR/assumption lists, versions, reviews, and supersession.
- Retrieval/analysis runs, progress, evidence spans, and failures.
- Runtime connections, metric catalogs, deployment mappings, monitor drafts/approval, and observations.
- Assessments, transitions, history, recommendations, alerts, acknowledgements, and notification preferences.
- Research exports, deletion requests, and operator job retry controls.

Write requests require authorization, CSRF protection when cookie-authenticated, validated tenant ownership, and an idempotency key for repeatable actions. Paginate lists with stable cursors. An accepted scan returns a job/run ID and `202`; polling is sufficient initially, with server-sent events optional. Never return raw model/system prompts or secrets by default.

Required web journeys: connect a repository; review extracted assumptions against original ADR text; inspect evidence and time scope; approve a runtime mapping; see current status and why; compare status history across versions; acknowledge an alert; review an ADR-update suggestion. Accessibility includes keyboard navigation and textual status labels. Historical charts identify metric units, time zone, environment, aggregation, gaps, and assumption/check version changes.

Recommendations use validated templates such as “inspect the workload change”, “collect the missing metric”, or “review this ADR assumption”. Every actionable recommendation cites the relevant assessment/evidence and states the unresolved question. LLM wording is constrained to supplied evidence; unsupported causal or architecture-change claims are rejected or labelled as hypotheses. Suggested commands/queries are reviewable text, never automatically executed.

## 11. Security, privacy, and resource controls

Treat all repository text, comments, ADRs, telemetry labels, and model responses as untrusted data. Delimit source material, allow only typed model outputs, validate citations against the retrieved set, sanitize displayed Markdown/HTML, and deny tool execution from model output. Malicious source instructions are test fixtures.

Use encrypted transport, server-side sessions with secure cookie settings, encrypted secret storage, short-lived installation tokens, credential rotation, and log redaction. Exclude `.env`, key files, credentials, generated binaries, and disallowed paths from collection; configuration evidence uses approved sanitized files or schemas. Redaction also runs before embedding and model egress. Private repository material and embeddings require a documented authorized provider policy; provide local/offline mode when egress is disabled. Prior pilot restrictions on external LLM processing remain applicable to that pilot's collected data.

A hosted connector must not fetch arbitrary user-supplied URLs. Register approved telemetry destinations, validate schemes/ports and resolved addresses, prevent redirect/DNS-rebinding escapes, and block cloud metadata, loopback, link-local, and unrelated private networks. A private installation can explicitly allow its own monitoring subnet; that permission is narrowly configured and audited. Cap response sizes and query complexity.

Enforce tenant membership on every API, job, artifact, export, and vector query. Use PostgreSQL row-level security as defense in depth with an application role that is neither owner nor `BYPASSRLS`; privileged maintenance roles are separate. PostgreSQL owners can bypass normal row policies, so deployment-role tests matter. [PostgreSQL row-security documentation](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)

Per-tenant limits cover repositories, artifact bytes, file size, chunks, returned telemetry series, sample count, active monitors, scan frequency, concurrent jobs, model tokens, and daily model spend. Budget exhaustion produces a visible deferred/partial run, never fabricated success. Exact caps are configuration reviewed in the pilot; display utilization and the cause of truncation. Cache by authorized content hash plus model/version/policy to avoid repeated inference. No cross-tenant prompt/content cache sharing by default.

## 12. Operations and release checks

Local development uses Docker Compose with API, worker, scheduler, PostgreSQL/pgvector, an instrumented demo application, and Prometheus. The same application image supplies the API/worker/scheduler commands. Use direct Prometheus-compatible instrumentation in the first demo to avoid requiring an extra Collector container; offer the OpenTelemetry Collector as a documented optional profile when its export/routing capabilities are needed. Serve the built frontend from the same local ingress. No Redis or separate vector server is required. Raw artifacts use a protected mounted store locally and encrypted object storage in a hosted pilot. Production credentials never appear in Compose examples. Pin images and dependencies; migration compatibility is checked before deployment.

The project-owned demo service provides real request handling and measured telemetry under clearly labelled synthetic workloads. A versioned load generator creates baseline, sustained violation, brief spike, recovery, missing-telemetry, and mixed-release scenarios with declared seeds/configuration. Emit a demo deployment manifest linking service/version/environment to its build/source commit. Keep generator intent separate from observed measurements; actual request counts and violation times come from recorded execution, not planned load alone. A scenario log supports independent evaluation and is never exposed as a prediction feature.

Provide a one-command documented Windows entry point, such as `scripts/dev.ps1`, that validates Docker availability and required configuration, builds images, applies migrations, starts the Compose stack, waits on readiness, and prints the local URL. Keep secrets in ignored local configuration with a sanitized example. The bootstrap must be idempotent and must never delete volumes to repair an error. Docker Desktop/WSL2 availability, virtualization, ports, filesystem mounts, and line endings require verification on the user's actual Windows machine. Provide a supported manual Compose procedure if the bootstrap reports a prerequisite problem. Prefer a repository copy outside a synchronizing folder for active database volumes; use named Docker volumes rather than OneDrive-backed database files.

Two explicit execution modes are required. `offline-demo` uses fixtures and a deterministic model adapter for repeatable smoke tests, visibly labelled as synthetic/model-stub output. `connected` performs real GitHub collection and invokes the configured external provider when authorized and credentialed. Stub success does not verify external LLM integration; record an actual small integration run separately. Both modes must run without a Codex subscription once implemented. External LLM/embedding API access and any cloud hosting have separate credentials and costs; no inclusion or free usage is assumed from the Codex subscription.

Initial sizing hypothesis: an 8 GB RAM, 4-vCPU development machine or pilot VM with SSD storage can run a small capped demonstration when using external inference; this is a planning assumption, not a measured requirement or a local-model sizing claim. A 16 GB development machine provides more headroom. Benchmark representative repositories, index sizes, and query concurrency before choosing deployment capacity. Store external inference and embedding costs separately from infrastructure cost.

Initial operational targets, to be validated under declared load: webhook acknowledgement p95 below 2 seconds; UI read API p95 below 1 second for paginated views; completed repository changes assessed within 10 minutes when within quotas and providers available; runtime detection within the declared observation/persistence window plus two evaluation intervals. Targets must report queue delay and connector/LLM dependency outages separately. They are not present guarantees.

Back up authoritative PostgreSQL data and artifact objects consistently; pgvector indexes are rebuildable from the versioned source/embedding records. Encrypt backups, keep credentials outside archives, and test restore into an isolated environment. Initial pilot objectives are a maximum 24-hour backup gap and restoration within 4 hours; actual measurements decide whether these are achieved. Runbooks cover provider outage, webhook backlog, expired access, failed migration, telemetry gaps, stuck leases, budget exhaustion, and rollback.

Deletion revokes credentials, cancels active jobs, removes raw content and derived embeddings, invalidates caches, and applies the recorded backup-retention schedule. Retain only lawful minimal audit metadata. Do not promise immediate deletion from immutable backups; document their expiry and restoration-time deletion replay.

Before the full product release, demonstrate: duplicate webhook delivery; worker crash between stages; provider timeout; wrong-environment telemetry; rolling deployment; no-traffic versus disconnected collector; altered historical issue; unavailable metrics/units; source prompt injection; cross-tenant retrieval denial; invalid citation; stale evidence; alert replay; and backup restore. Measure resource usage and operational targets. Research success and product correctness have separate acceptance records.

## 13. Implementation order and remaining decisions

Follow the tested subphase dependencies in the [delivery plan](../planning/FULL_SYSTEM_DELIVERY_PLAN.md): reconcile/version contracts; verify the existing local assessment slice; complete durable schedules/outbox/recovery; local repository/review flow; user/GitHub access and remote source versions; owned runtime mapping/checks and strong baseline; retrieval/model/combined assessment; complete dashboard/history/recommendations/alerts; hardening and release evidence. Record each gate before its next dependent step. Research preparation is continuous; formal evaluation has its own tested prerequisites and does not wait for unrelated UI polish. Keep reference annotations and experiment runs isolated from predictions.

The chosen architecture is implementable without resolving every research question. Before each dependent phase, close the relevant open items: exact college date and operating budget, optional hosting destination, exact provider and egress policy, connector permission feasibility, metric/window defaults, calibrated confidence availability, retention duration, and reviewed workload limits. A runtime partner is unavailable today; controlled experiments are the committed starting point and limit claims about real-world adoption. A failed novelty hypothesis changes the paper claim and experiment, not the commitment to implement the pitched product.

For the four-week build, each original diagram capability should have one small working path: one GitHub installation and selected repository, all listed artifact classes, one reviewed assumption flow, lexical plus vector retrieval, one actual model adapter, one deterministic runtime check, one versioned status history, one grounded recommendation, one scheduled scan, and in-app plus one configured external notification channel. Following months improve supported formats, scale, calibration, independent evaluation, and operational robustness. Do not call the prototype production-ready simply because all boxes are demonstrated.

This document makes risks and controls explicit. It does not establish that the system has no defects or loopholes; that claim would require evidence beyond an architecture plan.
