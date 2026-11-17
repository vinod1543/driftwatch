# DriftWatch full-product and research master plan

**Planning baseline:** 3 November 2026. **State:** implementation plan, not completed implementation or research results.

## 1. The commitment

Build the complete college-pitched system: all GitHub input classes, all six FastAPI analysis stages, relational and vector storage, periodic monitoring, external-LLM integration, and the web application's repository connection, ADR/assumption views, status dashboard, evidence explanations, history, alerts, and recommendations. Add runtime evidence so traffic-related assumptions can be assessed honestly.

The product and the paper share one implementation. The product's functional completion is assessed against requirements. The paper's contribution is assessed against prior work and experiments. A negative research result changes the paper's claims, not the college feature commitment.

**RP-01 is mandatory:** research begins during week one, continues alongside the build, and must lead to at least one peer-reviewed DriftWatch paper published through a credible open-access route. Product completion and paper submission are intermediate milestones; they do not close the publication requirement. The [research plan](../research/FULL_SYSTEM_RESEARCH_PLAN.md) defines first-month research outputs and publication closure. Peer review determines acceptance and timing; the project must continue revision/submission work while RP-01 remains open.

The user confirmed: one developer; approximately one month of Codex access remaining; substantial daily availability; several months for college completion; no access to an existing deployed application's telemetry. Exact college deadline, subscription expiry date, machine capacity, hosting and model budget are not yet fixed. Use relative weeks rather than invented calendar commitments.

**Working target:** a functional, integrated research prototype within four weeks, followed by measured hardening, experiments, manuscript submission, and revisions over the remaining months. This is a capacity-sensitive target, not a promise of production readiness, a successful hypothesis, or publication acceptance in one month.

## 2. Read these documents in order

1. This master plan: scope, priorities, decisions, and overall completion criteria.
2. [Full delivery plan](FULL_SYSTEM_DELIVERY_PLAN.md): complete diagram-to-requirement mapping, build sequence, task ownership, acceptance scenarios, and risks.
3. [Full system architecture](../architecture/FULL_SYSTEM_ARCHITECTURE.md): component boundaries, data contracts, temporal semantics, queues, security, recovery, and deployment.
4. [Full research plan](../research/FULL_SYSTEM_RESEARCH_PLAN.md): related work, candidate contribution, study design, baselines, annotation, statistics, and publication route.
5. [Current project status](../../PROJECT_STATUS.md): what actually exists, separately from these plans.

The [documentation guide](../README.md) indexes retained pilot protocols and the [archive](../archive/2026-11-03/README.md). The earlier long status/decision records and superseded plans are historical; the concise current status/log and this package determine current product scope.

The redesigned delivery plan is the operational phase guide: it splits P1-P7 into testable subphases and requires PASS before a dependent step starts. [PHASE_GATE_LOG.md](PHASE_GATE_LOG.md) records actual attempts/results. Its product and research branches can advance in parallel only when their own prerequisites pass; weekly targets never override a gate.

This package supersedes earlier **product-scope** statements making the dashboard, recommendations, or runtime integration optional. It does not rewrite the historical M0 decision, existing pilot schemas, collected metadata, or old experiment records. The repository-only study and the proposed combined-evidence study have separate protocol versions and datasets. No protocol is retroactively applied to observations collected under another protocol.

## 3. What the product actually does

A maintainer connects a GitHub repository. DriftWatch identifies ADRs, extracts candidate assumptions with source passages, and asks the maintainer to confirm ambiguous assumptions and their scopes. Repository events and periodic scans retrieve relevant changed artifacts. For measurable runtime assumptions, the maintainer also connects a telemetry source and confirms a measurement specification. DriftWatch evaluates available evidence, records how each conclusion was reached, and presents changes for review.

Example: an ADR justifies an architectural choice with an expected traffic ceiling. The code may still follow that choice while measured traffic exceeds the declared ceiling. DriftWatch links the observed window to the original assumption, identifies the affected deployment, and recommends reviewing the decision. It does not conclude that the architecture must be replaced.

Every assessment is qualified by assumption version, service/environment, deployed version where known, evidence window, information available at assessment time, and completeness. `SUPPORTED` means supported within that declared scope; it is never permanent proof. `UNCERTAIN` has explicit reasons such as missing telemetry, conflicting evidence, stale data, ambiguous mapping, or failed collection.

## 4. Selected engineering direction

- **Backend:** Python/FastAPI modular application, reusing the existing pure-Python discovery, provenance, annotation, and assessment components behind adapters.
- **Execution:** separate durable worker and scheduler processes; transactional job/outbox records in PostgreSQL. The API accepts work and returns job IDs. Long analyses never depend on an HTTP request remaining open.
- **Storage:** PostgreSQL for canonical records and audit history, with pgvector for the diagram's vector-storage capability. This implements the two logical storage roles in one service. A separate Qdrant installation is unnecessary for the initial scale; the retrieval interface preserves the option later.
- **Web:** React/TypeScript application with a simple build toolchain. Start with one workspace for the college deployment, but scope all server records and searches by workspace and enforce membership.
- **GitHub:** GitHub App repository installation and read-only collection; application login/session authorization is a distinct concern. Collect commits, PRs, issues, discussions, ADRs, source, permitted configuration, docs, and tests. Exclude secrets and real `.env` contents by default.
- **Retrieval:** metadata and temporal filters, lexical search, and vector retrieval with a measured comparison. Embeddings and similarity scores are retrieval aids, not validity probabilities.
- **LLM:** one working external provider adapter first, with a stable interface and structured/citation-validated output. The diagram's Gemini/GPT examples do not require supporting every provider. Keep actual provider runs distinct from deterministic offline test fixtures.
- **Runtime:** an instrumented application owned by the project, a repeatable workload generator, and Prometheus; use OpenTelemetry where it simplifies instrumentation. Store bounded evidence summaries and provenance in DriftWatch rather than copying all raw telemetry into the relational database.
- **Packaging:** local Docker Compose first, documented PowerShell-friendly commands, pinned dependencies, migrations, health checks, backups, and a replayable demo. Hosting is an additional deployment of the same package when needed.

The detailed alternatives and consequences are in the architecture document. These are selected planning defaults; package versions and hardware fit are validated during foundation work.

## 5. Four-week build objective

Plan around approximately 120 focused project hours across four weeks, with a protected integration/recovery reserve. The hours are a capacity assumption, not measured effort estimates. Long availability does not eliminate integration risk. Re-estimate from actual phase throughput.

Allocate that total roughly 70% to engineering and 30% to research, about 84/36 hours. Protect about 24 engineering hours for integration/recovery/handoff. This leaves about 60 hours for new feature construction and makes the full one-month target ambitious; reforecast from gate evidence and retain unfinished scope rather than squeezing out research or testing. The detailed delivery plan controls this allocation.

### Week 1: establish a running path through the product

Package the existing code, clarify versioned time semantics, add database migrations, API/worker/job lifecycle, minimal web navigation, and a local demonstration repository. Deliver ADR import -> assumption -> evidence -> assessment -> visible result. Start GitHub registration and credentials on day one so access issues surface early. Add the GitHub adapter incrementally, with real connector verification tracked separately from fixture tests.

### Week 2: complete ingestion and connect runtime reality

Finish source pagination, updates/deletions, webhook validation, incremental checkpoints, scheduled reconciliation, evidence inspection, and installation permission handling. Run the instrumented demo application and its traffic generator. Bind a reviewed assumption to a metric and deployment scope, and demonstrate a sustained violation plus a telemetry outage. Add status history and freshness handling.

### Week 3: complete analysis and review features

Integrate vector retrieval, external LLM extraction/relation proposals/explanations, validated citations, and cost budgets. Complete the assumption review workflow, dashboard, evidence view, recommendation engine, and in-app alert delivery; wire one external notification adapter for week-four verification to an authorized recipient. Keep numerical threshold checks deterministic. Record correction and review actions so later usability and effort studies are possible.

### Week 4: close feature gaps and make the system reproducible

Exercise every diagram requirement against the delivery matrix. Test real GitHub and model integrations when credentials are configured; a mocked response never closes their acceptance checks. Run failure/restart, permission, isolation, missing-data, and recovery scenarios. Package the demo and experiment runner, pin versions, prepare a release candidate, and complete the subscription-independent handoff. Reserve the final days for integration rather than new major features.

If a feature misses its acceptance check, mark it incomplete and carry it into the remaining college months. Do not silently drop a box, call a stub implemented, or claim release readiness because the subscription is expiring.

## 6. Research runs alongside the build

**Candidate central question:** can time- and scope-aware assessment of repository and runtime evidence reduce incorrect decisive conclusions while retaining useful coverage when evidence is missing, stale, conflicting, or associated with the wrong deployment?

The specific integration and its empirical value are hypotheses. Runtime verification, assumption management, ADR violation detection, temporal validity, and conservative aggregation already have prior art. The literature comparison in the research plan must determine what remains distinct. Avoid claims such as "the first architecture drift tool" or "LLM + RAG is the novelty."

During the build month:

1. Verify the closest literature and select a narrow contribution claim before optimizing a method.
2. Define the unit of evaluation: one versioned assumption, scope, and observation window; specify which information each method may see.
3. Create a controlled testbed with normal operation, known workload changes, benign repository changes, mismatched deployment versions, missing data, stale data, and contradictory artifacts.
4. Implement strong baselines and record all method inputs/outputs with reproducible run manifests.
5. Keep development scenarios separate from later held-out evaluation cases. Publish no invented results.

During the build month, conduct the initial permitted feasibility work and draft the protocol and manuscript methods alongside implementation. Afterward, expand the study, finish independent reference review, freeze the prospective protocol, run held-out comparisons, analyze errors/uncertainty and complete the paper. Research is mandatory now; only the larger confirmatory evaluation depends on a working method and frozen protocol. The research plan specifies the primary metric, coverage constraint and analysis plan before test results are inspected.

Retain the project's earlier choice to pursue a credible open-access publication route, investigating options without mandatory publication fees first. Select and verify a venue/route, college eligibility and all associated costs when the study is ready; no fee waiver or publication arrangement is assumed. This does not clear the original public-repository pilot's source/data prerequisites.

The provisional post-sprint allocation is approximately two weeks for feasibility/contribution review, two to three for dataset/protocol preparation, two to three for experiments/analysis, and two for manuscript/artifact completion: **8–10 weeks**, followed by externally timed peer review. Re-estimate from pilot throughput, actual academic dates, unfinished engineering and reviewer availability. The delivery plan defines P7a–P7e and their outputs.

### Data without an existing deployed app

Deploy our own small application locally or on an affordable host and run controlled workloads. These produce **measured runtime data under synthetic workloads**. Label researcher-authored ADRs and scenarios as such. They are distinct from organic production traffic, public repository observations, and fabricated numeric fixtures.

A public repository can supply real ADRs and repository history; it does not supply that project's production traffic merely because the code is public. A self-hosted copy under our workload is an experiment on that application, not evidence of its original production use. A consenting external pilot is useful if one becomes available, but the initial study must be feasible without it.

Independent annotation requires another qualified person later; possible reviewers include a supervisor, peer, or volunteer developer. Their availability is not established. Do not substitute agreement among LLMs for independent human labels. If no reviewer is available, limit the claims to the objectively specified controlled experiment and report the interpretation-validity limitation.

## 7. What would make the contribution worthwhile

Aim to contribute an evaluated method and reusable evidence package, supported by an operational tool:

- Explicit bindings from an ADR assumption to its repository evidence, deployed service, measurement specification, and observation interval.
- Reproducible handling of stale, missing, conflicting, and mismatched evidence, including when to withhold a conclusion.
- A comparison separating interpretation/extraction errors from assessment errors through both end-to-end runs and fixed human-reviewed mappings.
- A released testbed, permitted dataset, protocol, baseline code, and analysis scripts that let another researcher reproduce the reported findings.

These are candidate contributions. Their usefulness must exceed transparent rules or manual monitoring on at least a clearly scoped outcome, or the paper must honestly present an empirical limitation/negative result. Compare against competent manually configured runtime monitors, not just a repository-only baseline that lacks the necessary traffic evidence.

No assertion of uniqueness is approved by this plan. No zero-defect or no-loophole guarantee is made. Instead, each significant failure mode receives a control, acceptance test, and residual-risk record.

## 8. Completion has three separate meanings

### Integrated prototype complete

Every box in the original diagram has a functioning path with a named acceptance check. The demo includes real local runtime measurements, live GitHub collection, an actual authorized external model call, end-to-end evidence provenance, status/history, recommendations, in-app alerts, and one external notification adapter verified to an authorized recipient. A local mail-capture sink is useful but is explicitly local verification. All required credentials and external service dependencies are documented. Test doubles remain visibly separate from these checks.

### Engineering release candidate complete

The prototype passes the specified functional, security, failure, isolation, migration, backup/restore, cost-limit, and reproducibility checks at a declared workload. Known defects and limitations are recorded, with critical unresolved defects blocking release readiness. Performance targets are measured under a published environment rather than asserted universally.

### Research submission ready

The contribution has a checked prior-work comparison, a fixed evaluation protocol, independently defensible reference outcomes, fair baselines, held-out results, uncertainty/error analysis, source/experiment provenance, and an artifact package. Claims match measurements. Submission format and venue fit are checked against the live call. Acceptance and publication dates are controlled by peer review and cannot be guaranteed.

### Publication requirement complete

RP-01 closes only when at least one peer-reviewed DriftWatch paper is published and its bibliographic record is recorded. Submission-ready, submitted and accepted remain distinct intermediate states. If the first submission fails, revise the work honestly and pursue an appropriate next venue; keep publication work active.

## 9. Subscription-independent handoff

By the end of week four, the repository should contain:

1. Reproducible setup/start/stop/reset instructions with safe data handling and an example environment file containing placeholders only.
2. A command to run meaningful tests and a command to reproduce the college demonstration.
3. A command to execute a named experiment configuration and export raw results plus a run manifest; analysis scripts must regenerate reported figures.
4. Pinned dependencies, schema migrations, baseline configurations, provider configuration instructions, and a recorded version of the system used for experiments.
5. Recovery instructions for interrupted jobs, failed migrations, unavailable providers, rate limits, and database restoration.
6. A short backlog with next actions, acceptance checks, remaining blockers, and known limitations; no task should depend on recovering chat history.
7. A manuscript outline and claim-to-evidence checklist, with methods drafted during implementation and results left unfilled until measured.

The application must run independently of the coding assistant. External model service access, hosting, and any API costs remain separate runtime dependencies to configure and budget. A local replay mode supports demonstrations and debugging; it is not represented as a live model integration.

## 10. Immediate next implementation milestone

The first local FastAPI -> worker -> PostgreSQL -> React assessment slice already exists and has recorded verification. Consolidate its P0/P1a gate evidence before advancing; do not rebuild it solely because the roadmap is more detailed. Then complete P1b schedules/outbox/recovery, followed by P2a local repository discovery/review and the remaining gated features. Full runtime v2 contracts and the instrumented service are later gates; original v1 research contracts remain preserved.

Formal phase PASS requires the [delivery plan](FULL_SYSTEM_DELIVERY_PLAN.md)'s build, verification, research and evidence criteria and a record in the gate log. Historical successful tests remain useful evidence but do not automatically close every new checklist. Research preparation continues during each implementation phase, and formal experiments can run once their relevant dependencies pass without waiting for unrelated UI polish.
