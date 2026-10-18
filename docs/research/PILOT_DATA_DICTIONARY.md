# DriftWatch Pilot Data Dictionary

**Authority:** Canonical field and controlled-vocabulary definitions for the feasibility-pilot CSV templates. M0 working defaults were approved by the project lead on 2026-10-17. This dictionary prepares the protocol; it does not authorize collection or change the pilot gate.

**Pilot status:** NOT STARTED. All CSV files under `data/pilot/templates/` are header-only.

## 1. Record and identifier conventions

- CSVs are UTF-8 with one header row. A row is a record at the grain described below; repeat shared identifiers to make joins explicit.
- Identifiers (`repository_id`, `adr_id`, `case_id`, `assumption_id`, `search_id`, `evidence_id`, `evidence_bundle_id`, `annotation_id`, `assessment_id`, `annotation_unit_id`, `adjudication_id`) are opaque, stable strings assigned by the study. Do not put names, credentials, or tokens in identifiers.
- `repository_id` is the parent key for repository records. Use it consistently in all files that include it.
- `adr_id` identifies one ADR within a repository; the pair `(repository_id, adr_id)` is unique.
- `assumption_id` identifies one screened assumption; pair it with `(repository_id, adr_id)`. `case_id` identifies the case used in the feasibility funnel and annotation protocol and must map to one assumption. If one assumption is intentionally split into independently assessable propositions, use distinct assumption and case identifiers and preserve each original span.
- `search_id` identifies one search attempt for one assumption/case and cutoff. `evidence_id` identifies one candidate artifact/revision. A search can return zero or many artifacts; an evidence artifact can be cited in multiple bundles.
- `evidence_bundle_id` identifies the frozen set of candidate evidence/search outcomes considered for one assumption assessment. It joins search outcomes, pair annotations, and aggregate assessments. A completed empty search has a search record linked to the bundle but no evidence annotation row.
- `annotation_id` identifies one annotator's original evidence-pair annotation. `assessment_id` identifies one original independent aggregate assessment.
- `annotation_unit_id` identifies the shared annotation unit across annotators: use it for the same assumption-evidence pair in `evidence_annotation_template.csv`, or the same assumption/evidence bundle in `assumption_assessment_template.csv`. Its unit kind is recorded in the adjudication template.
- `adjudication_id` identifies the workflow record for an annotation unit. It links to `annotation_id` values for an `EVIDENCE_PAIR` and to `assessment_id` values for an `ASSUMPTION_ASSESSMENT`.
- Preserve independent rows as immutable source records. Store adjudicated output in a separate adjudication workflow row; never edit an annotator's original row to match adjudication.
- Timestamps use ISO 8601 with timezone, preferably UTC (`Z`). A blank timestamp means that timestamp is unknown, unavailable, or not applicable as defined per field; never substitute retrieval time for event time.
- For ordinary optional text fields, blank means no value was recorded. It must not silently mean “none,” “no evidence,” “not applicable,” or “failed”; use the relevant controlled outcome or explain the limitation in its designated reason/notes field.

## 2. Canonical controlled vocabularies

Use these exact uppercase values in every CSV. Do not introduce synonyms.

### Evidence-pair relation

`SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, `INSUFFICIENT`.

These label a candidate evidence-artifact/assumption pair only. `INSUFFICIENT` means a candidate artifact is potentially relevant but does not resolve the claim; it does not mean that a search returned nothing.

### Aggregate assumption status

`SUPPORTED`, `CONTRADICTED`, `UNCERTAIN`.

These are assessments across the eligible evidence bundle. Do not compute them by simple counts. Preserve conflicting evidence and rationale. `CONTRADICTED` requires sufficient, direct, scoped and temporally eligible evidence; it does not mean the architectural decision was wrong.

### Retrieval outcome

`COMPLETED_WITH_RESULTS`, `NO_EVIDENCE_FOUND`, `PARTIAL`, `RETRIEVAL_FAILED`, `NOT_ATTEMPTED`.

- `COMPLETED_WITH_RESULTS`: search completed within its recorded scope and returned one or more candidate artifacts. This does not assert relevance.
- `NO_EVIDENCE_FOUND`: search completed within its recorded scope and returned no candidate artifacts.
- `PARTIAL`: search began but did not complete its declared scope; document completed and omitted scope.
- `RETRIEVAL_FAILED`: the search/retrieval could not produce a usable result because of an operational or access failure; document cause and scope.
- `NOT_ATTEMPTED`: no search was performed.

An inaccessible or deleted candidate is recorded with `RETRIEVAL_FAILED` when its contents could not be retrieved, or `PARTIAL` when it leaves a broader search incomplete; record the item and reason. `NO_EVIDENCE_FOUND` is never a failed search. No retrieval outcome alone implies `CONTRADICTS`.

### Temporal eligibility

`ELIGIBLE`, `INELIGIBLE`, `TEMPORALLY_UNCERTAIN`.

Apply to an artifact relative to the chosen operational cutoff and frozen repository snapshot. `TEMPORALLY_UNCERTAIN` means available timestamp evidence cannot establish ordering. A temporally uncertain artifact is not eligible evidence for a definitive supported/contradicted status; preserve it for sensitivity analysis.

### Assumption screening

- `explicit_or_inferred`: `EXPLICIT`, `INFERRED`. Explicit is primary; inferred is separately reported secondary.
- `atomicity`: `ATOMIC`, `COMPOUND`, `AMBIGUOUS`.
- `checkability`: `CHECKABLE`, `NOT_CHECKABLE`, `UNCERTAIN`.

Checkability is judged before searching later evidence. `UNCERTAIN` is not interchangeable with `NOT_CHECKABLE`; explain the unresolved scope or observability question.

### Decision cutoff and proxy

- `decision_time_basis`: `EVIDENCED_ADOPTION_TIME`, `ADR_RECORD_TIME_PROXY`, `UNKNOWN`.
- `proxy_relative`: `TRUE`, `FALSE`.
- `cutoff_basis`: `EVIDENCED_ADOPTION_TIME`, `ADR_RECORD_TIME_PROXY`, `UNKNOWN`.
- `temporal_basis` (evidence timestamp basis): `CREATED_TIME`, `UPDATED_TIME`, `SOURCE_EVENT_TIME`, `AUTHOR_TIME`, `COMMITTER_TIME`, `MERGED_TIME`, `UNKNOWN`.

When actual decision-adoption time is supported, record it separately and use `EVIDENCED_ADOPTION_TIME`. When adoption time is unknown, preserve it as blank and use the first ADR-introducing commit time as the operational cutoff with `ADR_RECORD_TIME_PROXY` and `proxy_relative=TRUE`; describe findings only as relative to ADR-record time. This proxy does not prove evidence postdates actual adoption. If neither cutoff can be established, use `UNKNOWN`; temporal eligibility is then `TEMPORALLY_UNCERTAIN`. A proxy value does not change the actual-adoption-time field.

### Retrieval/source and workflow fields

- `source_type` / `artifact_classes`: `COMMIT`, `PULL_REQUEST`, `ISSUE_OR_COMMENT`, `SOURCE_CODE`, `CONFIGURATION`, `DOCUMENTATION`, `TEST`, `OTHER`. `artifact_classes` is a semicolon-separated list of these values.
- `eligibility` (repository frame): `ELIGIBLE`, `INELIGIBLE`, `PENDING_REVIEW`.
- `license_or_terms_review_status`: `NOT_REVIEWED`, `REVIEWED_ALLOWED`, `REVIEWED_RESTRICTED`, `REVIEWED_PROHIBITED`, `UNCLEAR`.
- Boolean selections and flags use `TRUE`, `FALSE`.
- `annotation_unit_type`: `EVIDENCE_PAIR`, `ASSUMPTION_ASSESSMENT`.
- `adjudication_status`: `OUTSIDE_DOUBLE_ANNOTATION`, `AWAITING_COMPARISON`, `AGREED`, `RESOLVED_BY_ADJUDICATION`, `UNRESOLVED`.
  - `OUTSIDE_DOUBLE_ANNOTATION`: unit is not part of the prespecified double-annotation subset; no second independent record or adjudication is implied.
  - `AWAITING_COMPARISON`: double-annotation unit is selected, and independent annotation records exist or are being completed; comparison/resolution is pending.
  - `AGREED`: both independent records are available and agree on the assessed label/status.
  - `RESOLVED_BY_ADJUDICATION`: independent records differ and an adjudicator records a resolved output and rationale.
  - `UNRESOLVED`: disagreement remains after review; no resolved label/status is recorded.

`adjudication_status` describes workflow only, never an evidence relation or aggregate status.

### Other categorical values

- `discovery_source`: `ADRMiner`, `GITHUB_SEARCH`, `OTHER_DOCUMENTED`. No unrecorded source mixing.
- `selection_method`: `SEEDED_RANDOM`, `DATE_BAND_STRATIFIED_RANDOM`, `PREGENERATED_ORDER_FALLBACK`, `NOT_SELECTED`.
- `funnel stage`: `REPOSITORIES_SCREENED`, `ADRS_SCREENED`, `ADRS_WITH_IDENTIFIABLE_ASSUMPTIONS`, `CHECKABLE_ASSUMPTIONS`, `CASES_WITH_LATER_EVIDENCE`, `INDEPENDENTLY_ANNOTATABLE_CASES`.
- `assumption_category` in funnel: `EXPLICIT`, `INFERRED`, `NOT_APPLICABLE`.
- Fields not enumerated as controlled above (including ecosystem, stratum, notes, reason, query, stage-independent source descriptions) are free text. Use a consistent study-specific spelling and document any coding scheme before collection.

## 3. CSV field definitions

“Blank allowed” states what a blank means; where blank is not allowed, record an explicit controlled value such as `UNKNOWN`, `NOT_ATTEMPTED`, or `NOT_APPLICABLE` where defined.

### `repository_frame_template.csv`

**Grain:** One discovered candidate repository, including eligible, excluded, and unsampled frame candidates.

| Column | Type and meaning | Blank allowed; exact meaning |
|---|---|---|
| `repository_id` | Stable string identifier; primary key. | No. |
| `canonical_url` | URL identifying the canonical repository. | No; if unavailable, do not create a candidate row until identified. |
| `discovery_source` | Controlled source: `ADRMiner`, `GITHUB_SEARCH`, `OTHER_DOCUMENTED`. | No. |
| `discovery_query` | Exact query, pattern, or artifact/frame identifier used. | Yes; no query applies to the cited frame source. |
| `discovery_date` | ISO date when candidate was discovered. | No. |
| `eligibility` | Repository eligibility state: `ELIGIBLE`, `INELIGIBLE`, `PENDING_REVIEW`. | No. |
| `ecosystem` | Free-text ecosystem/language descriptor, if known. | Yes; not recorded/unknown. |
| `repository_size_or_activity_stratum` | Free-text predeclared size/activity stratum or measurement description. | Yes; unavailable/not assigned. |
| `license_or_terms_review_status` | Controlled review state defined above. | No; use `NOT_REVIEWED` until assessed. |
| `exclusion_reason` | Free-text reason for an ineligible or excluded candidate. | Yes; no exclusion applies. |
| `notes` | Other provenance/duplicate/fork/access notes. | Yes; no additional notes. |

### `adr_sampling_template.csv`

**Grain:** One ADR candidate within a repository, selected or not selected for screening.

| Column | Type and meaning | Blank allowed; exact meaning |
|---|---|---|
| `repository_id` | Parent repository identifier. | No. |
| `adr_id` | Stable ADR identifier unique within repository. | No. |
| `adr_path` | Repository-relative ADR path. | No. |
| `adr_revision` | Revision/SHA at which the ADR text screened was obtained. | No; if unavailable, use a documented immutable locator in the value. |
| `snapshot_commit` | Frozen repository snapshot SHA used for observation. | No. |
| `first_introducing_commit` | SHA of the first commit introducing this ADR. | Yes; history unavailable, explain in `exclusion_reason`. |
| `first_introducing_commit_time` | Timestamp for that first-introducing commit. | Yes; unavailable/ambiguous, explain. |
| `decision_adoption_time` | Directly evidenced actual adoption time. | Yes; actual time not established; do not copy the proxy here. |
| `decision_adoption_time_evidence` | Stable locator/span identifying the source that supports the actual adoption timestamp. | Yes only when adoption time is unknown or a proxy is used; required when `decision_time_basis=EVIDENCED_ADOPTION_TIME`. |
| `decision_time_basis` | `EVIDENCED_ADOPTION_TIME`, `ADR_RECORD_TIME_PROXY`, or `UNKNOWN`. | No. |
| `proxy_relative` | `TRUE` when using the first ADR-introducing commit as proxy; otherwise `FALSE`. | No. |
| `selected_for_screening` | `TRUE` or `FALSE`. | No. |
| `selection_seed` | Random seed used, normally `20261017`. | Yes; not applicable to an unselected frame record, while `selection_method` states `NOT_SELECTED`. |
| `selection_method` | Controlled selection method defined above. | No. |
| `exclusion_reason` | Reason not eligible/selected or for a temporal-window exception. | Yes; no exclusion/exception. |

### `assumption_screening_template.csv`

**Grain:** One candidate assumption screened from an ADR.

| Column | Type and meaning | Blank allowed; exact meaning |
|---|---|---|
| `case_id` | Stable case identifier for funnel/assessment joins. | No. |
| `repository_id` | Parent repository. | No. |
| `adr_id` | Parent ADR, unique with repository ID. | No. |
| `assumption_id` | Stable assumption identifier. | No. |
| `original_adr_span` | Verbatim source span or lawful stable locator. | No; if text cannot be retained, provide a permitted locator/hash. |
| `normalized_assumption` | Atomic normalized proposition, without replacing the original span. | No. |
| `explicit_or_inferred` | `EXPLICIT` or `INFERRED`. | No. |
| `atomicity` | `ATOMIC`, `COMPOUND`, or `AMBIGUOUS`. | No. |
| `checkability` | `CHECKABLE`, `NOT_CHECKABLE`, or `UNCERTAIN`, judged before evidence search. | No. |
| `observable_implication` | Observable implication or reason no implication can be specified. | Yes; not identifiable, with reason in `screening_reason`. |
| `plausible_evidence_source` | Free-text declared repository artifact/source class expected to bear on the claim. | Yes; none plausible/unknown, explain. |
| `screening_reason` | Free-text rationale, ambiguity, or exclusion detail. | Yes; no additional explanation required. |
| `reviewer_id` | Pseudonymous screener/reviewer identifier. | No. |
| `guideline_version` | Frozen guideline version used. | No. |

### `evidence_search_outcome_template.csv`

**Grain:** One search attempt for one case/assumption, cutoff, snapshot, and declared scope.

| Column | Type and meaning | Blank allowed; exact meaning |
|---|---|---|
| `search_id` | Stable search-attempt identifier. | No. |
| `case_id` | Case searched. | No. |
| `assumption_id` | Assumption searched; must match the case. | No. |
| `evidence_bundle_id` | Bundle whose evidence-search outcomes and results are being assembled. | No; completed no-result searches must also link to a bundle. |
| `cutoff_time` | Operational cutoff timestamp used for temporal filtering. | Yes only when unavailable; use `cutoff_basis=UNKNOWN` and explain. |
| `cutoff_basis` | `EVIDENCED_ADOPTION_TIME`, `ADR_RECORD_TIME_PROXY`, or `UNKNOWN`. | No. |
| `snapshot_sha` | Frozen repository snapshot SHA. | No. |
| `artifact_classes` | Semicolon-separated source-type values from the canonical source vocabulary. | No; use `OTHER` plus explanation if necessary. |
| `search_query_or_path` | Query, filters, or paths defining search scope. | No. |
| `tool_version` | Search tool/version or `MANUAL` for manual search. | No. |
| `search_started_utc` | Search start timestamp. | Yes; search not attempted, record `NOT_ATTEMPTED`. |
| `search_completed_utc` | Search completion timestamp. | Yes; search incomplete/failed/not attempted. |
| `retrieval_outcome` | One of the five canonical retrieval outcomes. | No. |
| `returned_count` | Nonnegative integer count of candidate artifacts returned. | Yes only if not measurable; explain in failure/missingness reason. |
| `failure_or_exclusion_reason` | Cause of failure, partial scope, access issue, or relevant exclusion. | Yes; no failure/exclusion. |

### `evidence_provenance_template.csv`

**Grain:** One candidate evidence artifact at a specific revision/version.

| Column | Type and meaning | Blank allowed; exact meaning |
|---|---|---|
| `evidence_id` | Stable candidate-artifact identifier. | No. |
| `search_id` | Search attempt that returned/referenced it. | No. |
| `source_type` | Canonical artifact type. | No. |
| `source_id` | Stable upstream ID, commit SHA, issue/PR number, or equivalent. | Yes; source has no stable native ID, use locator. |
| `url_or_path` | Stable URL or repository-relative path. | No. |
| `revision_sha` | Immutable source revision where available. | Yes; source is not revision-addressable or no revision could be retrieved. |
| `created_time` | Source creation timestamp. | Yes; not exposed/known. |
| `updated_time` | Source update timestamp. | Yes; not exposed/known/not applicable. |
| `event_time` | Best-supported time of the event represented by evidence, with basis documented. | Yes; unknown/ambiguous; temporal eligibility must reflect this unless another suitable source-specific timestamp establishes ordering. |
| `author_time` | Commit author time where applicable. | Yes; unavailable/not a commit. |
| `committer_time` | Commit committer time where applicable; primary commit event proxy per protocol. | Yes; unavailable/not a commit. |
| `merged_time` | Pull-request merge time where applicable. | Yes; unavailable/not a merged PR. |
| `retrieved_time` | Time this artifact was retrieved/inspected. | Yes if inaccessible/not retrieved or the time is unavailable; do not substitute for event time. |
| `relevant_span` | Verbatim relevant span or permitted stable locator/hash. | Yes; no relevant text available, explain. |
| `temporal_basis` | Basis for `event_time`: `CREATED_TIME`, `UPDATED_TIME`, `SOURCE_EVENT_TIME`, `AUTHOR_TIME`, `COMMITTER_TIME`, `MERGED_TIME`, or `UNKNOWN`. | No; use `UNKNOWN` if basis cannot be established. |
| `version_uncertainty` | Free-text version/history/time limitation. | Yes; no known limitation. |

### `evidence_annotation_template.csv`

**Grain:** One annotator's original relation judgment for one candidate evidence item against one assumption.

| Column | Type and meaning | Blank allowed; exact meaning |
|---|---|---|
| `annotation_id` | Unique ID for this immutable annotator record. | No. |
| `annotation_unit_id` | Shared unit ID linking independent judgments of the same pair. | No. |
| `case_id` | Parent case. | No. |
| `assumption_id` | Assumption assessed. | No. |
| `evidence_id` | Candidate evidence item; joins provenance. | No; no-result searches do not create pair annotations. |
| `search_id` | Search attempt associated with the candidate. | No. |
| `evidence_bundle_id` | Frozen bundle that includes this evidence item. | No. |
| `temporal_eligibility` | Canonical three-state temporal eligibility. | No. |
| `relevant_source_span` | Relevant passage or permitted locator/hash specific to this assumption-evidence pair. Artifact-level locator, timestamps, and revision are in `evidence_provenance_template.csv`. | Yes; no accessible span, explain in rationale. |
| `relation_label` | One canonical evidence-pair relation label. | No. |
| `rationale` | Annotator's explanation and scope. | No. |
| `annotator_id` | Pseudonymous independent annotator. | No. |
| `guideline_version` | Version used for this judgment. | No. |

This file contains original independent pair labels only. Join `evidence_id` to provenance for artifact locator, revision, and timestamps. `temporal_eligibility` is pair-specific because it depends on the assumption's cutoff. Adjudication workflow/results live in `adjudication_template.csv`.

### `assumption_assessment_template.csv`

**Grain:** One annotator's original aggregate status for one assumption/evidence bundle.

| Column | Type and meaning | Blank allowed; exact meaning |
|---|---|---|
| `assessment_id` | Unique immutable assessment record ID. | No. |
| `annotation_unit_id` | Shared unit ID for all aggregate judgments of the same case/bundle. | No. |
| `case_id` | Parent case. | No. |
| `assumption_id` | Assumption assessed. | No. |
| `evidence_bundle_id` | Frozen evidence bundle considered, including recorded search outcomes. | No. |
| `annotator_id` | Pseudonymous independent annotator. | No. |
| `guideline_version` | Version used for this assessment. | No. |
| `aggregate_status` | `SUPPORTED`, `CONTRADICTED`, or `UNCERTAIN`. | No. |
| `rationale` | Reasoning across eligible evidence; preserve conflict/scope. | No. |
| `uncertainty_note` | Specific uncertainty or limitation. | Yes; none beyond rationale. |

The two annotators' rows are retained as separate original records. Any agreed or adjudicated output is recorded in `adjudication_template.csv` and linked through `annotation_unit_id`; never overwrite either initial row.

### `adjudication_template.csv`

**Grain:** One workflow state/result for one shared annotation unit. This is the minimal additional template needed to preserve both source records and any resolved output without overwriting either.

| Column | Type and meaning | Blank allowed; exact meaning |
|---|---|---|
| `adjudication_id` | Stable workflow-record ID. | No. |
| `annotation_unit_id` | Shared unit being compared/resolved. | No. |
| `annotation_unit_type` | `EVIDENCE_PAIR` or `ASSUMPTION_ASSESSMENT`. | No. |
| `adjudication_status` | One of the five canonical workflow states. | No. |
| `independent_record_a_id` | First independent `annotation_id` or `assessment_id`, according to unit type. | Yes only outside subset or before any independent record exists; otherwise reference a preserved original. |
| `independent_record_b_id` | Second independent `annotation_id` or `assessment_id`. | Yes outside subset or while pending completion; otherwise reference a preserved original. |
| `adjudicator_id` | Pseudonymous adjudicator. | Yes outside subset, awaiting comparison, or agreement without adjudication. |
| `resolved_relation_label` | Resolved evidence-pair label for `EVIDENCE_PAIR` units. | Yes for assessment units, outside subset, pending, or unresolved. |
| `resolved_aggregate_status` | Resolved aggregate status for `ASSUMPTION_ASSESSMENT` units. | Yes for pair units, outside subset, pending, or unresolved. |
| `adjudication_rationale` | Comparison/adjudication rationale, including why disagreement remains if unresolved. | Yes outside subset, pending comparison, or agreement needing no explanation beyond the two records. |
| `guideline_version` | Guideline version governing comparison/resolution. | No. |

For `AGREED`, reference both originals and record their common value in the corresponding `resolved_*` field; adjudicator may be blank. For `RESOLVED_BY_ADJUDICATION`, reference both originals, identify the adjudicator, record exactly one appropriate resolved field, and provide rationale. For `UNRESOLVED`, retain both originals and rationale but leave resolved fields blank. For `OUTSIDE_DOUBLE_ANNOTATION`, leave second record and all resolved fields blank. `AWAITING_COMPARISON` is not a final annotation result.

### `pilot_funnel_template.csv`

**Grain:** One funnel stage for one repository/category stratum, or one explicitly overall aggregate row. Use separate rows; do not mix overall and repository-specific counts.

| Column | Type and meaning | Blank allowed; exact meaning |
|---|---|---|
| `stage` | One of the six canonical funnel stages listed above. | No. |
| `numerator` | Nonnegative integer count reaching the named stage. | No. |
| `denominator` | Nonnegative integer count eligible at the preceding funnel stage; for the first stage state the defined candidate-frame denominator in notes. | No. |
| `rate` | Numeric numerator/denominator, 0–1; do not compute if denominator is zero. | Yes; denominator zero/not defined for that row. |
| `repository_count` | Number of distinct repositories represented in the row. | No. |
| `exclusion_or_missingness_reasons` | Free-text summary or reason-code references. | Yes; none recorded. |
| `notes` | Additional denominator/stratum/deviation details. | Yes; none. |
| `repository_id` | Repository identifier for repository-specific rows; blank denotes overall aggregate only. | Yes; overall aggregate, never unknown repository. |
| `assumption_category` | `EXPLICIT`, `INFERRED`, or `NOT_APPLICABLE`. | No; use `NOT_APPLICABLE` for repository/ADR stages not split by assumption type. |

## 4. Temporal decision procedure

1. Record the actual decision-adoption time only when supported by a source; retain its evidence locator and timestamp precision.
2. If unsupported, leave `decision_adoption_time` blank and use the first ADR-introducing commit timestamp as operational cutoff where available, with `decision_time_basis=ADR_RECORD_TIME_PROXY`, `cutoff_basis=ADR_RECORD_TIME_PROXY`, and `proxy_relative=TRUE`.
3. A proxy-relative artifact is considered eligible only if its supported event time is after the proxy cutoff and within the frozen snapshot, but all conclusions remain relative to ADR-record time. This is not proof that the event followed actual adoption.
4. If actual adoption time is unknown and the first ADR commit/time cannot be established, use `UNKNOWN` and `TEMPORALLY_UNCERTAIN`; do not use retrieval time to establish ordering.
5. Use the six-month opportunity window between operational cutoff and snapshot where feasible; preserve exceptions. Timestamp uncertainty remains explicit and is included in the planned sensitivity analysis.

## 5. Annotation and adjudication sequence

1. Freeze the protocol and guideline version, then select the repository-diverse double-annotation subset reproducibly before reviewing labels or system outputs.
2. Each annotator independently writes one immutable evidence-pair row per candidate pair and one immutable aggregate assessment row per case/bundle, using separate IDs and the same `annotation_unit_id` across annotators for corresponding units.
3. Record the two original IDs in the workflow template. Use `AWAITING_COMPARISON` until comparison is completed.
4. If originals agree, set `AGREED` and record the shared resolved value without changing originals. If they disagree, an adjudicator either records `RESOLVED_BY_ADJUDICATION` with rationale and the resolved value, or records `UNRESOLVED` with no resolved label/status.
5. For units outside the selected double-annotation subset, use `OUTSIDE_DOUBLE_ANNOTATION`; do not imply a second label.
6. Preserve guideline version, all disagreements, changes, and rationale. Pilot agreement is descriptive workability evidence, not definitive validation.

## 6. Protocol constraints and status

This schema does not alter the project-lead-approved defaults: approximately 40 ADRs from approximately 10 public repositories, aim for at least eight repositories, seed `20261017`, explicit-primary/inferred-secondary assumptions, the six-month opportunity window where feasible, distinct actual adoption and ADR-record proxy times, two independent annotators for the prespecified subset, at most one conditional approximately 20-ADR expansion, and the joint feasibility gate. No percentages alone authorize proceeding. External LLM processing remains disabled pending the required reviews and explicit project-lead approval of any exception.

The feasibility pilot remains **NOT STARTED**. No benchmark, application, experiment, or novelty claim is established by this schema preparation.
