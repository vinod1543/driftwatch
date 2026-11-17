# DriftWatch current decision log

**Updated:** 3 November 2026. Current product decisions are summarized here. The [historical log](../archive/2026-11-03/planning/DECISION_LOG_HISTORY.md) preserves the earlier full record; the [M0 record](M0_DECISION_RECORD.md) remains unchanged.

## Product and delivery

- **D-2026-11-03-01 - Full scope:** the user's explicit instruction makes every original diagram capability a final deliverable. Earlier optional-dashboard/recommendation/runtime boundaries no longer limit final scope.
- **D-2026-11-03-02 - Solo schedule:** target four weeks for an integrated prototype using approximately 120 focused hours, including 24 hours of integration/contingency. Research/manuscript work is provisionally 8-10 further weeks, with peer review externally timed. Reforecast from actual progress; the dates and effort are not validated completion promises.
- **D-2026-11-03-03 - Selected architecture:** FastAPI modular backend; separate durable worker/scheduler; PostgreSQL plus pgvector; React/TypeScript; GitHub App; one external model adapter; Prometheus; an owned instrumented demo; Docker Compose. Details and consequences live in the [architecture](../architecture/FULL_SYSTEM_ARCHITECTURE.md).
- **D-2026-11-03-04 - Owned testbed:** no external deployed app is available. Use actual runtime measurements under explicitly labeled controlled workloads. Researcher-authored ADRs, synthetic fixtures, public repository cases and organic traffic are distinct categories.

## Semantics and research

- **D-2026-11-03-11 - Mandatory research/publication:** the user reconfirmed that publication is a required outcome. RP-01 requires at least one peer-reviewed DriftWatch paper published through a credible open-access route. Research starts in week one, with weekly build-month outputs, and continues through evaluation, manuscript, submission, revisions and publication. A rejected submission or unsupported hypothesis triggers revision; neither makes the workstream optional. Track submission/acceptance/publication separately and keep RP-01 pending until publication evidence exists. Review timing remains external.

- **D-2026-11-03-05 - Candidate contribution:** investigate scoped and temporally valid ADR-assumption assessment under stale, missing, conflicting and mismatched evidence. The [research plan](../research/FULL_SYSTEM_RESEARCH_PLAN.md) compares competent deterministic/manual baselines. Novelty and publication acceptance remain unresolved; generic monitoring/RAG is not a novelty claim.
- **D-2026-11-03-06 - Preserve existing contracts:** keep historical M0/pilot CSVs, annotations and `conservative-unanimous-v1`. Existing `cutoff_time` is a lower decision boundary. New contracts separately represent knowledge-time upper bounds, observation windows, assumption versions and deployment scope.
- **D-2026-11-03-07 - Evidence and provider boundaries:** read-only source access, reviewed telemetry bindings, schema/citation validation, source isolation, durable recovery and budget limits are planned requirements. Missing evidence never implies contradiction. Private/third-party processing and study acquisition follow the applicable protocol; this log does not clear existing data gates.
- **Retained publication choice:** pursue a credible open-access route and investigate no-mandatory-publication-fee options first. No specific venue, fee waiver, college eligibility or route is selected or verified. See the [historical gate report](../../data/pilot/metadata_discovery/2026-10-18/rights-data-handling-gate.md).

## Documentation review and cleanup

- **D-2026-11-03-13 - Test each phase before advancing:** the user requested a detailed phase-wise Markdown implementation guide. Redesign the existing delivery plan rather than create a competing roadmap. Split parent milestones into testable steps with entry/build/verification/research/exit criteria and retain all requirement IDs. Record PASS/FAIL/BLOCKED/REOPENED evidence in PHASE_GATE_LOG.md; no dependent implementation or experiment starts before its listed gates pass. Research preparation remains mandatory throughout, with a parallel formal-evaluation branch and a final product/evaluation join before submission. Preserve the existing implemented slice and prior verification; do not retroactively mark new gates passed. Use a provisional 70/30 engineering/research allocation within actual total capacity, preserving integration time and reforecasting dates instead of skipping gates.

- **D-2026-11-03-12 - First application increment:** the user authorized implementation. Build the first local assessment slice around the existing evaluator, with optional application dependencies, a PostgreSQL migration, durable independently executed jobs and a React interface. Single-operator API-key access is an explicit local boundary; it does not satisfy the planned GitHub/user-membership model. Use an explicitly versioned offline HTTP envelope and preserve historical v1 contracts. PostgreSQL is the actual local stack; SQLite is an explicit temporary development/test backend, never a silent outage fallback. Serve locally on 8010 because host port 8000 could not bind. First increment verification and remaining gates are in project status.

- **D-2026-11-03-08 - One current plan:** retain the [master](MASTER_PLAN.md), [delivery](FULL_SYSTEM_DELIVERY_PLAN.md), architecture and research plan as the current package. Move 17 superseded plans/review memos into an indexed archive rather than erase their evidence. Replace the long active status/log with concise summaries, preserving historical snapshots. Normalize `RELATED_WORK_MATRIX (1).md` to `RELATED_WORK_MATRIX.md` and repair links.
- **D-2026-11-03-09 - Baseline and safety:** the existing suite passed 67 tests before and after cleanup. All 59 source/test/example/M0/data files matched the preservation manifest. Removed 22 generated bytecode files and three empty cache directories; no research content was deleted. No duplicate content was found among the non-cache project files.
- **D-2026-11-03-10 - Dependency order:** missing external credentials or budget settings do not block local packaging/contracts/API work. They do block the dependent real-service checks. The first week should expose the existing offline assessor through the initial web/API path, rather than wait for LLM functionality to demonstrate an assessment.

## Review conclusion and open decisions

The selected design is coherent for a bounded research prototype. Its strongest safeguards are explicit source/time/deployment scope, conservative uncertainty, independently defined study outcomes, and separation of product acceptance from research results. Its principal unresolved risks are the ambitious one-month schedule, external integration setup/budget, operationalization of natural ADRs, independent reviewer availability and unestablished novelty.

Confirm subscription expiry/academic dates, provider/model and budget, supported ADR formats/check families, telemetry defaults and data retention before the dependent implementation phases. These decisions do not require an additional blanket approval round for routine authorized local work. A live integration remains unverified until actually exercised.

The [cleanup manifest](../archive/2026-11-03/CLEANUP_MANIFEST.json) records relocations and protected-file hashes. [Documentation guide](../README.md) explains which historical study records still apply to the original pilot.

## D-2026-11-03-11 - Durable local execution gate

P0/P1a/P1b passed with source manifests and real PostgreSQL/process/restore evidence. Retain short workspace admission locks, renewable fenced leases, bounded retry batches and explicit replay. Persist result/attempt/outbox atomically; use stable event IDs and a durable local receipt sink for the current dispatcher. This proves local deduplication, not exactly-once external network delivery. Schedules preserve immutable input and visible gaps; changed input requires a new schedule. Recurring a frozen fixture is not fresh repository/runtime monitoring. P2a is next. The gate log and execution metadata record verification and limits; publication remains required and pending.

## D-2026-11-03-12 - Real data in the active product flow

The project lead requires real data/access and has no other owned repository. Begin with DriftWatch's actual committed local history; no external service credential is needed for P2a. Replace the synthetic product demonstration with authenticated real-source import/inspection/export. Preserve deterministic fixtures only as isolated automated engineering tests and historical records, never research observations. Mount only `.git` read-only, use an isolated object reader and immutable commit IDs, surface exclusions and preserve unreviewed/null assessment states. Zero format-supported assumptions must remain zero; add human review rather than inventing ADRs or reference labels. Ask for local provider/GitHub credential configuration when their dependent phases need it; do not solicit pasted secrets in chat. P2a remains open until its complete review/provenance/failure gate passes.

## D-2026-11-03-13 - Preserve source review and declared identity

Source interpretations, original relation annotations and adjudications are append-only, source-fingerprinted records under migration `0003_source_reviews`. Revisions retain originals; stale review-set digests cannot finalize a resolution. AI-assisted engineering records never count as human agreement. Shared-key actor labels are self-declared, and no independent reviewer identity is established before the later identity/research gates. The project lead's actual chat confirmation was recorded with assistant-entry provenance, unknown adoption time and no invented patch labels. It is an operational project-rule confirmation, not independent research ground truth. The reviewed assessment bridge and full P2a gate remain open.

## D-2026-11-03-14 - Frozen reviewed assessments and file lineage

Assessment jobs bind immutable source/review digests, sequence and actual information availability; later records create a new input rather than rewriting an earlier result. Missing human review/specification, unverified chronology or incomplete in-scope evidence produce BLOCKED with no aggregate status. A verified first-parent file-addition proxy is an explicitly qualified alternative to unknown adoption time; it never proves post-adoption applicability. Eligible finalized human relations use the unchanged conservative legacy rule, with local reviewer independence/research-reference validity still unverified. Compare real imported file versions without automatically transferring interpretations/labels or inferring decision identity. The actual live case is blocked; full positive finalized-human and source-mutation acceptance remain open in P2a.

## D-2026-11-17-01 - Research pivot to execution-grounded runtime assumption checking

Project lead review on 17 Nov 2026 (see [strategy review](RESEARCH_STRATEGY_REVIEW_2026-11-17.md)). Constraints confirmed: no second human annotator; coding-assistant access for about one more month; free tools and models only; a publication budget of about ₹10,000 (IEEE is likely, to be confirmed with the guide).

1. **Primary paper:** check the runtime-dependent assumptions behind real ADRs using executable Assumption Check Specifications (ACS) with SUPPORTED/CONTRADICTED/UNCERTAIN abstention. Grade by **execution-based ground truth** from controlled testbed scenarios, not by human labels. The gap is anchored on Su et al. (arXiv:2602.07609, ICSA 2026). Their study is entirely static: infrastructure/deployment decisions caused 42% of the disagreement cases, and runtime behaviour "cannot be inferred from code snippets alone". Their replication data (CC BY 4.0) is the sampling frame; see `data/external/su2026/PROVENANCE.md`.
2. **External LLM processing approved,** with these safeguards:
   - Process only public ADR text from openly licensed sources and testbed metric catalogues.
   - Use free providers (Gemini, Groq, OpenRouter free tiers) or a local Ollama model.
   - Never send secrets.
   - Treat ADR text as delimited untrusted data.
   - Validate every model output against the ACS schema and live metric catalogue before use.
   - Record every live exchange (JSONL) for replay.
   - Do not republish raw ADR text except under its licence.

   This supersedes the default prohibition in M0 and `.github/copilot-instructions.md`.
3. **Scope cut:**
   - Freeze job/outbox/recovery infrastructure.
   - Defer the GitHub App, webhooks, PR/issue ingestion, pgvector, external notifications and recommendations to future work.
   - The P2a–P7e gate structure no longer gates research. The two-paper checklist in the strategy review replaces it.
4. **Single-coder steps** (e.g. the RQ1 prevalence coding) are reported as single-coder with blind test-retest, never as inter-rater agreement. LLM agreement is never presented as independent validation.
