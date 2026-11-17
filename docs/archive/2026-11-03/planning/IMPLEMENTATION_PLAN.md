# Conditional Implementation Plan

> **Superseded roadmap — 3 November 2026:** the user requires the full college-pitched product. Follow [MASTER_PLAN.md](../../../planning/MASTER_PLAN.md) and [FULL_SYSTEM_DELIVERY_PLAN.md](../../../planning/FULL_SYSTEM_DELIVERY_PLAN.md) for the four-week solo prototype target and subsequent research work. The milestones below preserve the old repository-only study history; optional dashboard/recommendation boundaries and blanket no-code claims no longer describe the product plan. Historical M0 and pilot protocols are not rewritten.

**Document state:** Proposed roadmap. Full implementation is conditional on feasibility, literature, scope, and privacy/ethics decisions.

## Evidence and status

- **Confirmed:** Only planning documentation exists; no application code, tests, benchmark, or research results exist.
- **Proposed:** Phases and gates below.
- **Project-lead decision:** M0 working defaults were approved on 2026-10-17 and recorded in [M0_DECISION_RECORD.md](../../../planning/M0_DECISION_RECORD.md). The pilot has not started; data-handling readiness has not been established.
- **Awaiting decision/evidence:** Pilot outcome, remaining literature verification, data-rights/privacy/security/retention readiness, and the research-scope gate before benchmark design or implementation.
- **Implemented / verified / evaluated:** No milestone below has started as an application implementation or been passed.

## Milestones

| Milestone | Dependencies | Deliverables | Acceptance criteria | Definition of done |
|---|---|---|---|---|
| **M0 — Approve research protocol defaults** | Planning package review | Project-lead decision record and operational pilot execution protocol | Defaults and authority/date recorded; execution explicitly remains not started; pre-flight and data-handling checks are not represented as complete | **Decision recorded 2026-10-17** in [M0_DECISION_RECORD.md](../../../planning/M0_DECISION_RECORD.md). This milestone approves working protocol defaults only; it does not collect data or approve full implementation. |
| **M1 — Conduct staged feasibility pilot** | M0 decision; execution-plan pre-flight complete; data handling sufficiently reviewed for planned activity | Approximately 40 ADRs from approximately 10 public GitHub repositories, aiming for at least 8 and roughly 4 each; complete frame and revision records, full funnel, at least 20 independently annotated bundles if available, temporal sensitivity analysis, and pilot report; at most one conditional ~20-ADR expansion | Use seed `20261017`, preferred ADRMiner frame subject to terms verification and specified fallback, six-month opportunity window where feasible, frozen revisions and all candidates/exclusions. Report counts, repository representation, annotation workability, uncertainty/ambiguity, and percentage indicators; distinguish adoption from ADR-record proxy. | Apply the joint proceed/expand/revise/stop rule in [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md). Proceed means consider full benchmark design only if ≥10 independently annotatable cases across ≥5 repositories, workable annotation, reproducible access, acceptable data handling, and a literature-supported bounded question; this is not power justification or implementation approval. |
| **M2 — Literature and contribution gate** | M0; may proceed alongside pre-flight preparation | Verified related-work matrix, search log, bounded contribution proposal | Complete required close-work verification and citation chasing to a documented stopping point; state gaps and limitations; no unsupported novelty claim | Project lead decides whether a research question/contribution is sufficiently bounded, informed by the pilot and audit; novelty is not assumed. |
| **M3 — Freeze task and data protocol** | M1 go/revise; M2; ethics/data review | Final annotation guide, benchmark schema, split plan, source/version policy, preregistered primary metrics | Definitions calibrated; agreement process and test split leakage controls specified; license/access approvals documented | Protocol and data governance reviewed and versioned before dataset-scale collection. |
| **M4 — Build data and provenance foundation** | M3 | Minimal source manifest, repository snapshot, ADR/artifact records, export and audit logs | Stable IDs; temporal fields separate; access/retrieval failures explicit; schema validation tests pass | Reproducible sample import/export and provenance checks pass on approved fixtures. |
| **M5 — Implement pipeline MVP** | M4; feasibility gate passed | ADR detection, assumption candidate workflow, temporal evidence retrieval, relation proposals, conservative aggregation | PRD FR-1–FR-8 acceptance tests pass; no-evidence/failed retrieval remain uncertain; traceability demonstrated | End-to-end pipeline executes on approved data; failures are explicit; no dashboard/recommendation scope creep. |
| **M6 — Testing and evaluation** | M5; M3 held-out data and annotations | Unit/integration tests, baseline runs, stage-wise metrics, error analysis, reproducibility report | Metrics and intervals follow approved plan; held-out access controlled; deviations and negative outcomes reported | Tests pass and E1–E4 evaluations are reproducibly recorded; limitations reviewed. |
| **M7 — Optional review interface/dashboard** | M5; user/research need and measurable question approved | Minimal interface for inspecting records, provenance, and uncertainty | Separate acceptance criteria and usability/evaluation rationale approved; no unsupported recommendation functionality | Include only if decision log records a specific need; otherwise defer. |
| **M8 — Release and research package** | M6; privacy, license, and publication review | Versioned prototype, reproducible artifacts, documentation, paper-ready methods/results | Security/privacy review complete; claims trace to measured evidence; reproducibility/access limits stated | Release artifacts and research manuscript pass internal review; no claim exceeds evidence. |

## Gates and stop conditions

- M0 defaults are project-lead-approved working defaults dated 2026-10-17; the detailed [execution plan](../../../research/PILOT_EXECUTION_PLAN.md) governs sampling and reporting. Approval does not establish that candidate terms, licensing, privacy/security, retention, or ethics requirements have been checked.
- M1 targets approximately 40 ADRs across approximately 10 public GitHub repositories, aiming for at least 8 and roughly 4 each; seed `20261017`; ADRMiner preferred discovery frame subject to verification, reproducible GitHub fallback, and six-month opportunity window where feasible. Record full frame, revisions, candidate/sampled/unsampled items, and deviations.
- Permit at most one approximately 20-ADR expansion only under the predeclared inconclusive criteria; clear insufficiency or a data-handling blocker triggers revise/stop, not expansion.
- The joint threshold (≥10 independently annotatable cases across ≥5 repositories, workable annotation, reproducible access, acceptable data handling, and literature-supported bounded question) gates consideration of full benchmark design only. It is not a power justification, evaluation sample size, or permission for implementation.
- Use actual adoption time only when evidenced; otherwise use the first ADR-introducing commit as a labelled ADR-record-time proxy. Report proxy-relative results and temporal sensitivity; do not claim artifacts necessarily postdate actual adoption.
- Explicit assumptions are primary; inferred assumptions are secondary and reported separately. Pilot agreement informs annotation workability, not definitive validation.
- M1 is a decision gate, not an automatic green light: no-go may redirect the research question.
- M2 must not be reduced to a search for supporting citations; novelty remains unresolved until systematic verification.
- M3–M6 do not proceed at full scale until pilot feasibility, literature scope, data governance, and project-lead decisions are documented. No faculty approval is required for routine project decisions; applicable legal/ethical requirements still must be met.
- External LLM processing of collected repository text is prohibited by default until data rights, provider terms, privacy/security, and prompt-injection risks are reviewed and explicitly approved.
- If ambiguity, cost, access, or reliability undermines the task, narrow scope or stop; do not conceal the issue by dropping difficult cases post hoc.
- M7 is explicitly optional. Dashboard and recommendations are not prerequisites for the research pipeline.

## Dependency overview

```mermaid
flowchart LR
    M0[Approve protocol] --> M1[Pilot]
    M0 --> M2[Literature audit]
    M1 --> M3[Freeze task and data protocol]
    M2 --> M3
    M3 --> M4[Data and provenance]
    M4 --> M5[Pipeline MVP]
    M5 --> M6[Testing and evaluation]
    M6 --> M8[Release and research package]
    M5 -. optional approved need .-> M7[Review interface]
    M7 -. if included .-> M8
```

## Change control

Record scope changes, gates, and evidence in [DECISION_LOG.md](../../../planning/DECISION_LOG.md), update [PROJECT_STATUS.md](../../../../PROJECT_STATUS.md) only when evidence justifies it, and update acceptance criteria before implementation rather than after seeing results.
