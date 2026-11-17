# DriftWatch Product Requirements Document

## Current full-product requirements — 3 November 2026

Every capability in the original college-pitched diagram is a final deliverable. The authoritative requirement-to-phase-to-acceptance mapping is in [FULL_SYSTEM_DELIVERY_PLAN.md](../../../planning/FULL_SYSTEM_DELIVERY_PLAN.md); [MASTER_PLAN.md](../../../planning/MASTER_PLAN.md) defines completion. Required capability groups are:

1. GitHub authorization, repository selection, ADR/source/config/docs/test collection, commits/pushes, PRs, issues/discussions, and manual/API/webhook/scheduled triggers.
2. Incremental changes and relevance filtering with visible source coverage and collection failures.
3. Lexical/vector evidence retrieval with eligible source revisions, spans, query provenance and runtime observations where applicable.
4. LLM-assisted extraction, evidence relations and explanations with review, structured/citation-validated output, deterministic numerical checks and abstention.
5. Versioned status aggregation, interpretable confidence/evidence-strength metadata, significant-change detection and historical records.
6. Evidence-based recommendations, investigation actions and ADR review/update suggestions for human judgment.
7. Relational/vector storage, durable jobs, periodic reconciliation, external model integration, retention and recovery.
8. Web connection/setup, ADR and assumption review, dashboard, evidence/explanations, trends, recommendation review and in-app alerts/notifications.
9. Runtime collection from an owned instrumented service, confirmed metric bindings, deployment/environment scope, missingness and freshness.
10. Reproducible installation, demonstration, acceptance checks, experiment/replay tools and a handoff independent of coding-assistant access.

These are planned requirements. A real external integration must pass its own check; a fixture or stub does not close it. The historical FR-1–FR-8 below remain useful for the offline core. Their research-only MVP boundary, optional-product wording and blanket no-code claims are superseded. Pilot protocols and schemas retain their existing meaning.

## Historical research-prototype requirements

**Document state:** Proposed requirements; this is not an implemented product specification.

## Evidence and status

- **Confirmed:** No product functionality, tests, benchmark, or evaluation results are present in the inspected workspace.
- **Proposed:** Requirements below define a research-prototype direction. Identifiers are planning references, not commitments that the features exist.
- **Open / awaiting approval:** Pilot outcomes, literature audit, final MVP boundaries, privacy posture, and implementation decisions.
- **Decisions awaiting approval:** Which artifact sources and privacy controls enter the MVP, and whether the feasibility and literature gates justify implementation.
- **Implemented:** None of the requirements below.
- **Verified:** No product requirement has been verified by tests.
- **Evaluated:** No product or research performance has been measured.

## Vision

Build a minimal repository-evidence analysis pipeline that enables a human to inspect how later repository artifacts relate to an assumption underlying an ADR, with source provenance and conservative uncertainty handling. The prototype's first purpose is empirical research, not operational architecture governance.

## Users and jobs to be done

| User | Need |
|---|---|
| Researcher | Assemble reproducible cases and evaluate assumption/evidence assessment methods against human annotations. |
| Annotator / reviewer | Inspect an assumption and source-grounded later artifacts, label relevance and relation, and record rationale and uncertainty. |
| Architect / maintainer | Explore traceable evidence for an assumption without mistaking missing evidence for contradiction or an assumption assessment for a decision verdict. |

User needs are proposed and not yet validated through interviews or deployment.

## Proposed functional requirements

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-1 | Identify candidate ADRs in a configured repository snapshot. | Records each candidate's path, revision, detection rule, and reason; supports explicit inclusion and exclusion; a human can inspect the original content. |
| FR-2 | Extract or capture candidate decisions and assumptions. | Every assumption links to its source passage or is explicitly marked as inferred; supports multiple atomic assumptions and an `uncertain` extraction state; no unsupported extraction is silently treated as fact. |
| FR-3 | Retrieve candidate artifacts created after the relevant decision time. | Search scope, cutoff, query/strategy, artifact identity, timestamps, and retrieval outcome are recorded; artifacts outside the cutoff are excluded from post-decision evidence. |
| FR-4 | Assess evidence relation to an assumption. | Each candidate is labeled `SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, or `INSUFFICIENT`, with rationale and provenance; no-evidence cases do not become `CONTRADICTS`. |
| FR-5 | Derive a conservative aggregate status. | Status is `SUPPORTED`, `CONTRADICTED`, or `UNCERTAIN` under the approved aggregation rules; conflicting, insufficient, or unavailable evidence remains distinguishable and does not produce false certainty. |
| FR-6 | Preserve evidence provenance and limitations. | A reviewer can navigate to or identify the source artifact, revision, relevant span, event and retrieval times, and any access or retrieval failure. |
| FR-7 | Support benchmark annotation and adjudication. | Independent labels, annotator identity pseudonym/role, guideline version, rationale, disagreement, adjudication, and exclusion reason can be represented separately from system predictions. |
| FR-8 | Export research records in a documented, portable format. | Export includes stable IDs, schema/version, provenance, timestamps, labels, and explicit missing-value meanings; sensitive credentials are not included. |

FR-1 through FR-8 are proposed, subject to feasibility and privacy review.

## Non-functional requirements

- **Traceability:** Every generated claim must resolve to source material and a processing record, or be explicitly marked as lacking such provenance.
- **Temporal correctness:** Preserve source event time, retrieval time, revision identity, decision cutoff, and uncertainty about chronology.
- **Conservative behavior:** Distinguish no evidence, retrieval failure, insufficient evidence, conflicting evidence, outdated evidence, and direct contradiction.
- **Reproducibility:** Record configuration, tool/model version where applicable, prompts, parameters, source snapshot, schema, and code revision.
- **Portability:** Keep the data model and exports independent of a selected database or hosting vendor.
- **Usability for review:** Present original context alongside any extracted claim or evidence snippet; do not make automated output appear authoritative.
- **Reliability and cost:** Measure runtime, failures, token/API use, and cost in experiments before setting service-level targets.
- **Accessibility:** Any eventual user interface should expose keyboard-accessible source navigation and status text; a dashboard is not a current MVP commitment.

## Inputs and outputs

**Proposed inputs:** repository URL or local snapshot; explicit revision or collection window; ADR detection configuration; decision/ADR date where available; user-approved access credentials handled outside exported data; annotation and experiment configuration.

**Proposed outputs:** ADR/decision/assumption records; candidate evidence artifact records; per-pair relation labels and rationale; aggregate status and its derivation; source provenance; retrieval failures, exclusions, and unresolved ambiguity; portable dataset/export.

No output should imply that repository text alone proves runtime behavior or that an assumption status determines decision quality.

## MVP scope

The candidate MVP is a repository-evidence analysis pipeline with inspectable provenance and a human-review/annotation workflow sufficient for the approved study. A narrow, declared set of ADR and artifact sources should be chosen only after the pilot.

**Not in MVP by default:** production monitoring integrations, mandatory Prometheus, multi-agent orchestration, automatic architecture redesign, governance workflow, recommendations, or dashboard. The research team may reconsider a dashboard only if a measurable research question requires it; do not bundle it into product scope by assumption.

## Security and privacy requirements (proposed)

- Use least-privilege, read-only repository access where possible; do not request write scopes for analysis.
- Keep tokens in approved secret storage, redact them from logs, and never include them in exports or prompts.
- Treat repository content, issue text, and pull-request content as untrusted input, including possible prompt injection.
- Define retention, deletion, access control, and data-subject/contact processes before collecting data at scale.
- Prefer public and permissively reusable materials for the pilot; public visibility does not itself resolve license, privacy, or ethics concerns.
- Do not send private repository content to external model services without explicit authorization and a documented data-processing review.
- Record access errors separately; do not reinterpret them as absence of evidence.

## Acceptance and release gates

The proposed MVP is acceptable only if all are met:

1. Pilot and literature gates in the [implementation plan](../planning/IMPLEMENTATION_PLAN.md) are approved and passed.
2. All included source types and their temporal semantics are documented.
3. FR-1 through FR-8 have testable checks; malformed, unavailable, and out-of-window data have explicit outcomes.
4. Relation labels and aggregate statuses follow the approved [annotation guidelines](../../../research/ANNOTATION_GUIDELINES.md).
5. A reviewer can trace each assessment to source revisions and processing records.
6. No-evidence and retrieval-failure cases remain `UNCERTAIN`, not `CONTRADICTED`.
7. Security, privacy, reproducibility, and export limitations are documented and reviewed.
8. Evaluation uses a held-out protocol and reports uncertainty and failure modes; no claim exceeds the evidence.

These are proposed gates; none has been satisfied or verified yet.
