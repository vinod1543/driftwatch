# Provisional Annotation Guidelines

**Document state:** Project-lead-approved working annotation defaults (2026-10-17); operational draft v0.1 dated 2026-10-18; not frozen or a validated annotation instrument.

The [Pilot Data Dictionary](PILOT_DATA_DICTIONARY.md) is authoritative for pilot CSV fields, exact machine-readable values, blank semantics, identifier links, and adjudication records.

## Evidence and status

- **Confirmed:** The intended task concerns assumptions linked to ADRs and evidence created later in repository history.
- **Approved working defaults:** Explicit assumptions are primary; inferred assumptions are separate secondary cases; temporal proxy handling, relation/status labels, conservative missingness handling, and independent annotation are recorded in [M0_DECISION_RECORD.md](../planning/M0_DECISION_RECORD.md).
- **Open before execution:** Freeze this guideline version, assign annotators/adjudicator, and complete calibration and the [pilot execution pre-flight](PILOT_EXECUTION_PLAN.md). This document does not claim data-handling review is complete.
- **Implemented / verified / evaluated:** No annotation tool, annotation corpus, reliability statistic, or guideline validation exists.

## Versioning and calibration procedure

This document is a draft, not a frozen version. After required ethics, rights, and data-handling decisions are recorded, calibrate and finalize the text before annotation:

1. The two independent annotators and adjudicator review these rules and the canonical data dictionary. Do not create or use synthetic, dummy, or placeholder research cases as training or calibration data.
2. Once genuine pilot cases are lawfully available, select two genuine assumption/evidence units for calibration from the pilot work; do not add ADRs or cases beyond the approved sample for this purpose. Keep these units outside the prespecified double-annotation agreement subset. Both annotators label them independently first, then compare and discuss disagreements with the adjudicator. No system prediction is shown.
3. Resolve wording ambiguities by dated edits to this guideline, preserving prior versions. Record each substantive edit and rationale. Freeze the resulting guideline as version `1.0` only after the project lead and annotators approve its operational clarity; store its SHA-256 in the protocol manifest.
4. After the freeze, the annotators independently label the prespecified subset without seeing each other's initial records, calibration discussion records, or system predictions. Calibration units may be annotated for the pilot funnel but are excluded from agreement estimates because they were discussed. Keep original calibration labels and discussion separate from the later frozen-version annotation rows.
5. If calibration cannot be completed because fewer than two genuine units are available, record the shortfall and do not claim calibrated annotation readiness. Any post-freeze guideline change creates a new version; stop affected annotation, preserve prior records, and document which cases must be reannotated under the new version.

Annotator, adjudicator, and custodian identities are not assigned in this document. Use study pseudonyms in research records; record the real role assignments in the restricted operational record, not in public study data.

## Annotation unit and record

The base unit is an **assumption-evidence pair**: one atomic assumption and one candidate artifact (or explicitly recorded search outcome) within a declared repository snapshot and temporal scope. Annotate assumption identification and checkability separately. Do not derive a status from one pair without aggregating all eligible evidence and preserving conflicts.

For each judgment record source span, artifact identity/revision, temporal basis, label, rationale, annotator, guideline version, confidence or uncertainty note, and any limitation. Guidelines version with each annotation.

## Identifying assumptions

An **assumption** is a proposition treated as true, expected, or sufficiently likely in the ADR's rationale, context, constraints, or consequences, and whose truth bears on the decision's rationale. An explicit assumption is directly stated as such or clearly asserted. An inferred assumption is a necessary or strongly implied proposition not stated as an assumption; annotate separately and quote the passage supporting the inference.

For the pilot, **explicit assumptions are the primary category** for the feasibility funnel and primary annotation analyses. **Inferred assumptions are secondary**: label and report them separately, with the inference passage and rationale. Do not pool primary and secondary counts or agreement results unless a later approved analysis explicitly does so.

In the pilot data, use `EXPLICIT` or `INFERRED`; record `ATOMIC`, `COMPOUND`, or `AMBIGUOUS` for atomicity, and `CHECKABLE`, `NOT_CHECKABLE`, or `UNCERTAIN` for checkability. The [Pilot Data Dictionary](PILOT_DATA_DICTIONARY.md) defines these codes and blank semantics.

Prefer the author's wording. Split a compound statement into atomic claims only if each can be assessed independently without changing meaning. Preserve a link to the original text and document any normalization. Do not turn goals, preferences, requirements, or decisions into assumptions merely because they are declarative.

If the authorial meaning, scope, subject, predicate, or temporal horizon cannot be determined, mark it ambiguous and explain; do not force a binary interpretation.

## Assessing checkability

Mark an assumption **checkable** if it is sufficiently scoped and has a plausible observable implication in the declared repository artifacts and time window. This is about whether evidence could be sought, not whether evidence exists or is conclusive.

Mark **not checkable** if the claim is purely normative, unbounded, inaccessible in the selected sources, too vague to operationalize, or depends on external/runtime facts that the study does not collect. Record the reason. If checkability is uncertain, retain that uncertainty rather than excluding silently.

## Evidence scope and temporal eligibility

Distinguish actual decision-adoption time from the first committed revision introducing the ADR. Use an evidenced adoption time when available; otherwise the default operational cutoff is the first ADR-introducing commit, explicitly labelled **ADR-record time (proxy for decision time)**. Evidence found after that commit is only later relative to ADR-record time; do not claim it necessarily postdates actual adoption. Keep commit author/committer, artifact event/creation/update, retrieval, and snapshot times distinct. If event time is ambiguous, flag it; do not infer chronology from retrieval time alone. A retrospective ADR edit is not automatically evidence that the underlying event occurred later.

Annotators record whether the cutoff is evidenced adoption time, proxy ADR-record time, or unknown, with source and precision. Mark proxy-based cases `PROXY_RELATIVE`. The pilot report must separate these groups and include a sensitivity analysis using plausible alternative cutoffs where available and/or excluding temporally ambiguous artifacts; report case/status changes and interpret proxy-based outcomes as relative to ADR-record time.

Assess the artifact in context, not just a retrieved snippet. Record the source, revision, stable locator, relevant span, and limitations. Evidence can be relevant but insufficient to resolve the proposition.

## Evidence relation labels

- **SUPPORTS:** The artifact provides credible, scope-aligned evidence in favor of the assumption for the relevant time/context. State what it supports and what it does not establish.
- **CONTRADICTS:** The artifact provides credible, scope-aligned evidence that directly conflicts with the assumption as operationalized. Identify the contradicted proposition and temporal scope. A change in implementation or architecture is not by itself contradiction.
- **IRRELEVANT:** The artifact is inspectable and within the search but does not bear on the assumption.
- **INSUFFICIENT:** The artifact is potentially relevant but cannot establish support or contradiction—for example, it is ambiguous, indirect, incomplete, out of scope, or too weak.

`INSUFFICIENT` labels an artifact-assumption relation. It must not be used as a synonym for “nothing was found.”

## Aggregate assumption statuses

Derive status across eligible evidence using the approved study rule:

- **SUPPORTED:** Sufficient credible evidence supports the assumption within the defined scope, with no unresolved material contradiction.
- **CONTRADICTED:** Sufficient credible evidence directly contradicts the assumption within the defined scope, with no unresolved material support that changes the conclusion.
- **UNCERTAIN:** Evidence is absent, retrieval failed, evidence is insufficient or conflicting, chronology/scope is unresolved, or available evidence does not meet the sufficiency criteria.

The minimum sufficiency/aggregation rule must be calibrated before benchmark annotation. Never map status solely from a count of pair labels. Preserve mixed evidence, temporal ambiguity, and rationale; no-evidence and retrieval-failure outcomes remain distinct and both imply `UNCERTAIN` absent other sufficient evidence. Preserve original independent labels and adjudication separately. A `CONTRADICTED` assumption status does not entail that the decision was wrong.

## Required distinctions

| Situation | Annotation treatment | Aggregate implication |
|---|---|---|
| Search completed within documented scope; no candidate artifact found | Record `NO_EVIDENCE_FOUND` retrieval outcome, not a relation label. | `UNCERTAIN`; absence is not contradiction. |
| Search could not run, access denied, API failed, or source unavailable | Record `RETRIEVAL_FAILED` and cause/scope. | `UNCERTAIN`; do not equate failure with absence. |
| Candidate artifact bears on the claim but cannot resolve it | Pair label `INSUFFICIENT`, explain limitation. | Usually `UNCERTAIN` unless other evidence resolves it. |
| Credible evidence supports and credible evidence contradicts, or conclusion depends on scope/time | Preserve both pair labels, temporal contexts, and conflict. | `UNCERTAIN` until an approved rule resolves a scoped conflict. |
| Evidence was true only in an earlier period or later became obsolete | Record validity interval and temporal relevance. Do not treat outdated evidence as current evidence. | Assess separately by time scope; otherwise `UNCERTAIN`. |
| Direct, temporally eligible evidence conflicts with the scoped assumption | Pair label `CONTRADICTS`, with direct rationale and source. | May contribute to `CONTRADICTED` only under sufficiency/aggregation criteria. |

## Independent annotation and disagreement resolution

Use at least two independent annotators for a prespecified, repository-diverse subset. The approved working execution plan selects at least 20 assumption-level evidence bundles (all eligible bundles if fewer than 20) reproducibly before labels or model outputs are inspected; include a separate completed-no-evidence control of up to five cases where available. Annotators work independently before discussion and, when feasible, without seeing model predictions or each other's labels. Calibrate only on genuine, eligible pilot cases after required approvals; if too few are available, record the shortfall rather than substituting synthetic examples. Freeze guideline version for a batch. Record assumption-boundary, explicit/inferred category, checkability, evidence-eligibility, time-basis, relation, and status disagreements separately.

After independent annotation, report raw agreement, label prevalence, per-label confusion, and suitable chance-corrected agreement (Cohen's kappa where appropriate, with a prevalence-robust measure such as Gwet's AC1 as a complement). Do not impose a universal post-hoc kappa threshold. Discuss disagreements with source context and guideline version. A designated adjudicator records the decision, rationale, and whether the guideline changed. Preserve all original labels. Pilot agreement is descriptive evidence about workability and disagreement, not definitive validation of the guidelines or task. If resolution requires unavailable facts or subjective interpretation, retain `UNCERTAIN`/ambiguous rather than manufacturing consensus.

For source-specific timestamp interpretation, frozen repository scope, and six-month opportunity-window rule, follow [PILOT_EXECUTION_PLAN.md](PILOT_EXECUTION_PLAN.md). Temporal eligibility uses `ELIGIBLE`, `INELIGIBLE`, or `TEMPORALLY_UNCERTAIN`. Retrieval outcomes are `COMPLETED_WITH_RESULTS`, `NO_EVIDENCE_FOUND`, `PARTIAL`, `RETRIEVAL_FAILED`, or `NOT_ATTEMPTED`; no-results and failure are distinct. A proxy-timed case is `PROXY_RELATIVE`; it is not evidence that the artifact necessarily postdates actual decision adoption.

Independent pair labels are preserved as separate annotator records; aggregate statuses are recorded separately per annotator. The workflow values `OUTSIDE_DOUBLE_ANNOTATION`, `AWAITING_COMPARISON`, `AGREED`, `RESOLVED_BY_ADJUDICATION`, and `UNRESOLVED` describe adjudication workflow only. Retain both original records and any resolved result/rationale in the separate adjudication record; never replace an original label. See the [Pilot Data Dictionary](PILOT_DATA_DICTIONARY.md) for exact field and blank semantics.

## Provenance minimum

Record repository and snapshot/revision; ADR path/revision and original span; assumption normalized text plus explicit/inferred flag; decision cutoff and basis; evidence source type, stable path/URL/ID and revision; event and retrieval timestamps; exact relevant span or permitted hash/locator; search scope and outcome; annotator and guideline version; label and rationale; and any access, licensing, or temporal limitation.

See [FEASIBILITY_PILOT.md](FEASIBILITY_PILOT.md) for screening and [DATA_MODEL.md](../archive/2026-11-03/architecture/DATA_MODEL.md) for a proposed representation.
