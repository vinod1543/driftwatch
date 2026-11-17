# Proposed Data Model

> **Versioning notice — 3 November 2026:** this is the historical repository-study conceptual model. The full product's planned v2 entities, time/scope fields, deployment bindings, jobs, alerts and migrations are defined in [FULL_SYSTEM_ARCHITECTURE.md](../../../architecture/FULL_SYSTEM_ARCHITECTURE.md). Existing v1 Python/CSV contracts remain unchanged. Do not treat the old `cutoff_time` as an upper knowledge-time bound or silently migrate historical records.

**State: PROPOSED — NOT IMPLEMENTED.** Logical entities only; no database, serialization format, or physical schema is selected.

## Evidence and status

- **Confirmed:** Provenance and temporal distinctions are necessary to the stated research task.
- **Proposed:** Entities and relationships below.
- **Project-lead-approved working defaults (2026-10-17):** Explicit assumptions primary, temporal cutoff/proxy semantics, relation/status labels, and separate retrieval outcomes; see [M0_DECISION_RECORD.md](../../../planning/M0_DECISION_RECORD.md) and [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md).
- **Open:** Identifier strategy, exact source-specific timestamp availability, storage format, retention, and shareability. No collection or data-handling review is implied complete.
- **Implementation decisions:** Canonical identifiers, snapshot/content-retention policy, and portable interchange format remain open until source and data-governance constraints are known.
- **Implemented / verified / evaluated:** No schema or data store exists; no data has been evaluated.

## Entity overview

| Entity | Purpose and key fields |
|---|---|
| **Repository** | Stable repository identifier, canonical URL, host, visibility/access class, license/rights note, language/ecosystem metadata, selection frame and eligibility. Do not embed credentials. |
| **RepositorySnapshot** | Repository reference, revision/commit hash, snapshot time, collection window, source/API version, content hash/manifest where permitted, completeness and access outcome. |
| **ADR** | Repository/snapshot reference, path or external ID, title, raw-content locator/hash, format, first-seen/last-modified times, first ADR-introducing commit/revision and its timestamp, detection rule/confidence, eligibility and exclusion reason. |
| **Decision** | ADR reference, stable local ID, decision statement/span, decision status if recorded, evidenced adoption time or estimate, time basis/confidence, context and consequences references. Keep actual adoption distinct from the first ADR-introducing commit. If adoption time cannot be established, the latter may be used only as a labelled **ADR-record-time proxy**; proxy-relative evidence does not prove that it postdates actual adoption. Do not infer adoption from file time without recording the inference. |
| **Assumption** | Decision reference, verbatim text/span, normalized atomic proposition, explicit/inferred flag, extraction method/version, scope and validity interval if known, checkability judgment/reason, ambiguity and annotator provenance. |
| **EvidenceArtifact** | Repository/snapshot reference, artifact type (commit, PR, issue, code, config, documentation, other), stable source ID/URL/path, revision, title/text locator/hash, author/committer/created/updated/event times, retrieval time, access outcome, license/retention constraints. |
| **EvidenceRelationship** | Assumption and artifact references; temporal eligibility and basis; relevance/relation label; rationale and cited span; annotator or model identity; guideline/model/prompt version; confidence/uncertainty; retrieval run and rank. |
| **Assessment** | Assumption reference, aggregate status (`SUPPORTED`, `CONTRADICTED`, `UNCERTAIN`), exact evidence relationships considered, aggregation rule/version, rationale, processing completion, evaluator type, created time. |
| **Annotation** | Unit reference (assumption, evidence relationship, or assessment), independent annotator pseudonym, label, rationale, confidence/unknowns, guideline version, timestamp, adjudication linkage. Keep initial and adjudicated labels separate. |
| **Experiment** | Protocol/version, research question, dataset/snapshot manifest, split assignment, method/baseline/model, configuration, code revision, run timestamps, metrics and uncertainty, exclusions/deviations. |
| **Run / ProvenanceRecord** | Run ID, component/stage, input/output IDs, source and tool/model versions, configuration/prompt hash, start/end time, status, error/failure reason, retry relation. |

## Relationships

```mermaid
erDiagram
    REPOSITORY ||--o{ REPOSITORY_SNAPSHOT : has
    REPOSITORY ||--o{ ADR : contains
    REPOSITORY_SNAPSHOT ||--o{ ADR : observes
    ADR ||--o{ DECISION : records
    DECISION ||--o{ ASSUMPTION : relies_on
    REPOSITORY ||--o{ EVIDENCE_ARTIFACT : contains
    REPOSITORY_SNAPSHOT ||--o{ EVIDENCE_ARTIFACT : observes
    ASSUMPTION ||--o{ EVIDENCE_RELATIONSHIP : evaluated_against
    EVIDENCE_ARTIFACT ||--o{ EVIDENCE_RELATIONSHIP : participates_in
    ASSUMPTION ||--o{ ASSESSMENT : receives
    ASSESSMENT ||--o{ EVIDENCE_RELATIONSHIP : aggregates
    EXPERIMENT ||--o{ ASSESSMENT : evaluates
```

The diagram is conceptual. Annotation and run/provenance records may reference any entity. Relationship cardinalities should permit many-to-many evidence and multiple assessments over time or under different methods.

## Temporal and provenance rules

- Never overload a single `date` field. Represent source event/creation, author time, committer time, modification time, retrieval time, snapshot time, and inferred decision time separately.
- Preserve raw source locator and stable revision/identifier plus relevant text span or content hash where lawful.
- Distinguish unknown time from missing source and failed access. Record time zone and precision when available.
- Store the decision cutoff and its derivation with every evidence-eligibility judgment; distinguish an evidenced adoption-time cutoff from the first-ADR-commit ADR-record-time proxy and unknown time.
- Mark cases whose only operational cutoff is the first ADR-introducing commit as `PROXY_RELATIVE`; do not represent those as proven post-adoption evidence.
- For the pilot, record whether each primary case meets the approved six-month opportunity window between cutoff and frozen snapshot; record deviations rather than treating the window as universal.
- When the proxy is used, preserve that limitation in the assessment/report provenance: evidence is later only relative to ADR-record time, and temporal sensitivity analysis should compare plausible cutoffs or exclude ambiguous artifacts where possible.
- Store model-generated hypotheses separately from human annotations and adjudication.
- Every aggregate assessment references the exact evidence relationships considered, excluded evidence, rule version, and processing outcome.
- Keep an append-only audit trail or equivalent version history for annotation revisions and protocol deviations.

## Status and missingness vocabulary

Pair relation labels: `SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, `INSUFFICIENT`. Aggregate status: `SUPPORTED`, `CONTRADICTED`, `UNCERTAIN`. Retrieval outcome is a separate field (e.g., `COMPLETED_WITH_RESULTS`, `NO_EVIDENCE_FOUND`, `RETRIEVAL_FAILED`, `PARTIAL`, `NOT_ATTEMPTED`). These must not be collapsed into one enum; neither no evidence nor retrieval failure implies contradiction.

## Open modeling choices

Whether repository snapshots materialize all artifact contents or only locators; how sensitive/private content is represented; URI stability; handling of deleted artifacts; exact validity intervals; and portable interchange format are open. Resolve them after the [pilot](../../../research/FEASIBILITY_PILOT.md) and data/privacy review, before implementation.

The approved M0 protocol defaults govern feasibility-pilot annotations, including explicit-primary/inferred-secondary scope, time-basis labels, `PROXY_RELATIVE` cases, independent annotation, and the separation of relation/status labels from retrieval outcomes. The [Pilot Data Dictionary](../../../research/PILOT_DATA_DICTIONARY.md) is authoritative for the pilot CSV schema and controlled values, including the distinction between `COMPLETED_WITH_RESULTS` and `NO_EVIDENCE_FOUND`, and temporal eligibility states. Approval of this conceptual model does not authorize collection; complete the [pilot execution pre-flight](../../../research/PILOT_EXECUTION_PLAN.md) first.
