# Proposed System Architecture

> **Superseded product architecture — 3 November 2026:** use [FULL_SYSTEM_ARCHITECTURE.md](../../../architecture/FULL_SYSTEM_ARCHITECTURE.md) and the [master plan](../../../planning/MASTER_PLAN.md) for the complete product. The earlier batch research design below is retained as history/context for offline modules. Its blanket no-code statement and optional-product boundaries are obsolete.

**State: PROPOSED — NOT IMPLEMENTED.** This is a minimal research-prototype architecture, subject to feasibility, literature, privacy, and scope gates.

## Evidence and status

- **Confirmed:** No application code, services, or infrastructure exist in the inspected workspace.
- **Proposed:** A modular, batch-oriented repository evidence pipeline below.
- **Open:** Languages, repository APIs, models, deployment mode, persistence, and user interface are not selected.
- **Decisions awaiting approval:** Supported repository/artifact sources, local versus hosted execution, persistence format, and whether any LLM-assisted component is justified.
- **Implemented / verified / evaluated:** Nothing in this architecture has been implemented, tested, or evaluated.

## Proposed pipeline

```mermaid
flowchart LR
    A[Repository snapshot and scope] --> B[Source inventory and ADR detector]
    B --> C[ADR and decision records]
    C --> D[Assumption candidate extraction]
    D --> E[Human review and annotation]
    A --> F[Artifact collectors]
    C --> G[Decision cutoff and temporal policy]
    F --> H[Evidence candidate index]
    G --> H
    D --> I[Evidence retrieval]
    H --> I
    I --> J[Evidence relation assessment]
    E --> J
    J --> K[Conservative status aggregation]
    K --> L[Traceable export and evaluation]
    E --> L
    M[Run configuration, schema and provenance log] -. governs .-> B
    M -. governs .-> D
    M -. governs .-> F
    M -. governs .-> I
    M -. governs .-> J
```

Mermaid source is editable. The diagram describes proposed data flow, not running components.

## Component responsibilities and boundaries

1. **Snapshot/scope manager:** identifies repository, revision, collection window, allowed artifact types, and decision-time policy. Prefer immutable snapshots for experiments.
2. **Source inventory and ADR detector:** deterministic path/format rules enumerate candidate ADRs; keep detector rationale and missed/ambiguous cases reviewable.
3. **Decision/assumption extraction:** captures source passages and candidate structured claims. LLM assistance may be evaluated but cannot silently replace source text or human labels.
4. **Artifact collectors:** retrieve commits, PRs, issues, code, configuration, and docs only where source access and project scope permit. Record event and retrieval metadata.
5. **Temporal filter and evidence index:** deterministic cutoff logic and indexing; uncertain chronology is surfaced, not guessed.
6. **Evidence retriever:** finds candidate artifacts for each assumption and records query/configuration, rank, and retrieval outcome.
7. **Relation assessor:** proposes pair labels with supporting spans and rationale. Deterministic rules and/or LLM assistance must be separately identifiable and evaluated.
8. **Status aggregator:** applies versioned, conservative aggregation rules; conflicts, no evidence, and failures remain uncertain.
9. **Annotation/evaluation/export:** stores independent human labels separate from predictions, computes approved metrics, and exports provenance-rich data.
10. **Provenance/run log:** binds outputs to source snapshot, code/config/schema/guideline versions, model/prompt when used, timestamps, and failures.

No multi-agent orchestration, mandatory Prometheus integration, automatic redesign, or general-purpose dashboard is required by this pipeline.

## Deterministic vs. LLM-assisted processing

**Deterministic by default:** repository identity/revision recording, file enumeration, parsers where available, stable IDs, temporal comparisons when timestamps are reliable, schema validation, deduplication, export, metric calculation, and status aggregation from approved rules.

**Potentially LLM-assisted and experimentally gated:** candidate assumption extraction, semantic evidence ranking, pair-relation suggestion, and explanation drafting. Every output must retain cited source spans, model/version/prompt/configuration, and an abstention path. Model output is a hypothesis, not evidence; unsupported citations or absent sources are failures. Human annotation remains separate from model prediction.

The pilot may show that LLM involvement is unnecessary or inappropriate. No model provider, model, or external data transfer is selected.

## Data flow and provenance

Each run begins with a declared repository snapshot and query scope. ADR candidates link to source revisions and decision records; assumptions link to verbatim spans; artifacts link to source IDs, revision, event time and retrieval time; evidence relations link both endpoints and their rationale. Derived statuses link to the exact relation set and aggregation-rule version. Predictions never overwrite annotations.

## Failure handling

- Missing, deleted, inaccessible, and empty sources receive distinct outcomes.
- Retrieval/query/API/parser failure is explicit and retryable where appropriate; it is never recorded as “no evidence.”
- Unknown/ambiguous chronology excludes evidence from definitive later-evidence status or marks it temporal-uncertain.
- LLM timeout, invalid output, unsupported citation, or refusal is captured as a model-processing failure; do not silently synthesize a successful assessment.
- Partial runs preserve successful records and mark incomplete stages. Status is `UNCERTAIN` if required evidence processing did not complete.
- Schema/version incompatibility fails validation rather than silently coercing labels.

## Related documents

The proposed entities are in [DATA_MODEL.md](DATA_MODEL.md). Requirements and acceptance criteria are in [PRD.md](../project/PRD.md). Research gates are in [FEASIBILITY_PILOT.md](../../../research/FEASIBILITY_PILOT.md) and [IMPLEMENTATION_PLAN.md](../planning/IMPLEMENTATION_PLAN.md).
