# DriftWatch Feasibility Pilot Runbook

**State:** Procedural instructions only. M0 working defaults were approved by the project lead on 2026-10-17. **Pilot execution status: NOT STARTED.**

This runbook must be used with the [pilot execution plan](PILOT_EXECUTION_PLAN.md), [feasibility protocol](FEASIBILITY_PILOT.md), [annotation guidelines](ANNOTATION_GUIDELINES.md), [preflight checklist](PILOT_PREFLIGHT_CHECKLIST.md), and canonical [Pilot Data Dictionary](PILOT_DATA_DICTIONARY.md). The dictionary is authoritative for CSV fields, blanks, identifiers, and allowed values. Do not treat this runbook as authority to begin work before preflight is complete. Do not download candidate repositories, call repository APIs, search GitHub, or collect data as part of preparing these materials.

## Manual sequence

### 1. Complete preflight

Complete each applicable row of [PILOT_PREFLIGHT_CHECKLIST.md](PILOT_PREFLIGHT_CHECKLIST.md), with who/when/evidence/status. Confirm the external-LLM default is disabled. Resolve source terms, access, privacy/security, retention, and applicable ethics issues before collection. Do not mark a check `PASS` without evidence.

The [execution plan](PILOT_EXECUTION_PLAN.md) contains the exact GitHub fallback queries, SHA-256-ranked sampling algorithm, provenance requirements, proposed data-handling controls, and manifest procedure. Procedures written here are not external clearance. Candidate-frame selection, data acquisition, and annotation remain blocked until each applicable unresolved preflight item is resolved and recorded.

### 2. Freeze protocol and candidate frame

Follow the project-lead-approved M0 defaults and current execution-plan draft; use only a final frozen version after the unresolved preflight gates are cleared. Keep random seed `20261017`. Record the final protocol version/hash before the first screening action using the manifest procedure in the [execution plan](PILOT_EXECUTION_PLAN.md). Preferred candidate discovery remains ADRMiner only after its exact version, provenance, access, and terms are verified. If unusable, the project lead must authorize the fallback; execute only the exact reproducible GitHub code-search queries specified in the plan. Preserve source/query/date, every completed response page and its hash, the candidate frame and frame hash, eligibility/exclusion reasons, deterministic ranked order, repository revisions, and deviations. Do not mix frames invisibly or inspect evidence outcomes during selection.

### 3. Select repositories and ADRs reproducibly

Target approximately 40 ADRs from approximately 10 public GitHub repositories; aim for at least 8 repositories and roughly 4 ADRs per repository where available. Seek broad ecosystem diversity only where the frame supports it; avoid artificial quotas. Preserve candidate, sampled, unsampled, excluded, duplicate/fork, and shortfall records.

Enumerate eligible ADRs before searching later evidence. Select roughly four per repository reproducibly, with older/middle/newer date bands where feasible. If a selected repository has fewer than four eligible ADRs, use the next repository in the pre-generated deterministic ranked order, preferably in the same broad stratum when feasible. Do not choose ADRs because they appear successful, superseded, or likely to support/contradict a claim.

Record a pinned snapshot commit SHA, tree SHA where available, and UTC capture time for each repository. Apply the six-month opportunity window between operational cutoff and snapshot for primary cases where feasible; document exceptions, not silent exclusions. Follow the plan's source-specific provenance rules for edits, deletions, inaccessible records, shallow history, and ambiguous chronology; preserve these as retrieval/temporal uncertainty rather than replacing or silently dropping them.

### 4. Screen explicit assumptions first

Use the ADR text from its first introducing revision or closest reconstructable initial version. Identify and quote `EXPLICIT` assumptions for the primary funnel. Record `INFERRED` assumptions separately as exploratory secondary cases; do not pool them with explicit assumptions. Record atomicity as `ATOMIC`, `COMPOUND`, or `AMBIGUOUS`. Preserve original spans and any atomic normalization. Goals, preferences, requirements, and decisions are not assumptions solely because they are declarative.

### 5. Evaluate checkability before evidence search

For each identified assumption, decide checkability before looking for later artifacts, using `CHECKABLE`, `NOT_CHECKABLE`, or `UNCERTAIN`. A checkable assumption must be atomic and sufficiently scoped, have an observable implication, and have a plausible source within the declared repository/time window. Record not-checkable and ambiguous reasons; do not infer checkability from subsequently finding evidence.

### 6. Search and record evidence outcomes and temporal uncertainty

Search only the predeclared artifact classes within the frozen snapshot and temporal scope. Distinguish actual decision-adoption time from the first ADR-introducing commit. When adoption time is not directly supported, record the first-commit cutoff as the ADR-record-time proxy and mark `PROXY_RELATIVE`; do not claim the evidence necessarily postdates actual adoption.

Record source-specific event/creation/update, author/committer, retrieval, and snapshot timestamps. Never use retrieval time as event time. Preserve source revision, locator, relevant span, and search scope. Keep these outcomes separate:

- completed search with candidates: `COMPLETED_WITH_RESULTS`;
- completed search with no candidate: `NO_EVIDENCE_FOUND`;
- incomplete search: `PARTIAL`;
- failed search or retrieval: `RETRIEVAL_FAILED`;
- not run: `NOT_ATTEMPTED`;
- candidate artifact relation: exactly one guideline label as appropriate—`SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, or `INSUFFICIENT`.

No evidence, failed retrieval, or temporal uncertainty is not contradiction. Keep conflicting evidence visible. `CONTRADICTS` requires credible, direct, scoped, temporally eligible evidence; aggregate status is not a mechanical label count.

Record artifact temporal eligibility as `ELIGIBLE`, `INELIGIBLE`, or `TEMPORALLY_UNCERTAIN`. Record decision cutoff separately: use `EVIDENCED_ADOPTION_TIME` when actual adoption is supported; otherwise use `ADR_RECORD_TIME_PROXY` for the first-introducing-commit proxy and mark proxy-relative; use `UNKNOWN` when neither cutoff can be established. Do not use retrieval time as event time.

### 7. Select and conduct independent annotation

Before inspecting labels or model predictions, reproducibly select at least 20 assumption-level evidence bundles spanning repositories, or all eligible bundles if fewer. A separate completed-no-evidence control may include up to five cases where available; report it separately and do not count it as evidence-bearing in the primary funnel.

At least two annotators independently assess the frozen guideline version. Preserve each initial annotation, disagreement, rationale, and adjudication separately. The designated adjudicator records the outcome and any guideline change. Report raw agreement, label prevalence, per-label confusion, and suitable chance-corrected measures descriptively; pilot agreement is not definitive validation. Do not invent a universal pass threshold.

Use the calibration and guideline versioning procedure in [ANNOTATION_GUIDELINES.md](ANNOTATION_GUIDELINES.md). The four operational roles are project lead/data custodian, annotator A, annotator B, and adjudicator; actual people and account permissions must be assigned and recorded before access. No names or unapproved identity information go into CSVs. Annotators must not see each other's initial labels; the adjudicator receives both only after independent records are locked. Calibration cases are genuine pilot cases, are not additional sample units, and are excluded from agreement estimates after their discussion.

Each annotator's original evidence-pair judgment is a separate row in `evidence_annotation_template.csv`; its `relation_label` is restricted to `SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, or `INSUFFICIENT`. Record aggregate statuses `SUPPORTED`, `CONTRADICTED`, or `UNCERTAIN` separately in `assumption_assessment_template.csv`, with an independent row per annotator. Track comparison, agreement, adjudication, and unresolved disagreements in `adjudication_template.csv`; never overwrite independent rows. Its workflow states and join requirements are defined in the [Pilot Data Dictionary](PILOT_DATA_DICTIONARY.md).

### 8. Calculate and report the complete funnel

Use the defined sequence:

1. repositories screened;
2. ADRs screened;
3. ADRs with identifiable assumptions;
4. checkable assumptions;
5. cases with later evidence;
6. independently annotatable cases.

Report numerators, denominators, rates, absolute counts, exclusions/missingness, and repository-level distributions. Keep explicit and inferred categories separate. Keep the independent no-evidence control separate from stage-five evidence-bearing cases. Include timestamp uncertainty, access outcomes, source coverage, and deviations. Do not present the sample as representative of all ADRs.

### 9. Apply the predeclared feasibility rule

Use the project-lead-approved rule in [M0_DECISION_RECORD.md](../planning/M0_DECISION_RECORD.md) and [FEASIBILITY_PILOT.md](FEASIBILITY_PILOT.md):

- The 30% identifiable-assumption, 50% checkability, and 50% later-evidence percentages are contextual indicators only.
- Consider absolute funnel counts, repository representation, annotation workability, reproducible access, acceptable data handling, unresolved ambiguity, and whether literature supports a bounded question.
- Proceed to full benchmark design only if there are at least 10 independently annotatable cases across at least 5 repositories and the other joint conditions are met.
- If initial results are genuinely inconclusive under the defined criteria, at most one expansion of approximately 20 ADRs is permitted using the pre-generated unsampled ordering.
- Clear insufficiency, irreducible ambiguity, access failure, or unresolved data-handling blockers mean revise scope or stop; do not expand repeatedly.

The 10-case/5-repository threshold is a practical feasibility gate, not statistical-power justification, representativeness, reliability validation, performance evidence, or permission for full implementation. A full benchmark requires a separate sample-size/power design.

### 10. Record deviations and the project lead's decision

Record protocol deviations, their dates, reasons, affected cases, and separate pre-/post-amendment results. Do not change thresholds after screening begins without a dated protocol amendment. Prepare a pilot report and a decision-log entry recommending `PROCEED_TO_BENCHMARK_DESIGN`, `EXPAND_ONCE`, `REVISE_SCOPE`, or `STOP`; the project lead records the decision and rationale. A proceed decision opens benchmark design only, not full application implementation.

## Output handling

The CSV files in [`data/pilot/templates/`](../../data/pilot/templates/) are blank schemas. Do not place real records in them until preflight is complete and pilot execution has been expressly initiated. Follow the [Pilot Data Dictionary](PILOT_DATA_DICTIONARY.md) for all controlled values and record links.

## Proposed data handling (pending approval)

Use only an institution-approved encrypted local or restricted institutional location, with four named accounts, MFA, least-privilege role access, and access logging. Do not place research content in a public repository, personal cloud, unapproved sync folder, hosted notebook, or external LLM. Store the minimum content required for annotation; pseudonymize annotators and omit unrelated contributor profile data. Do not copy credentials or secrets. If sensitive content is encountered, stop handling that artifact and follow an approved incident procedure.

Proposed retention: securely delete local clones, raw API bodies, and working source extracts within 30 days after the adjudicated pilot report/decision, whichever occurs first, unless the institution requires a different approved schedule or a documented audit need. Retain only minimal approved metadata, source locators/revision identifiers, hashes, annotations, and decision records under the applicable institutional schedule. Do not publish raw ADRMiner data, repository snapshots, full source artifacts, or substantial source quotations. Release only aggregate results and individually cleared minimal quotations/locators; where rights are unclear, omit the text. These are safeguards proposed for review, not legal, platform, privacy, or ethics clearance. Resolve the [external decisions in the preflight checklist](PILOT_PREFLIGHT_CHECKLIST.md#external-decisions-required-before-collection) before acquiring repository content.
