# ADR Feasibility Pilot

**Document state:** Project-lead-approved working pilot protocol (2026-10-17). Screening has not begun.

The canonical [Pilot Data Dictionary](PILOT_DATA_DICTIONARY.md) defines the pilot CSV schema, controlled values, and blank/identifier semantics.

## Evidence and status

- **Confirmed:** No repositories, ADRs, annotations, or pilot outcomes have been collected in the workspace.
- **Approved working defaults:** Sampling, explicit-primary scope, temporal cutoff policy, labels, double annotation, one-expansion limit, and feasibility rules are recorded in [M0_DECISION_RECORD.md](../planning/M0_DECISION_RECORD.md) and operationalized in [PILOT_EXECUTION_PLAN.md](PILOT_EXECUTION_PLAN.md).
- **Pending before execution:** Complete pre-flight documentation and confirm the actual candidate frame/artifact terms, source rights, privacy/security, retention/access controls, annotator assignments, and any applicable ethics requirements. This document does not claim these data-handling checks are complete.
- **Implemented / verified / evaluated:** The pilot is not implemented as software; screening has not started and no pilot outcomes have been evaluated.

This pilot is a feasibility gate only. A favorable result may support a separate decision to design a full benchmark; it does not authorize full benchmark construction, application implementation, external LLM processing, or a performance evaluation.

## Purpose and estimand

Estimate whether a diverse, documented sample of public repositories yields enough independently annotatable cases to justify designing a larger benchmark. This is an exploratory feasibility exercise, not a representative prevalence study and not an evaluation of DriftWatch performance. Passing this gate does not approve full application implementation.

The funnel must retain its order and denominators:

**repositories screened → ADRs screened → ADRs with identifiable assumptions → checkable assumptions → cases with later evidence → independently annotatable cases**

The primary funnel counts explicit assumptions; record an equivalent inferred-assumption funnel separately as a secondary analysis. Report counts and transition rates at each stage, plus exclusions and missingness. Also report repository-level distributions so one repository cannot conceal poor cross-repository feasibility.

## Repository selection frame (approved working default)

- Public GitHub repositories with version history and a discoverable ADR location or ADR-like records.
- Target approximately 10 repositories and seek diversity in languages/ecosystems, project sizes, and ADR conventions; aim for at least 8 repositories, subject to frame availability. Record observed diversity rather than implying population representativeness.
- Preferred discovery frame is the ADRMiner corpus/artifact, subject to verifying exact version, accessibility, source provenance, and applicable terms before use. If unusable, use reproducible GitHub search with predeclared ADR patterns; do not invisibly mix frames. See [PILOT_EXECUTION_PLAN.md](PILOT_EXECUTION_PLAN.md).
- Build and retain a reproducible candidate frame, including exact source/query and date, eligibility criteria, complete candidate list, selection procedure and random seed `20261017`, selected and unselected repositories, and reasons for exclusions/deviations.
- Select repositories from the eligible frame reproducibly; where frame metadata supports it, seek broad ecosystem diversity without artificial quotas. Record snapshot SHA and UTC capture time.
- Pin and record the repository revision/snapshot used for ADR screening and evidence retrieval. Repository HEAD is not a stable reference unless its commit hash and snapshot time are recorded.
- Avoid selecting only celebrated, successful, abandoned, or superseded decisions. If sampling deliberately includes such strata, define them in advance, track proportions, report stratum-level funnel rates, and avoid treating the sample as prevalence evidence.
- Apply criteria without looking at whether a decision later appears vindicated.
- Exclude private/inaccessible repositories for the initial pilot unless explicit authorization, data-protection, and ethics review support their use.

## Sampling and screening rules (approved working defaults)

### Stage 1: initial exploratory screening

Begin with an approximately **40-ADR exploratory screening sample from approximately 10 public GitHub repositories**, aiming for at least 8 repositories and roughly 4 ADRs per repository where available. These are feasibility targets, not claims about available data or representativeness. Use random seed `20261017`; preserve the full candidate frame/export hash, eligibility and duplicate decisions, randomized repository order, selected/unsampled repositories and ADRs, date-band selections where feasible, revisions, and deviations. Record shortfalls rather than silently substituting a different population.

Enumerate eligible ADRs before examining later evidence. Select roughly four per repository; where possible, stratify by older/middle/newer date bands, then sample reproducibly within bands. If a selected repository has fewer than four eligible ADRs, take the next repository from the pre-generated randomized order, preferably within the same broad ecosystem stratum when feasible, until the target is met or the frame is exhausted. Do not hand-pick by ADR quality or apparent outcome. For primary sampled ADRs, require at least six months between operational cutoff and frozen snapshot where feasible; flag exceptions and do not silently exclude or substitute.

Use two screeners independently for a calibration subset; resolve unclear criteria before completing the initial screening pass. Do not infer project success or decision correctness from the eventual evidence.

### Stage 2: conditional expansion

Permit at most **one expansion of approximately 20 additional ADRs** only when Stage 1 is genuinely inconclusive under the approved rule. Approved indicators for considering this single expansion include 5–9 independently annotatable cases across at least 3 repositories; 10 or more cases but inadequate repository breadth when the frame contains suitable underrepresented candidates; or a documented correctable frame/availability shortfall. Use the same frame and eligibility rules and the pre-generated randomized unsampled order; record the reason, selection list/order, and question the tranche resolves. Do not select by support/contradiction outcomes. Fewer than five cases across fewer than three repositories after Stage 1, irreducible ambiguity, irreproducible access, or unresolved data-rights/security/privacy blockers trigger revise/stop, not expansion. No second expansion is permitted.

Keep stage-specific counts and report the combined funnel with stage labels. If the protocol, frame, or criteria change, record a dated amendment and report results before and after the change separately. Do not change thresholds after screening begins without documenting a protocol amendment.

### Three distinct samples

1. **Initial/expanded screening sample:** ADRs used to estimate the feasibility funnel. Stage 1 targets approximately 40; Stage 2 is conditional.
2. **Independent annotation sample:** Before inspecting labels or model outputs, reproducibly select at least 20 assumption-level evidence bundles (all eligible bundles if fewer than 20) across repositories for at least two independent annotators. Include distinct evidence situations where available. A separate completed no-evidence control may target up to five cases; report it separately and do not count it as evidence-bearing in the primary funnel.
3. **Eventual full benchmark:** A later, separately designed collection with sample size, repository coverage, splits, annotation resources, and power justified after the pilot and literature audit. The screening sample and annotation subset are not automatically the benchmark or its test set.

Do not treat the screening sample, independent annotation subset, and eventual full benchmark as interchangeable. The approximately 40-ADR sample is a feasibility screen, not a statistically powered evaluation sample.

## Screening procedure

1. Register the protocol version, candidate-repository source, dates, and any approved deviations.
2. Screen repository eligibility; record discovery method and exclusion reason.
3. Enumerate ADR candidates using documented path, filename, front-matter, or repository-convention rules; record revision and snapshot.
4. Screen ADR identity and decision linkage. Do not require a standard template if an ADR-like record is clearly identifiable; record confidence and basis.
5. Identify explicit assumption passages as the primary category. Record inferred assumptions separately as a secondary category, requiring a direct rationale/context citation and annotator rationale; do not silently combine their counts or conclusions with the primary category.
6. Split compound statements into atomic propositions only when meaning can be preserved. Record original passage and transformation.
7. Assess checkability before searching for later evidence, using the rules in [ANNOTATION_GUIDELINES.md](ANNOTATION_GUIDELINES.md). This limits outcome-informed selection.
8. For checkable assumptions, search predeclared artifact classes after the decision cutoff (commits, PRs, issues, code/configuration, docs; only sources actually accessible in the pilot). Record search scope, queries/paths, time window, and failures.
9. Select cases for independent annotation by a prespecified rule, not by apparent agreement or convenient outcome. Annotators receive evidence and context without a system prediction where practicable.
10. Adjudicate and classify independent annotatability. Preserve original judgments and reasons; do not erase disagreement.

For the funnel, an **annotatable case** is an explicit assumption with its ADR context, declared cutoff, and retrieved later-evidence bundle that two annotators can independently judge under the protocol. Report inferred-assumption cases separately. Report the primary funnel using cases with later evidence at stage five. Also report a separately prespecified sample of completed no-evidence searches to test conservative `UNCERTAIN` handling; do not mix that side sample into the primary stage-five denominator. At least two annotators independently label a prespecified subset selected to cover multiple repositories and evidence situations; this pilot agreement assesses workability, not definitive validation.

## Decision time and evidence window

Distinguish **actual decision-adoption time** from the **first committed revision introducing the ADR**. Use evidenced adoption time only when its source and precision are recorded. When adoption time cannot be established, use the first ADR-introducing commit as the default operational cutoff and label it **ADR-record time (proxy for decision time)**. Do not claim that evidence necessarily postdates actual adoption when only this proxy is available.

Record the ADR-introducing commit hash and its author/committer timestamps separately; preserve artifact-specific event/creation/update, author/committer, retrieval, and snapshot times. A retrospective ADR edit is not evidence that the underlying event occurred after adoption. Apply the source-specific event-time rules and frozen snapshot procedure in [PILOT_EXECUTION_PLAN.md](PILOT_EXECUTION_PLAN.md); record the observation end and any incomplete history before searching. Flag ambiguous chronology; do not infer event order from retrieval time.

Sensitivity analysis is required in the pilot report: (1) report the funnel and status evidence for cases with evidenced adoption time separately from proxy/unknown-time cases; (2) where dates permit, repeat key counts/status summaries under an alternative plausible cutoff or after excluding temporally ambiguous artifacts; and (3) report how many cases and conclusions change. Treat this as descriptive robustness analysis, not proof of actual post-adoption timing. Interpret all proxy-based results as relative to ADR-record time, and state that evidence could predate the actual decision.

## Data handling and external model boundary

Public visibility does not by itself establish reuse rights or remove privacy obligations. Before collection, document repository/artifact licensing and terms, permitted retention and deletion, access controls, and any applicable ethics review. **Default: do not send collected repository text to external LLM services.** Any exception requires prior review of data rights, provider terms and retention, privacy/security, and prompt-injection risks, followed by explicit project-lead approval. These checks have not been completed.

## Checkable assumption rule

An assumption is checkable when it is an atomic, scoped proposition with a discernible observable implication and a feasible evidence source in the declared repository/time window. A checkable claim can still yield no evidence. “Checkable” does not mean conclusively answerable. Mark uncheckable or ambiguous with a reason, rather than forcing a status.

Examples of potential criteria: explicit subject/system, predicate or expected condition, scope/time horizon, and a plausible repository-observable trace. Exact threshold and edge-case examples require calibration.

## Exclusion and missingness codes

Use multiple codes as needed: repository not ADR-eligible; no accessible ADR; duplicate ADR; non-decision document; no identifiable assumption; assumption inseparable/ambiguous; not repository-observable; no plausible evidence source; decision time/cutoff indeterminate; evidence access denied; retrieval/query failure; no artifact found after documented search; source removed/unavailable; ethics/license/privacy concern; insufficient independent annotator context; other (with explanation).

“No artifact found” and “retrieval failed” are not equivalent. Neither means contradiction. Do not exclude all no-evidence cases; retain them in the funnel and describe how they affect annotatability/status.

## Required data fields

- Repository stable URL/ID, snapshot/revision, ecosystem, selection frame/stratum, selection date, eligibility and exclusion.
- ADR stable path/ID, source revision, first-seen and last-modified times, decision-time estimate and basis, ADR eligibility.
- Decision and assumption IDs; original text/span; explicit/inferred status; atomicity notes; checkability result and reason.
- Search window, artifact classes queried, query/paths/tool/version, search/retrieval time, access outcome.
- Evidence artifact IDs, source type, URL/path, revision, event/author/committer/retrieval times, relevant span, snapshot/hash where allowed.
- Evidence relation labels, annotator IDs or pseudonyms, guideline version, rationale, confidence/uncertainty, disagreement, adjudication.
- Independent annotatability decision and reason; all funnel transition denominators and deviations.

## Outcome statistics

Report the full count funnel and conditional transition rate with denominators:

1. repositories eligible / screened;
2. ADR candidates screened per eligible repository;
3. ADRs with at least one identifiable assumption / eligible ADRs screened;
4. checkable assumptions / identifiable assumptions;
5. assumptions with at least one retrieved later candidate evidence item / checkable assumptions;
6. cases independently annotatable / cases reaching the preceding stage.

Also report assumption-level and repository-level counts, source-type coverage, unknown dates, access failures, no-evidence cases, exclusions by reason, sampling strata, and a flow diagram. Define how multiple assumptions per ADR are counted. Do not report a single pooled rate without repository clustering/context. Any interval or estimate must be labeled exploratory and interpreted relative to the sampling frame.

## Approved working feasibility decision rule (project lead, 2026-10-17)

The percentages below are **provisional contextual indicators**, not standalone pass criteria, universal standards, or population estimates. They are approved working defaults, not institutionally validated thresholds. Decisions jointly consider percentage indicators, absolute counts at every funnel stage, represented repositories, annotation feasibility, reproducible access, acceptable data handling, literature scope, and unresolved ambiguities.

| Criterion / indicator | Provisional suggestion | Interpretation |
|---|---|---|
| Coverage | Target approximately 10 repositories, aiming for at least 8, with roughly 4 ADRs each and approximately 40 ADRs total; document shortfalls and frame limitations. | Assess both the absolute number/distribution of cases and whether a few repositories dominate; this is not a representative sample. |
| Identifiable assumptions | At least 30% of eligible screened ADRs yield one or more identifiable assumptions. | A low rate may require narrowing ADR types or changing the task. |
| Checkability | At least 50% of identifiable assumptions are judged checkable. | A low rate may mean the proposed benchmark target is too broad or subjective. |
| Later evidence | At least 50% of checkable assumptions yield one or more retrieved post-cutoff candidate artifacts. | This measures retrieval opportunity, not support or contradiction. |
| Proceed to full benchmark design | At least 10 independently annotatable cases across at least 5 repositories; annotation workable; evidence access reproducible; data handling acceptable; and literature supports a bounded research question. | Practical project gate only. It is not statistical power, final benchmark size, reliability validation, performance evidence, or implementation authorization. |
| Annotation and ambiguity | At least two independent annotators assess a prespecified, repository-diverse subset of at least 20 assumption-level evidence bundles (all eligible bundles if fewer); include a separate no-evidence control of up to five cases where available. Preserve disagreements and adjudication. | Pilot agreement tests whether the process is workable; it is not definitive validation. Pervasive unresolved ambiguity may require scope revision or no-go even if the numeric case threshold is met. |
| Data access / governance | Sources are reproducibly accessible and collection/storage are acceptable under the applicable legal, privacy, licensing, security, and ethics requirements. | Any material unresolved rights, privacy, or access barrier blocks proceeding regardless of funnel percentages; M0 approval does not mean checks are complete. |

**Joint decision:** Recommend proceeding to full benchmark design when the practical 10-case/across-5-repository threshold is met, annotations are workable, data access is acceptable, and no material unresolved ambiguity undermines the task. This permits benchmark design only; it does not authorize full implementation or establish statistical power. If results are genuinely inconclusive under the preregistered joint criteria, permit the single approximately 20-ADR expansion. If absolute counts or repository coverage clearly fall short, annotation is unworkable, or data rights/access are unacceptable, revise scope or stop rather than expand. The percentage indicators inform this judgment but cannot override these other conditions.

These working indicators, the joint decision rule, ambiguity criteria, and expansion procedure were approved by the project lead on 2026-10-17. Before Stage 1, complete the execution-plan pre-flight, including data-handling review; record any material protocol amendment before applying it. Do not change thresholds after screening begins without a dated amendment; retain the original analysis and distinguish amended analyses. Routine project decisions are within the project lead's authority; this does not imply that applicable institutional, legal, or ethics requirements have been satisfied.

**Stage 1 decision:** classify as proceed-to-benchmark-design, revise scope, no-go, or inconclusive under the approved joint rule. None implies a statistically powered benchmark or authorizes full implementation.

**Stage 2 decision:** if and only if Stage 1 is genuinely inconclusive and the approved rule permits it, screen the one additional tranche using the predeclared unsampled candidate ordering. Reassess once; do not expand repeatedly. Clear evidence of inadequate feasibility triggers revision or no-go.

As a practical stop indicator, fewer than five independently annotatable cases across fewer than three repositories after Stage 1, irreducible ambiguity, unreproducible access, or an unresolved data-rights/security/privacy blocker means revise scope or stop rather than expand. Other threshold-edge cases not explicitly covered by the rule require one documented project-lead judgment before any expansion; do not alter thresholds after seeing evidence outcomes.

Pilot feasibility is separate from sample-size justification for the eventual research evaluation. The full benchmark requires a new design, repository-level split plan, and sample-size/power justification informed by pilot yield, clustering, annotation resources, and primary outcomes. Ten annotatable cases across five repositories is only a practical gate to designing that study; it is not sufficient evidence of power, representativeness, reliability, or performance.

## Risks and controls

Selection bias, survivorship/outcome bias, repository clustering, false temporal order, hindsight leakage, inconsistent assumption splitting, artifact access failure, and overinterpreted absence are primary risks. Pre-register selection and cutoff, screen before inspecting outcomes, preserve all funnel rows and negative retrieval results, double-annotate a subset, report per-repository results, and document deviations. See [RISKS_AND_MITIGATIONS.md](../archive/2026-11-03/planning/RISKS_AND_MITIGATIONS.md).
