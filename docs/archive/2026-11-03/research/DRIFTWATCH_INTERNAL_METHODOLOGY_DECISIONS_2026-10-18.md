# DriftWatch Internal Methodology Decisions

**Decision date:** 2026-10-18  
**Decision owner:** DriftWatch project lead  
**Document status:** Internal methodology decisions adopted for protocol preparation; not a frozen execution protocol, ethics determination, rights clearance, storage approval, or authorization to collect data.

## Scope and relationship to existing records

This memo resolves routine internal research-design choices using the existing M0 working defaults and supporting research records. It does not amend [M0_DECISION_RECORD.md](../../../planning/M0_DECISION_RECORD.md), change any preflight status, or authorize repository-content acquisition.

The canonical [preflight checklist](../../../research/PILOT_PREFLIGHT_CHECKLIST.md) remains **6 PASS / 10 UNRESOLVED / 0 FAIL**. The pilot remains **NOT STARTED** and **NOT READY TO START**. External rights, ethics, privacy/security, storage, retention, and platform-term decisions remain with the responsible authorities.

For every decision below:

- **Adopted internally** means the project will use this rule when preparing the protocol, subject to final protocol freeze.
- **Proposed/not frozen** means the rule is specified but still requires a freeze artifact or later evidence before execution.
- **External approval required** means the project lead cannot close the requirement.

## 1. Candidate data strategy

### Decision

Use the **ADRMiner corpus/artifact as the primary candidate frame** for identifying candidate architectural decision records, after its exact version, provenance, repository references, accessibility, and applicable terms are verified.

Treat the existing **GitHub metadata discovery as a fallback and frame-coverage investigation**, not as an automatic substitute for ADRMiner. The GitHub results remain a partial metadata-only frame and must not be silently merged with ADRMiner or treated as a census.

Neither frame choice authorizes opening or acquiring source content. Source-level rights, platform terms, privacy/security, ethics, storage, and retention gates remain unresolved until their required written evidence exists.

### Rationale

This preserves the approved strategy in [FEASIBILITY_PILOT.md](../../../research/FEASIBILITY_PILOT.md) and [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md): ADRMiner is preferred, while a predeclared GitHub query set is available if ADRMiner is unusable. It avoids treating the partial GitHub result as equivalent to the preferred artifact and preserves the documented distinction between metadata discovery and content collection.

### Alternatives considered

- **Use GitHub metadata as the primary frame:** rejected for now because the saved discovery is partial, several queries reached the result ceiling, candidate paths were not tree-verified, and source terms remain unresolved.
- **Combine ADRMiner and GitHub results:** rejected because frame mixing would change the population and selection probabilities without a documented amendment.
- **Select a frame immediately:** rejected because PF-03 and the external rights/terms requirements are not closed.

### Limitations

ADRMiner's corpus provenance/count reconciliation and source-repository text rights remain open. If ADRMiner cannot be cleared, the project lead must record a dated decision adopting the predeclared GitHub fallback and its known coverage limits before using it. No current frame supports prevalence or generalizability claims.

**State:** Internal strategy adopted; frame selection and PF-03 remain **not frozen / unresolved**.

## 2. Unit of analysis and population

### Decision

Use one **explicit, atomic, checkable architectural assumption associated with an ADR**, paired with each candidate later repository artifact or explicitly recorded search outcome within a declared repository snapshot and temporal scope.

Use explicit assumptions as the primary analysis population. Keep inferred assumptions outside the primary analysis and report them separately as exploratory, as already required by M0 and the feasibility protocol.

Keep evidence-level and assumption-level units separate:

- Evidence relation: one artifact-assumption pair, labeled `SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, or `INSUFFICIENT`.
- Aggregate assumption status: `SUPPORTED`, `CONTRADICTED`, or `UNCERTAIN`, computed only after preserving all relevant evidence and retrieval states.

`CONTRADICTS` means that the specified artifact conflicts with the operationalized assumption in its scope and time. It does **not** prove that the architectural decision itself was wrong or invalid.

### Rationale

This follows [RESEARCH_SPECIFICATION.md](RESEARCH_SPECIFICATION.md), [FEASIBILITY_PILOT.md](../../../research/FEASIBILITY_PILOT.md), and [ANNOTATION_GUIDELINES.md](../../../research/ANNOTATION_GUIDELINES.md). It prevents inferred claims, evidence labels, and decision correctness from being conflated.

### Alternatives considered

- **Pool inferred and explicit assumptions:** rejected because the approved protocol defines inferred assumptions as secondary.
- **Use ADRs or repositories as the sole unit:** rejected because the research question concerns assumption-evidence relationships and aggregate assumption status.
- **Treat contradiction as decision failure:** rejected because the specification explicitly limits conclusions to the assumption relative to observed repository evidence.

### Limitations

The population is conditional on the selected frame and may not represent all ADRs. Atomicity and checkability still require human judgment and later guideline calibration.

**State:** Internal unit decision adopted; final operational instrument remains subject to PF-11.

## 3. Temporal validity and cutoff interpretation

### Decision

Use evidenced **actual decision-adoption time** when a reliable source documents it. When adoption time is unavailable, use the first commit introducing the ADR as an explicitly labeled **ADR-record-time proxy**.

For proxy cases:

- Preserve `PROXY_RELATIVE` and the proxy basis.
- Describe evidence only as later than the ADR record/proxy cutoff.
- Never describe it as definitively post-adoption.

Enforce the declared repository snapshot cutoff. Preserve uncertainty for missing, conflicting, ambiguous, unreconstructable, or version-uncertain timestamps. Keep decision-adoption, ADR-introduction, artifact event, author/committer, retrieval, and snapshot times distinct. Retrieval time is never event time.

### Rationale

This preserves PF-12, [ANNOTATION_GUIDELINES.md](../../../research/ANNOTATION_GUIDELINES.md), [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md), and [EXPERIMENT_PLAN.md](EXPERIMENT_PLAN.md). It prevents temporal leakage and avoids overstating what a proxy can establish.

### Alternatives considered

- **Use retrieval time as evidence time:** rejected because it cannot establish when the artifact event occurred.
- **Treat the first ADR commit as actual adoption:** rejected because it is only a proxy when adoption evidence is unavailable.
- **Discard every proxy case:** rejected because the approved protocol permits proxy-relative analysis, provided it is labeled and reported separately.

### Limitations

Actual adoption time may remain unavailable. A pilot report must separate actual-time and proxy-relative groups and perform the prescribed sensitivity analysis where alternative cutoffs or exclusion of temporally ambiguous artifacts are possible. No temporal conclusion can be evaluated before authorized real cases exist.

**State:** Internal temporal rule adopted; final application requires pinned revisions and PF-04/PF-16 evidence.

## 4. Sampling and selection

### Decision

Retain the approved seeded, date-band sampling approach:

- Approximately 40 ADRs from approximately 10 public repositories.
- Aim for at least 8 repositories and roughly 4 ADRs per repository where available.
- Use random seed `20261017`.
- Enumerate and eligibility-screen ADRs before examining later evidence.
- Prefer older/middle/newer date bands where feasible, then sample reproducibly within bands.
- Do not select based on likely support, contradiction, supersession, or apparent decision success.
- Record the complete candidate frame, selected and unselected items, exclusions, duplicates, revisions, hashes, shortfalls, and deviations.
- Preserve a six-month opportunity window between the operational cutoff and frozen snapshot where feasible; flag exceptions rather than silently substituting cases.
- Permit at most one approximately 20-ADR expansion only under the approved inconclusive conditions, using the pre-generated unsampled order.

Clarify the protocol as follows: repository ordering is generated from the canonical frame using the declared deterministic ranking procedure; ADR ordering and date-band selection are applied only after repository eligibility and ADR enumeration; any shortfall is recorded against the original target and is not repaired by outcome-based replacement. The initial sample, independent annotation subset, and eventual benchmark remain three distinct samples.

These are project-lead-approved feasibility defaults, not population estimates, power thresholds, or evidence of source coverage.

### Rationale

This resolves the remaining procedural ambiguity without inventing coverage findings. It preserves [FEASIBILITY_PILOT.md](../../../research/FEASIBILITY_PILOT.md), [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md), and [EXPERIMENT_PLAN.md](EXPERIMENT_PLAN.md).

### Alternatives considered

- **Increase or alter target counts now:** rejected because no outcome or frame-coverage evidence supports a change.
- **Replace shortfalls with convenient repositories/ADRs:** rejected because it would introduce selection bias.
- **Expand repeatedly until the threshold is met:** rejected because only one conditional expansion is approved.
- **Create a sample manifest now:** rejected because no frame is selected, no authorization exists, and no real cases may be created during preflight.

### Limitations

The target may be unattainable in the authorized frame. The current records do not establish how many genuine ADRs, assumptions, or evidence-bearing cases will exist. The plan is not frozen until PF-02, PF-03, and PF-16 are closed with a final manifest.

**State:** Internal sampling rule adopted for protocol preparation; sampling protocol and sample manifest remain proposed/not frozen.

## 5. Annotation and adjudication

### Decision

Apply the existing relation labels using an independent-first process:

1. Screen and assess assumption checkability before searching later evidence.
2. Record each artifact-assumption relation independently, with source span, temporal basis, rationale, limitation, and guideline version.
3. Keep `NO_EVIDENCE_FOUND`, `RETRIEVAL_FAILED`, `PARTIAL`, `NOT_ATTEMPTED`, inaccessible/deleted artifacts, and temporally uncertain artifacts distinct.
4. Do not convert missingness, retrieval failure, incomplete history, or ambiguity into `CONTRADICTS`.
5. Use two independent annotators and an adjudicator for the prespecified subset. Preserve both initial records and the adjudicated record.
6. Blind annotators to each other's initial labels and system predictions wherever practical.
7. Calibrate only on genuine eligible units after authorization; keep calibration units outside agreement estimates.
8. Resolve disagreements through documented adjudication. If the evidence or temporal relationship remains unresolved, preserve the uncertain label/status rather than forcing consensus.
9. Keep actual annotator, adjudicator, and custodian assignments in the restricted operations record. Do not invent identities or claim that independence exists before assignments and access separation are recorded.

### Rationale

This operationalizes [ANNOTATION_GUIDELINES.md](../../../research/ANNOTATION_GUIDELINES.md), [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md), and the data dictionary without adding new labels or thresholds.

### Alternatives considered

- **One annotator or consensus before independent records:** rejected because it cannot support the approved agreement analysis.
- **Use system predictions during initial labeling:** rejected because it risks contamination and conflicts with the blinding requirement.
- **Force a binary label when evidence is incomplete:** rejected because uncertainty and retrieval states are substantive study outcomes.

### Limitations

The guideline remains draft v0.1, real roles are unassigned, and no genuine calibration units exist. PF-09 and PF-11 therefore remain open. If fewer than two genuine units are available for calibration, the project must record the shortfall and must not claim calibrated annotation readiness.

**State:** Internal process adopted; assignments, calibration, guideline v1.0, and hash remain required.

## 6. Evaluation and reporting

### Decision

Separate feasibility reporting from predictive-performance claims.

The feasibility pilot will report, at minimum, absolute funnel counts and denominators for:

1. repositories screened,
2. ADRs screened,
3. ADRs with identifiable assumptions,
4. checkable assumptions,
5. cases with later evidence,
6. independently annotatable cases.

It will also report repository-level concentration, exclusions, missingness, evidence availability, temporal ambiguity, retrieval outcomes, and annotation completion. Explicit and inferred assumptions remain separate.

If an independent subset exists, report agreement and adjudication changes separately for assumption identification/checkability, evidence-pair relations, and aggregate status. Report coverage and uncertainty, not only decisive labels.

Any later benchmark evaluation must separately define and report:

- Extraction span/claim matching and denominators.
- Retrieval relevance and retrieval-failure treatment.
- Per-class relation and aggregate-status performance.
- `UNCERTAIN`, unanswerable, and abstention handling.
- Provenance validity and end-to-end grounding.
- Repository/source-type/explicit-versus-inferred stratification.
- Human agreement, prevalence, intervals, and adjudication changes.

Evidence-relation classification must remain separate from aggregate assumption assessment. Repository-level grouping, lineage deduplication, cutoff enforcement, test-label isolation, and comparable information available to each baseline are mandatory leakage controls. Baselines may be finalized only after the pilot and literature review establish comparable inputs and configurations. External LLM evaluation remains prohibited unless separately authorized.

The pilot may support only a feasibility decision under the approved practical rule. It must not be used to claim predictive accuracy, calibration, benchmark sufficiency, statistical power, prevalence, generalization, novelty, or that a retrieval/temporal/grounding component improves performance. If the sample-size rationale or evaluation specification remains insufficient, evaluation is limited to feasibility and descriptive workability.

### Rationale

This preserves [EXPERIMENT_PLAN.md](EXPERIMENT_PLAN.md) and the feasibility decision memo's distinction between the pilot gate and a later benchmark. It avoids inventing sample-size thresholds or converting a practical proceed signal into a performance claim.

### Alternatives considered

- **Treat the feasibility threshold as a benchmark-size or power justification:** rejected explicitly by the approved protocol.
- **Report one aggregate score:** rejected because it hides stage-specific failures, uncertainty, and provenance failures.
- **Compare baselines before equal-information conditions are fixed:** rejected because it would make performance differences uninterpretable.

### Limitations

No real cases, labels, baseline outputs, splits, or measurements exist. Matching tolerances, final denominators, power/sample-size rationale, and confirmatory hypotheses remain open for any later benchmark. The current software demonstration is engineering evidence only.

**State:** Feasibility reporting decisions adopted; predictive evaluation remains conditional and not frozen.

## Internal choices versus remaining approvals and evidence

### Internal choices adopted in this memo

- ADRMiner is the primary candidate-frame strategy; GitHub metadata is fallback/coverage evidence only.
- Explicit, atomic, checkable ADR assumptions are primary units; inferred assumptions are exploratory and separate.
- Actual adoption time takes precedence; first ADR commit is a labeled proxy only.
- The existing seeded/date-band/shortfall/one-expansion sampling design is retained.
- Independent-first annotation, conservative missingness handling, preserved disagreements, and separate evidence/aggregate labels are required.
- Feasibility reporting is distinct from predictive-performance evaluation.

### Proposed but not frozen

- Final candidate-frame selection and protocol version.
- Canonical frame export and sample manifest.
- Annotation guideline v1.0 and hash.
- Real role assignments and blinding configuration.
- Independent annotation subset and no-evidence control.
- Final benchmark splits, matching rules, denominators, baseline configurations, and sample-size/power rationale.

### External approval or determination required

- PF-03/PF-05: source-content rights, license scope, platform terms, acquisition, storage, annotation, quotation, retention, and publication.
- PF-06: privacy, security, approved storage, access, retention/deletion, incident response, and release controls.
- PF-07: ethics/IRB, exemption, or other institutional determination.
- Open-access publication route and its licensing, fee, deposit, and embargo conditions.

### Further implementation/evidence required after permission

- PF-04: selected-repository access, tree/path verification, revision pinning, and capture records.
- PF-09: actual role/account assignments and access separation.
- PF-10: deterministic subset selection from genuine eligible bundles.
- PF-11: genuine calibration and guideline freeze.
- PF-16: final protocol manifest and independent verification.

## Next action and boundary

The project lead should use this memo to make the internal methodology decision record, then submit the existing approval-request package for genuine external determinations. The approval package must not ask faculty to decide routine methodology already adopted here; it should request only any supervisory acknowledgment required by institutional process and retain the ethics, rights, privacy/security, and data-governance requests.

No data collection, source-content retrieval, screening, sample selection, annotation, or pilot execution occurred for this memo.
