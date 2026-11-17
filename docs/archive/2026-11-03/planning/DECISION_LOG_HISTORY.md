# DriftWatch Decision Log

## Current full-product decisions — 3 November 2026

**Authority:** explicit user instruction to implement the entire original college-pitched diagram, deliver in phases, plan architecture carefully and pursue a research paper. The user confirmed solo development, approximately one month of coding-assistant access, months until college completion and no deployed application telemetry.

- **D-2026-11-03-01 — Scope:** every original diagram capability is a final deliverable. Earlier optional-dashboard/recommendation/runtime boundaries are superseded. Early increments remain small; final scope is the complete product.
- **D-2026-11-03-02 — Schedule:** four-week integrated prototype target followed by hardening, controlled studies, manuscript preparation and peer-review revisions. Feature acceptance, research evidence and publication acceptance are distinct; no guaranteed acceptance or zero-defect claim is made.
- **D-2026-11-03-03 — Selected design defaults:** FastAPI modular application with durable worker/scheduler, PostgreSQL plus pgvector, React/TypeScript UI, GitHub App, one actual external provider adapter, Prometheus, an owned instrumented demo service and Docker Compose. These are planned choices, not implemented services.
- **D-2026-11-03-04 — Runtime study:** traffic evidence needs service/environment/version/window context. Plan actual measurements under explicitly labeled controlled workloads. Researcher-authored scenarios must not be represented as organic production traffic; fabricated numeric fixtures never become empirical results or public-repository pilot records.
- **D-2026-11-03-05 — Candidate contribution:** investigate time/scope-aware assumption assessment under stale, missing, conflicting and mismatched evidence. Novelty requires direct prior-work comparison and experiments; generic monitoring, RAG and confidence labels are not novelty claims.
- **D-2026-11-03-06 — Compatibility:** retain historical M0, pilot CSVs, independent annotations and v1 assessor semantics. Introduce separately versioned product contracts and prospective combined-evidence protocol. Existing `cutoff_time` is a lower decision boundary; add a separate knowledge-time upper boundary rather than silently changing its meaning.
- **D-2026-11-03-07 — Source and provider boundaries:** plan read-only access, explicit egress policy, valid citations, scoped retrieval, durable recovery and cost caps. This planning task does not transmit source content or approve unrelated private-source processing.

The authoritative package starts at [MASTER_PLAN.md](../../../planning/MASTER_PLAN.md). Older sections below are dated history and do not override the current product scope or the source inventory in [PROJECT_STATUS.md](../../../../PROJECT_STATUS.md).

**Document state:** Decision log updated for the project-lead-approved M0 working defaults dated 2026-10-17. Pilot execution and later research gates remain open.

## Evidence and status

- **Confirmed:** The project is research-oriented; no application implementation, benchmark, or evaluation exists. M0 working defaults were approved by the project lead on 2026-10-17. The targeted first-pass literature audit remains incomplete.
- **Proposed:** Minimal repository-evidence pipeline and staged feasibility-first process.
- **Open:** Execution pre-flight/data-handling readiness, pilot outcomes, remaining literature verification, and later benchmark/implementation decisions.
- **Authority:** The project lead is the decision authority for routine project decisions. No faculty approval is required for the M0 working defaults; applicable legal, privacy, security, or ethics obligations are not waived.
- **Implemented / verified / evaluated:** No application decision has been implemented or empirically validated unless explicitly updated with evidence.

## Confirmed project constraints

| ID | Decision / constraint | Basis |
|---|---|---|
| C-1 | Do not invent results, dataset statistics, verified citations, or novelty claims. | User-approved project instruction. |
| C-2 | Absence of evidence must not be labeled contradiction; contradiction does not establish that the decision is wrong. | Required semantic safeguards. |
| C-3 | No application functionality, dependency installation, or environment modification as part of planning. | Current task scope. |
| C-4 | The planning package and project status distinguish Planned, Implemented, Verified, and Evaluated. | Existing status-document purpose and project instruction. |
| C-5 | Keep MVP architecture minimal; no mandatory Prometheus, multi-agent orchestration, or automatic redesign. | Scope constraint. |

## Project-lead-approved M0 working defaults (2026-10-17)

| ID | Approved working default | Operational note / constraint |
|---|---|---|
| M0-1 | Conduct a small feasibility pilot targeting approximately 40 ADRs from approximately 10 public GitHub repositories; aim for at least 8 repositories and roughly 4 ADRs each where available. | Use random seed `20261017`; preserve full candidate frame, frame hash, query/source/date, revisions, selected/unsampled candidates and exclusions. |
| M0-2 | Prefer the ADRMiner corpus/artifact for discovery, subject to checking exact version, accessibility, provenance, and terms; fallback to reproducible GitHub search with predeclared patterns. | Do not treat the corpus as ground truth or assume tool license covers source ADR content; record frame source per candidate. |
| M0-3 | Explicit assumptions are primary; inferred assumptions are a separately reported secondary category. | Do not pool unless a later documented project-lead decision changes scope. |
| M0-4 | Use evidenced actual decision-adoption time when directly supported; otherwise use the first commit introducing the ADR as an `ADR-record-time` proxy and label the case `PROXY_RELATIVE`. | Proxy-relative evidence does not prove that an artifact postdates actual adoption. Use source-specific timestamps and sensitivity analysis. |
| M0-5 | Pair labels are `SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, `INSUFFICIENT`; aggregate statuses are `SUPPORTED`, `CONTRADICTED`, `UNCERTAIN`. | No evidence, retrieval failure, partial/inaccessible sources, or temporal ambiguity remain distinct and do not alone imply contradiction. |
| M0-6 | Double-annotate a prespecified, repository-diverse subset with at least two independent annotators; target at least 20 assumption-level bundles (all eligible if fewer), plus a separate no-evidence control of up to five where available. | Preserve raw independent labels, disagreement, and adjudication separately; report pilot agreement descriptively, not as definitive reliability. |
| M0-7 | Do not send collected repository text to external LLMs during the pilot by default. | An exception requires prior rights/terms/privacy/security/prompt-injection review and explicit project-lead approval. Such checks are not yet completed. |
| M0-8 | Permit at most one expansion of approximately 20 ADRs only if initial results are genuinely inconclusive under the predeclared rule. | Expansion examples: 5–9 annotatable cases across ≥3 repositories; ≥10 cases with inadequate breadth where suitable frame candidates exist; or a documented correctable frame shortfall. No expansion to cure irreducible ambiguity or data blockers. |
| M0-9 | Proceed to full benchmark design only if ≥10 independently annotatable cases across ≥5 repositories, annotation is workable, access is reproducible, data handling acceptable, and literature supports a bounded question. | Feasibility gate only; not statistical power, representativeness, system performance, novelty, or approval for implementation. |
| M0-10 | Use a six-month opportunity window between operational cutoff and frozen snapshot for primary sampled ADRs where feasible. | Scope constraint, not a universal sufficiency standard; record and report exceptions. |
| M0-11 | Funnel percentages (30% identifiable, 50% checkable among identifiable, 50% later evidence among checkable) are contextual indicators only. | Joint decisions must also use absolute counts, repositories, annotation feasibility, access/data handling, ambiguity, and literature. |

The full record is [M0_DECISION_RECORD.md](../../../planning/M0_DECISION_RECORD.md); operational sampling and execution details are in [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md). These are approved working defaults, not evidence that pre-flight, data handling, or the pilot is complete.

## Open decisions and required evidence

| ID | Question | Evidence required to resolve | Gate |
|---|---|---|---|
| O-1 | Is the selected candidate-frame artifact accessible, sufficiently documented, and usable under its terms; if not, is the GitHub fallback frame reproducible? | Confirm exact ADRMiner version/provenance/terms or log fallback queries and date; no data collection before this pre-flight. | Before screening |
| O-2 | Are planned data handling, privacy/security, retention, access control, and any applicable ethics requirements acceptable for the selected public sources? | Complete and document project-appropriate review; public visibility alone is not clearance. No external LLM processing by default. | Before collection / model use |
| O-3 | What source-specific timestamps and feasible temporal sensitivity comparisons are available per sampled case? | Apply the approved temporal policy and record event-time precision/unknowns in the execution log. | During screening, before evidence labels |
| O-4 | Is the pilot outcome proceed, expand once, revise scope, or stop under the approved joint rule? | Apply absolute counts, repository spread, annotation workability, reproducible access, acceptable data handling, ambiguity, and literature question; record decision and rationale. | After Stage 1 / one expansion only if inconclusive |
| O-5 | Which research question/contribution survives literature and feasibility gates? | Further verification/citation chasing plus pilot report; novelty remains unresolved. | Before benchmark design |
| O-6 | Which benchmark size, power analysis, split, and confirmatory hypotheses are defensible? | Pilot yield, repository clustering, variance, outcomes, annotation resources, and separate design. | Before benchmark construction |
| O-7 | Which artifact classes can be collected and released, and under what conditions? | Source terms, access/provenance, privacy/retention review. | Before data schema freeze/release |
| O-8 | Is a dashboard or recommendation feature necessary? | Specific measurable research question or validated user need. | Before optional UI milestone |

## Domain-to-protocol and CSV contract conformance (2026-10-18)

Three independent read-only reviews were reconciled against the approved [Pilot Data Dictionary](../../../research/PILOT_DATA_DICTIONARY.md), the proposed [Data Model](../architecture/DATA_MODEL.md), the five requested header-only templates, and the implemented Python domain contracts. No repository content was retrieved and no pilot record was created.

| Template | Header/order | Python correspondence | Controlled values | Relationships/provenance | Result |
|---|---|---|---|---|---|
| `assumption_screening_template.csv` | Exact match | `Assumption` covers screening fields; application-only provenance is not a CSV column | Screening vocabularies match | Joins by case/repository/ADR/assumption identifiers; extraction-method and decision entities remain outside this contract | MATCH with documented application/interchange boundary |
| `evidence_provenance_template.csv` | Exact match | `EvidenceArtifact` covers core artifact identity, timestamps, and temporal basis | Source type and temporal basis match | Search/repository/snapshot/run provenance is not fully represented by the domain object | MATCH for template contract; NOT_IMPLEMENTED for broader conceptual provenance |
| `evidence_annotation_template.csv` | Exact match | `EvidenceRelation` covers identifiers, eligibility, relation, rationale, and annotator fields | Relation and temporal-eligibility vocabularies match | Explicit join keys are present; confidence/model/run and adjudication remain unimplemented | MATCH for pilot fields; NOT_IMPLEMENTED for proposed extensions |
| `evidence_search_outcome_template.csv` | Exact match | `SearchOutcome` covers search, cutoff, artifact classes, outcome, count, and failure fields | Cutoff, retrieval, and source vocabularies match | Adoption-time/proxy derivation and run/access-completeness provenance remain unresolved; CSV uses semicolon-separated `artifact_classes` | MATCH for template contract; UNRESOLVED encoding/mapping policy |
| `assumption_assessment_template.csv` | Exact match | No Python assessment record is implemented; `aggregate_status` is not an `EvidenceBundle` field in the CSV protocol | Aggregate-status vocabulary matches | Independent assessments and adjudication remain separate records by design | NOT_IMPLEMENTED |

The implemented [CSV contract validator](../../../../src/driftwatch/csv_contracts.py) checks exact headers, including order, duplicate/missing/extra fields, required versus optional blanks, and only controlled values explicitly defined by the dictionary. It does not silently coerce timestamps, identifiers, semicolon-separated artifact classes, or aggregate records. The five templates remained header-only and unchanged. The complete suite passed 14/14, compilation passed, and the documented package import passed. Pilot status remains **NOT STARTED** and preflight remains **6 PASS / 10 UNRESOLVED / 0 FAIL**. M0 was not modified; Git-based diff verification remains unavailable because the workspace has no `.git` metadata.

## Evidence search and annotation contracts (2026-10-18)

Three independent read-only reviews confirmed that the existing `SearchOutcome` is the canonical typed search-outcome record and `EvidenceRelation` is the canonical typed evidence-annotation record. Their fields, controlled vocabularies, join identifiers, and missingness semantics were compared with the approved [Pilot Data Dictionary](../../../research/PILOT_DATA_DICTIONARY.md) and the two header-only templates. No duplicate models were introduced.

Confirmed improvements:

- `SearchOutcome` now requires `cutoff_time` whenever `cutoff_basis` is `EVIDENCED_ADOPTION_TIME` or `ADR_RECORD_TIME_PROXY`; `UNKNOWN` remains the explicit basis for an unavailable cutoff.
- `SearchOutcome` rejects `search_completed_utc` earlier than `search_started_utc`.
- `SearchOutcome` and `EvidenceRelation` now expose deterministic `to_dict()` methods that round-trip through their existing `from_dict()` methods, including enums, UTC timestamps, tuples, and nullable values.
- Focused tests cover valid search and annotation records, dictionary round trips, cutoff/timestamp boundaries, controlled values, and the separation of retrieval outcomes from relation labels.

The following remain intentionally unresolved or outside this bounded component: bulk CSV ingestion, repository/snapshot/run entities, assessment and adjudication records, annotation timestamps/confidence fields proposed only by the conceptual model, and identifier-format policy beyond the dictionary's opaque stable-string requirement. The five templates were not modified or populated. The complete suite passed 16/16 and compilation passed. The pilot remains **NOT STARTED**, preflight remains **6 PASS / 10 UNRESOLVED / 0 FAIL**, and no M0 change was made.

## Search and annotation CSV row adapters (2026-10-18)

Three independent read-only reviews confirmed the exact one-row mappings from `SearchOutcome` to `evidence_search_outcome_template.csv` and from `EvidenceRelation` to `evidence_annotation_template.csv`. The bounded adapter implementation is [csv_adapters.py](../../../../src/driftwatch/csv_adapters.py); it reuses the existing header and domain validators and does not create duplicate entities.

Implemented behavior:

- Produces rows in the exact approved template column order.
- Converts ISO 8601 CSV timestamps to timezone-aware UTC datetimes and serializes model timestamps deterministically with `Z`.
- Converts `returned_count` to an integer and preserves an unavailable count as an empty field/`None`.
- Encodes and decodes `artifact_classes` as an ordered semicolon-separated list using the documented uppercase source vocabulary.
- Preserves optional empty `failure_or_exclusion_reason` and `relevant_source_span` fields as `None` in the model and empty strings in CSV rows.
- Rejects missing columns, required blank values, malformed timestamps, invalid controlled values, whitespace-padded artifact-class components, invalid counts, and domain invariant violations.
- Keeps retrieval outcomes separate from annotation relation labels; no retrieval state becomes `CONTRADICTS`.

The adapter intentionally does not sort artifact classes, normalize whitespace, ingest files in bulk, map assessment records, or infer meanings for undocumented nulls. Those remain unresolved or outside this component. All five original templates remained unchanged and header-only. The complete suite passed **19/19**, compilation passed, and the package import check passed. Pilot status remains **NOT STARTED**, preflight remains **6 PASS / 10 UNRESOLVED / 0 FAIL**, and M0 was not modified.

## Search/annotation referential integrity (2026-10-18)

Three independent read-only reviews reconciled the documented joins in the [Pilot Data Dictionary](../../../research/PILOT_DATA_DICTIONARY.md), [Data Model](../architecture/DATA_MODEL.md), and the two search/annotation templates with the existing models and adapters. The bounded validator is [integrity.py](../../../../src/driftwatch/integrity.py); it is pure, offline, and does not load files or repair records.

Enforced rules:

- Every `EvidenceRelation.search_id` must reference an existing `SearchOutcome.search_id`.
- A referenced search must have matching `case_id`, `assumption_id`, and `evidence_bundle_id`.
- `annotation_id` must be unique because it identifies one immutable annotator record.
- Multiple valid annotation relations are permitted for one search/assumption, consistent with the documented one-to-many/many-to-many model.
- Empty inputs are valid, and error output is deterministic and independent of input ordering.
- Retrieval outcomes remain separate from relation labels; `NO_EVIDENCE_FOUND` and `RETRIEVAL_FAILED` never become `CONTRADICTS`.

The validator intentionally does not enforce uniqueness for `search_id`, `annotation_unit_id`, `evidence_id`, or composite row keys because the approved documents do not define those constraints for this physical interchange layer. It also does not validate evidence references without evidence records as inputs, and it does not infer repository/snapshot relationships absent from these two schemas. All five templates remain unchanged and header-only. The complete suite passed **23/23**, compilation passed, and the public import check passed. Pilot status remains **NOT STARTED**, preflight remains **6 PASS / 10 UNRESOLVED / 0 FAIL**, and M0 was not modified.

## End-to-end contract integration tests (2026-10-18)

On branch `test/contract-integration`, the test suite was extended with synthetic, offline integration cases that pass CSV-style row dictionaries through the existing adapters and then through `validate_referential_integrity`. The tests cover a valid search with multiple permitted annotations, missing search references, mismatched case/assumption/bundle identifiers, optional blank fields, malformed rows rejected before integrity validation, deterministic issues under input reordering, and the separation of `NO_EVIDENCE_FOUND`/`RETRIEVAL_FAILED` from `CONTRADICTS`.

No production code, templates, M0 decisions, sampling rules, or research-data files were changed. The tests are software fixtures only and do not establish real-world research feasibility. The full suite passed **28/28**, compilation and public import checks passed, and all five template hashes plus the M0 hash remained unchanged. Pilot status remains **NOT STARTED**, preflight remains **6 PASS / 10 UNRESOLVED / 0 FAIL**.

## Rejected / deferred alternatives

| Alternative | Disposition | Reason |
|---|---|---|
| Treat no retrieved artifact as contradiction | Rejected | Confuses missingness/retrieval coverage with evidence against an assumption. |
| Treat contradicted assumption as proof the architectural decision was wrong | Rejected | Assumption truth and decision quality are distinct judgments. |
| Build a broad multi-agent or infrastructure-heavy system before feasibility | Deferred/rejected for MVP | No demonstrated need; raises cost and obscures research question. |
| Require Prometheus or runtime monitoring | Deferred | No specific requirement; repository evidence is the proposed initial scope. |
| Include dashboard/recommendations by default | Deferred | No measurable research justification established. |
| Claim novelty before audit | Rejected | Related work has not been systematically identified and verified. |

## Literature and feasibility update (2026-10-17)

The first-pass audit is now partially completed, not complete: the [search log](../../../research/LITERATURE_SEARCH_LOG.md) records the targeted searches, and the [matrix](<../../../research/RELATED_WORK_MATRIX.md>) distinguishes source-verified metadata/content from abstract/record-level summaries. Established prior work on assumption recovery, documentation, traceability, evolution, evaluation, and maintenance, plus close ADR-conformance work and adjacent validity/evidence methods, narrows the candidate contribution. Novelty remains unresolved; do not silently treat the narrower benchmark/evaluation framing as approved or novel.

The [M0 decision record](../../../planning/M0_DECISION_RECORD.md) approves the working pilot defaults by project-lead decision dated 2026-10-17. The [feasibility memo](../research/FEASIBILITY_DECISION_MEMO.md) is consistent with a pilot-only next stage, but is no longer the approval authority. The [FEASIBILITY_PILOT.md](../../../research/FEASIBILITY_PILOT.md) and [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md) encode the approved rules. Pilot screening is still not started; candidate-frame and data-handling pre-flight checks remain. Full benchmark construction, implementation, and external LLM processing are not authorized by these M0 defaults.

## Pilot protocol-engineering update (2026-10-18)

**Decision owner:** Project lead authorized protocol preparation; this entry records operational elaborations, not a change to or replacement of M0.  
**Approval state:** Procedures are specified for final review; they are not frozen and do not clear external requirements.  
**Decision:** Retain the M0 seed `20261017`, approximately 40 ADRs / 10 public repositories, at least 8-repository aim, date-band and shortfall rules, labels, temporal proxy policy, annotation minimum, one conditional expansion, and joint feasibility gate. Specify deterministic SHA-256 ranking, canonical frame serialization, provenance capture, and a hashed protocol manifest rather than relying on an unspecified PRNG or mutable export. Define a fixed GitHub code-search query set as the fallback without executing it or replacing the preferred ADRMiner source. Specify least-privilege four-role data handling and calibration/versioning procedures as proposals pending approval.

**Rationale and constraints:** These details make the intended workflow reproducible without altering approved sample or feasibility defaults. The preflight checklist remains 6 PASS / 10 UNRESOLVED / 0 FAIL. The fallback is not authorized for use until ADRMiner's status is resolved and applicable terms/review plus project-lead authorization are recorded. Proposed storage, access, retention, publication, and deletion controls are not legal, ethics, or security clearance. No candidate search, collection, annotation, dependency installation, or implementation occurred.

During final protocol review, GitHub's official [REST Search documentation](https://docs.github.com/en/rest/search/search#search-code) and [legacy code-search syntax documentation](https://docs.github.com/en/search-github/searching-on-github/searching-code) were opened. The path-only draft queries were invalid for the code-search API; they were corrected to include `adr in:path`. Official docs also identify authentication, rate limits, 1,000-result caps, and index coverage exclusions, now recorded in the execution plan. No search query was run; endpoint behavior, query result adequacy, source terms, and rights remain unverified. In addition, illustrative synthetic worked examples were removed from the annotation guidelines; calibration remains limited to genuine eligible pilot cases after authorization.

## Initial metadata-only discovery attempt (2026-10-18)

**Decision owner:** Project lead authorized a narrowly scoped metadata-only discovery attempt; this does not authorize pilot screening or ADR-content collection.  
**Outcome:** Blocked before query execution. `Get-Command gh` found that GitHub CLI is not installed in the current environment, so the required `gh auth status` check could not be run. No authentication method was substituted, no token was accessed or logged, and no GitHub query was sent.  
**Record:** Seven predeclared queries attempted: 0; results: 0; unique candidates: 0; repositories with declared licenses: 0; partial/failed queries: 0 query responses (all seven remain unattempted). No raw search-response metadata, candidate output, or response manifest was created because none exists.  
**Consequence:** PF-03 remains `UNRESOLVED`; full pilot remains `NOT STARTED`, and ADR-content retrieval remains blocked by source-rights/data-handling and other outstanding preflight gates. Resume only after the approved access check is possible; do not bypass the missing-CLI/authentication requirement or silently use another discovery frame.

## Metadata-only discovery execution (2026-10-18)

**Decision owner:** Project lead authorized the limited metadata-only query run; this does not authorize pilot sampling, screening, or ADR-content retrieval.  
**Authentication:** `gh auth status` succeeded. No token was displayed, saved, or logged.  
**Queries and outcome:** All seven exact query strings in [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md) were attempted with `gh search code --limit 1000 --json repository,path,sha,url`. The five path queries and `filename:adr-001.md` failed with GitHub code-search API rate-limit errors; no result arrays were retained for those invocations. `filename:adr.md` returned 1,000 metadata rows and reached the CLI result limit, so it is partial. `gh search code` uses GitHub's legacy search engine; the CLI output does not expose page numbers, `total_count`, or `incomplete_results`. No retry was made after rate-limit responses.
**Invocation diagnostics:** Before the seven protocol executions, a CLI argument-tokenization probe of the first query with `--limit 1` returned one result; only the count/field names were observed and that row was not persisted or included in discovery totals. An initial malformed single-argument invocation returned HTTP 422, and a separate `gh api search/code` endpoint probe returned HTTP 404. These diagnostics were not substitutes for or additions to the seven protocol query records; they are recorded separately in the manifest. No source content was requested.
**Deduplicated data:** The retained partial query output contains 618 unique repository/path candidates across 504 repositories, deduplicated on lower-case repository name and NFC-normalized slash-separated path. Each candidate preserves query ID and search positions. Repository metadata was retrieved for all 504, including default branch, archived/fork status, SPDX license identifier, and current default-branch commit/tree object IDs where available. A declared SPDX identifier was returned for 269 repositories. A GitHub repository license identifier does not establish coverage of the matched ADR text. Candidate paths were not checked against the captured tree; snapshot path verification is explicitly not performed.
**Artifacts and integrity:** Metadata-only files are under `data/pilot/metadata_discovery/2026-10-18/`: `query-06.json`, `candidates.json`, `repositories.json`, and `manifest.json`. The manifest records exact queries, times, command outcomes, errors, output hashes, limits, and the unavailable CLI page/envelope fields. No ADR contents, snippets, README/license text, commits/issues/PR text, or sample/annotation records were retrieved or created. The nine pilot templates and M0 decision record were not edited.
**Consequence:** This partial discovery does not clear PF-03 or any other unresolved preflight item. It is not exhaustive, not a selected sample, and not full pilot execution. Pilot remains `NOT STARTED`; full content collection remains blocked by unresolved source rights/terms, ethics, privacy/security, and other gates.

## Rate-limit recovery and merged metadata frame (2026-10-18)

Before each retry of q01-q05 and q07, `gh api rate_limit` was checked for the authenticated `code_search` resource. Where fewer than 10 requests remained, execution waited until the reported reset plus a 10-second margin, checked again, then issued one sequential retry. No retry was repeated after an error. All six retries returned data: q01-q04 and q07 returned 1,000 records each (partial at the CLI cap), and q05 returned 926. q06 was preserved unchanged at 1,000 partial results. The initial q01-q05/q07 rate-limit failures remain separately recorded in the manifest.

The merged output has 5,531 unique repository/path candidates across 3,179 repositories. Candidate IDs are deterministic SHA-256 prefixes of normalized repository/path keys; all query IDs and original within-query positions are retained. Existing metadata for 504 repositories was reused; 2,675 new repositories were queried via GraphQL, 2,655 resolved and 20 did not. In total, 3,159 repositories have metadata records and 1,795 returned SPDX license IDs. Missing SPDX metadata is not interpreted as proof no license exists. Current default-branch commit/tree IDs and default branch were recorded for successfully resolved repositories where provided, but candidate paths were not validated against those trees.

Output files are under `data/pilot/metadata_discovery/2026-10-18/`: six retry responses (`q01-retry-01.json` through `q05-retry-01.json`, plus `q07-retry-01.json`), preserved `query-06.json`, initial-frame snapshots `candidates-initial.json` and `repositories-initial.json` reconstructed with hashes matching the prior outputs, rebuilt `candidates.json` and `repositories.json`, and the updated `manifest.json`. The manifest retains original failures, retry rate checks/timestamps/counts/errors, hashes, GraphQL metadata batches, and limitations. Six queries are capped at 1,000; q05 returned 926. The CLI omits page totals and `incomplete_results`, so the combined frame is preliminary and non-exhaustive. No content was retrieved, no pilot sample was selected, the nine templates and M0 record remain untouched, and the pilot remains `NOT STARTED`.

## Metadata candidate-frame audit (2026-10-18)

The requested audit read all seven retained query-result JSON files and verified their byte-level SHA-256 digests against the manifest before analysis. Recalculation matched the manifest and merged candidate file: 6,926 result rows, 5,531 unique normalized repository/path pairs, and 3,179 repositories. Per-query unique candidates were q01 853, q02 660, q03 887, q04 945, q05 827, q06 618, and q07 756. There were 15 candidates returned by multiple queries; 5,516 appeared in one query. Nonzero pairwise overlaps are reported in `data/pilot/metadata_discovery/2026-10-18/metadata-frame-audit.json`.

Lexical path-only classification produced 3,141 strong filename indicators, 2,121 strong directory indicators, and 269 ambiguous `adr` substring matches. This is not file/ADR verification. Of 3,179 repository records, 3,159 resolved and 20 remained unresolved; 1,795 resolved repositories returned an SPDX identifier. Resolved archived/fork flags were all false, but remain unknown for the 20 unresolved repositories. 210 repositories have at least four candidate paths, a preliminary volume signal only. Six queries are capped, the engine is legacy, and paths were not verified against current trees.

**Assessment:** The observed volume appears adequate to proceed to a separately authorized source-eligibility review, but it does not establish eligible ADR volume, rights, data handling, or pilot readiness. The pilot remains `NOT STARTED`; preflight remains 6 PASS / 10 UNRESOLVED / 0 FAIL. No sample or content was selected/retrieved. Details are in `data/pilot/metadata_discovery/2026-10-18/metadata-frame-audit.md` and `.json`; the audit did not modify any source frame or raw response.

**Required follow-up:** Resolve the written institutional ethics, source-rights/platform-terms, and information-security/privacy questions in [PILOT_PREFLIGHT_CHECKLIST.md](../../../research/PILOT_PREFLIGHT_CHECKLIST.md); then complete final protocol review, guideline calibration, role assignment, manifest, and readiness evidence before any candidate search. See [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md) and [ANNOTATION_GUIDELINES.md](../../../research/ANNOTATION_GUIDELINES.md) for the operational details.

## Recorded-tree candidate-path verification (2026-10-18)

**Decision owner:** Project lead authorized this metadata-only verification task.  
**Decision status:** Evidence milestone; no M0 default or pilot gate changed.

From the metadata audit, the review group was limited to repositories with at least four candidate paths, successful repository metadata, and a returned SPDX identifier. Sequential Git tree metadata requests used each saved `current_tree_sha`. All 128 root tree SHAs matched the recorded values, all responses were complete (`truncated: false`), and all 1,253 candidate paths appeared exactly in their recorded trees. Four local UTF-8 response-decoding errors were retried successfully; no API failures remained. No blobs or source contents were requested.

This confirms path presence only for the saved tree snapshots. It does not establish that paths are ADRs, that current content matches an earlier search result, or that a repository-level SPDX identifier covers an ADR file. The 128 repositories are a preliminary metadata-review group, not an eligible set or final sample. The discovery frame remains partial and all applicable rights/terms, ethics, privacy/security, and pilot-readiness blockers remain open. The feasibility pilot remains `NOT STARTED`; preflight remains 6 PASS / 10 UNRESOLVED / 0 FAIL. M0 and its sampling defaults are unchanged.

Evidence: [candidate-path-verification.md](../../../../data/pilot/metadata_discovery/2026-10-18/candidate-path-verification.md), [candidate-path-verification.json](../../../../data/pilot/metadata_discovery/2026-10-18/candidate-path-verification.json), and the input [metadata-frame-audit.json](../../../../data/pilot/metadata_discovery/2026-10-18/metadata-frame-audit.json). The verification JSON records input hashes, per-tree projected-metadata SHA-256 digests, request timestamps, quota checks, and retry history. Output SHA-256: JSON `270ee69a9bd374a8d974db099423bf7cc648c3eceb7165406a6a114717543342`; Markdown `185e7909645e63b0da56af957a02e78ecc5a494f1439731e91394c944987d1c8`.

**Recommendation:** Proceed only to a separately authorized source-eligibility step after applicable rights/terms and data-handling decisions are resolved; do not treat tree-path presence as authorization to retrieve ADR content or as pilot readiness.

## Preliminary source-license scope review (2026-10-18)

**Decision owner:** Project lead authorized this bounded license/notice-document review.  
**Decision status:** Evidence milestone only; no license or institution is declared legally cleared, and no M0 default or pilot gate changed.

The 128 repositories / 1,253 candidate paths from the saved tree-verification group were reviewed at their recorded `snapshot_tree_sha` values. The final scoped review retrieved 161 root/ancestor license or notice documents and licensing metadata. Tree and blob source URLs, timestamps, document hashes, limited text excerpts, candidate-path scope associations, repository SPDX comparisons, rate-limit checks, and limitations are recorded in the output artifacts. No ADR, README, source-code, commit, issue, or pull-request content was retrieved.

Preliminary repository classifications: 51 `LIKELY_COMPATIBLE`, 60 `LICENSE_SCOPE_AMBIGUOUS`, 4 `NO_APPLICABLE_LICENSE_FOUND`, 13 `RESTRICTIVE_OR_NONSTANDARD_TERMS`, and 0 `REVIEW_FAILED`. GitHub returned 97 SPDX license identifiers other than `NOASSERTION` and 31 `NOASSERTION` values. These metadata values do not establish that a candidate ADR is covered. `LIKELY_COMPATIBLE` is a technical triage label, not legal advice, license clearance, or institutional approval; ambiguous/restrictive results require the appropriate rights review, and a scoped scan finding no applicable text does not prove that no license exists elsewhere.

Evidence: [source-license-review.md](../../../../data/pilot/metadata_discovery/2026-10-18/source-license-review.md) and [source-license-review.json](../../../../data/pilot/metadata_discovery/2026-10-18/source-license-review.json), checked against [metadata-frame-audit.json](../../../../data/pilot/metadata_discovery/2026-10-18/metadata-frame-audit.json), [candidate-path-verification.json](../../../../data/pilot/metadata_discovery/2026-10-18/candidate-path-verification.json), [candidates.json](../../../../data/pilot/metadata_discovery/2026-10-18/candidates.json), and [repositories.json](../../../../data/pilot/metadata_discovery/2026-10-18/repositories.json). An incomplete exploratory pass briefly fetched some license-named documents outside candidate-path scope; it was stopped, discarded, and excluded from the final review counts. Output SHA-256: JSON `fda32f7a14afe8981ef030113206cbb88050cf355b5dd008180205b3e49863b0`; Markdown `b5da99d845f05528768483fac131082c95f7ecdcb2819b39aa75a6c102a95c9c`.

The preflight tally remains 6 PASS / 10 UNRESOLVED / 0 FAIL, full-content collection remains blocked pending applicable rights/terms and data-handling decisions, and the feasibility pilot remains `NOT STARTED`. The next step is to obtain written institutional and rights/platform-terms determinations, then authorize a separate source-eligibility decision using a predeclared rule for ambiguous/restrictive cases.

## Source-license classification audit (2026-10-18)

**Decision owner:** Project lead authorized this saved-evidence-only classification audit.  
**Decision status:** Evidence audit and proposed technical-triage corrections; no legal or institutional approval, M0 change, or pilot-gate change.

All 128 source-license review classifications were checked against the saved review JSON/Markdown and existing metadata only. No network requests or new repository content were used. The audit confirmed 126 classifications as supported by the saved evidence, identified 2 potential misclassifications, and found 0 cases with insufficient saved evidence to assess. Original classifications remain unchanged in the source-review artifact: 51 `LIKELY_COMPATIBLE`, 60 `LICENSE_SCOPE_AMBIGUOUS`, 4 `NO_APPLICABLE_LICENSE_FOUND`, 13 `RESTRICTIVE_OR_NONSTANDARD_TERMS`, and 0 `REVIEW_FAILED`.

The audit separately proposes: (1) `architecture-decision-record/architecture-decision-record` from `RESTRICTIVE_OR_NONSTANDARD_TERMS` to `LICENSE_SCOPE_AMBIGUOUS`, because the recorded CC BY-NC-SA condition depends on personal authorship that is not established for the candidate ADRs; and (2) `kalamdb/KalamDB` from `LICENSE_SCOPE_AMBIGUOUS` to `LIKELY_COMPATIBLE`, because the saved `.reuse/dep5` `Files: *` / `Apache-2.0` declaration matches the candidate paths and the saved root license is Apache-2.0. Proposed category counts are 52 `LIKELY_COMPATIBLE`, 60 `LICENSE_SCOPE_AMBIGUOUS`, 4 `NO_APPLICABLE_LICENSE_FOUND`, and 12 `RESTRICTIVE_OR_NONSTANDARD_TERMS`. These are technical-screen proposals only, not legal clearance.

Semantic checks passed for candidate-to-license path mappings, the BSL/MIT conflict in `sachinbhirud1998/Crystal`, candidate-associated nonstandard/restrictive signals, NOTICE/PATENTS handling, no-applicable-scan wording, and both saved REUSE records. In particular, NOTICE documents do not establish permission to reuse narrative ADRs; the restrictive signal in GuavaCheck's `NOTICE.md` was not used as the basis for its classification, which is independently supported by candidate-associated proprietary `LICENSE.md`. The saved `nebularis/lattice` REUSE patterns do not match its candidate paths. All repository-level SPDX values remain distinct from file-scope evidence.

Evidence: [source-license-classification-audit.md](../../../../data/pilot/metadata_discovery/2026-10-18/source-license-classification-audit.md), [source-license-classification-audit.json](../../../../data/pilot/metadata_discovery/2026-10-18/source-license-classification-audit.json), and unchanged [source-license-review.json](../../../../data/pilot/metadata_discovery/2026-10-18/source-license-review.json). Audit SHA-256: JSON `e49b05848daa8aa7b721198ec56f37a28b6996e5fc894c25f95b3ebb15b1f71c`; Markdown `0218372248790f56dadea1668a87875192136a197137160088cefe52189d0ada`.

The preflight tally remains 6 PASS / 10 UNRESOLVED / 0 FAIL; full-content collection remains blocked pending applicable rights/terms and data-handling decisions; and the feasibility pilot remains `NOT STARTED`. The next step is to obtain the appropriate rights/platform-terms and institutional data-handling determinations, then authorize a separate source-eligibility decision. No repository or document is declared legally cleared.

## Rights and data-handling gate review (2026-10-18)

**Decision owner:** Project lead authorized preparation of this evidence-based readiness review.  
**Decision status:** Gate assessment only; no legal opinion, platform approval, ethics determination, license clearance, M0 change, or authorization to collect ADR text.

Five official sources were reviewed on 2026-10-18: GitHub Acceptable Use Policies §§7-8, GitHub Terms of Service §H, GitHub General Privacy Statement, GitHub repository licensing guidance, and the SPDX License List. The AUP expressly states that researchers may use public, non-personal information from the Service for research only if resulting publications are open access; the provision applies whether information is scraped, collected through the API, or otherwise obtained. The project goal includes preparing a research paper, but the reviewed records establish no open-access commitment, publication route, venue, or funding plan; M0 leaves venue choice undecided. This condition must not be assumed satisfied.

The gate matrix records 5 `UNRESOLVED` items (publication/platform conditions, minimization, storage, ethics), 3 `BLOCKED` items (source/file-level rights, external AI transfer, and collection authorization), and 1 `PASS` limited to internal metadata-only/design fallback. It distinguishes GitHub visibility and platform/API terms from permission under a particular file's license. The source-license screen and its classification audit remain preliminary technical evidence only: no ADR or repository is declared legally cleared. GitHub Privacy Statement examples make contributor handles, names, emails, content, and profile information plausible personal-data risks; data minimization and institutional privacy review remain required. The proposed encrypted restricted storage, four individual role accounts/MFA, controlled backups, proposed 30-day raw-text deletion, and removal-request workflow are not approved arrangements. External LLM processing remains disabled under M0.

Before ADR retrieval, resolve the publication/open-access condition, obtain source/file-specific rights guidance, receive written institutional ethics and privacy/security/data-governance determinations, approve and verify actual storage/access/backup/retention/deletion controls, assign roles, freeze the protocol/manifest, and obtain explicit project-lead authorization. Third-party transfer additionally requires all rights, provider terms/retention, privacy, security, prompt-injection, and data-handling reviews and an explicit documented project-lead exception. No candidate search, source retrieval, sample selection, annotation, or pilot execution was performed for this review.

Evidence: [rights-data-handling-gate.md](../../../../data/pilot/metadata_discovery/2026-10-18/rights-data-handling-gate.md) and [rights-data-handling-gate.json](../../../../data/pilot/metadata_discovery/2026-10-18/rights-data-handling-gate.json). SHA-256: JSON `8b90bcc1c6f596456d23713f475ab55a0a25ac20b4ab04e0b27a3bbf6e21122b`; Markdown `bf24b4783db0a824b3e5f5ac8df4cf7a71684b0b8366eae6cc00b6e9deb6828f`.

The feasibility pilot remains `NOT STARTED`, and preflight remains 6 PASS / 10 UNRESOLVED / 0 FAIL. M0 and the source-license classification audit are unchanged. The next permissible action is to obtain written institutional determinations and have the project lead document publication intent/open-access route while continuing only internal protocol work on existing metadata.

## Open-access publication-route commitment (2026-10-18)

**Decision owner:** Project lead.  
**Decision status:** Confirmed intent to pursue open access; no route secured, policy condition verified, or collection authorized.

The project lead confirmed a commitment to **pursue an open-access publication route** for any resulting DriftWatch research paper, through a credible route that provides open access. This does not commit the project to pay publication fees. Investigate credible no-mandatory-fee options first, without assuming any venue qualifies. No specific journal, conference, publisher, repository-deposit route, fee arrangement, or publication license has been selected or verified.

This commitment does not itself establish that the GitHub AUP research-use condition is satisfied, and it provides no license to use repository contents or personal information. It is not legal advice, ethics approval, privacy/security approval, or permission to retrieve or store ADR text. The publication/platform gate remains `UNRESOLVED` until a compliant route and its conditions are verified. M0 and the preflight tally are unchanged; the feasibility pilot remains `NOT STARTED`.

**Next action:** Identify and verify a credible, compliant open-access route, including fee and licensing conditions, prioritizing investigation of no-mandatory-fee options; then obtain any needed institutional interpretation. Continue no source-content retrieval unless all applicable gates are separately resolved and collection is explicitly authorized.

Evidence: [rights-data-handling-gate.md](../../../../data/pilot/metadata_discovery/2026-10-18/rights-data-handling-gate.md) and [rights-data-handling-gate.json](../../../../data/pilot/metadata_discovery/2026-10-18/rights-data-handling-gate.json). SHA-256: JSON `75769b7cc3dcdb75c2bb24f0db88e9ffe2e53e1e2451a53943c4fb5f82f4389e`; Markdown `6c45eade4e0af5f03f17e5f9349202e77ce9f0eb363cd1e5145b306d067555b9`.

## Preliminary open-access route comparison (2026-10-18)

**Decision owner:** Project lead.  
**Decision status:** Preliminary comparison only; no venue selected, no route secured, and route verification remains `UNRESOLVED`.

The project lead continues to pursue an open-access publication route for any resulting DriftWatch paper, without committing to pay publication fees. EASE 2027 is the provisional primary venue to investigate because its official research track covers empirical software engineering, architecture, maintenance, repository mining, benchmarking, and evaluation. Its official page lists an abstract deadline of 15 January 2027 and a full-paper deadline of 22 January 2027; accepted papers use ACM ICPS open-access publishing. ACM's published ICPS list pricing is recorded as a preliminary signal of US$1,000, or US$700 for ACM/SIG members, not as the final EASE-specific charge. Current EASE charges, ACM Open/ONOS eligibility, discounts/waivers, and conference registration/presentation costs must be verified before any submission recommendation.

JOSS is recorded as a potential later software-paper route, not a replacement for the main empirical DriftWatch paper. Its comparison signals are diamond open access, zero publication fees, CC BY 4.0 papers, and requirements for meaningful research software, an OSI-approved open-source license, feature completeness, maintainability, and six months of public development history for privately developed projects. ONOS describes ACM read-and-publish coverage for eligible participating institutions, but DriftWatch's college eligibility remains unverified and must be confirmed through authoritative institutional or ONOS channels.

This comparison does not resolve source rights, ethics, privacy, security, data handling, or GitHub AUP conditions. M0 remains unchanged; the pilot remains `NOT STARTED`; preflight remains 6 PASS / 10 UNRESOLVED / 0 FAIL. No ADR contents were retrieved, no candidate search or sample selection was performed, and no venue decision was made.

**Next action:** Verify EASE-specific charges and publication conditions, confirm ONOS/ACM Open institutional eligibility, verify JOSS requirements if a later software route is considered, and obtain the required institutional determinations before any ADR retrieval.

Evidence: [rights-data-handling-gate.md](../../../../data/pilot/metadata_discovery/2026-10-18/rights-data-handling-gate.md), [rights-data-handling-gate.json](../../../../data/pilot/metadata_discovery/2026-10-18/rights-data-handling-gate.json), [EASE 2027](https://conf.researchr.org/track/ease-2027/ease-2027-papers), [ACM APC list pricing](https://prod-libraries.acm.bloomreach.cloud/acmopen/apc-list-pricing), [JOSS](https://joss.theoj.org/about), [ONOS APC support](https://www.onos.gov.in/apc-support), [ONOS how to join](https://www.onos.gov.in/how-to-join), and [GitHub AUP](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies). Direct ACM pricing retrieval returned HTTP 403; this limitation is recorded in the gate artifact. SHA-256: JSON `117bbfcfe68f20387a779ba027dcc9db52ad90cce6a07195ff08cf094ee42ed8`; Markdown `888a10274b4b6f0779707202ea0886d8e7b90ce5cb899943cd4bcf998a6f83a9`.

## Local Git baseline (2026-10-18)

The existing DriftWatch workspace was initialized as a local Git repository on branch `main`; no remote was configured and no network operation or push occurred. The initial commit succeeded:

- Commit: `c59aece` — `chore: establish DriftWatch baseline`
- Included paths: 65
- Git identity was already configured; no identity was fabricated.
- Staged review found no credentials, private keys, virtual environments, caches, or unrelated personal files.
- `.gitignore` excludes Python bytecode/caches, virtual environments, local environment/credential files, temporary files, and editor/OS noise while preserving approved `data/` templates and provenance artifacts.

`git diff --cached --check` returned exit status 2 because existing Markdown records contain intentional trailing spaces for hard line breaks. Those unrelated formatting markers were preserved rather than rewritten. The workspace is inside OneDrive, which may introduce synchronization or file-locking concerns; it was not moved. The initial baseline commit predates this record entry, so this entry is pending a follow-up local documentation commit. Pilot status remains `NOT STARTED`, preflight remains 6 PASS / 10 UNRESOLVED / 0 FAIL, and M0 is unchanged.

## Documented CSV semantic validation (2026-10-18)

The CSV contract layer now enforces documented intra-row semantics without changing the approved schemas. ADR sampling rows require `proxy_relative=TRUE` exactly when `decision_time_basis=ADR_RECORD_TIME_PROXY`, and require an adoption-time evidence locator for `EVIDENCED_ADOPTION_TIME`. Adjudication rows enforce the documented original-record, adjudicator, rationale, resolved-field, and unit-type requirements for final states while preserving pending and outside-subset states. Funnel rows enforce nonnegative funnel ordering, blank rates for zero denominators, required rates for nonzero denominators, and exact decimal numerator/denominator consistency.

This is schema and row-level contract validation only. It does not establish cross-row referential validity, annotation quality, calibration, scientific validity, or pilot feasibility. Synthetic regression coverage increased the full suite from 34 to 35 passing tests. The nine templates and M0 decision record remain unchanged; the pilot remains `NOT STARTED` and preflight remains 6 PASS / 10 UNRESOLVED / 0 FAIL.

## Funnel-rate precision remains unresolved (2026-10-18)

The pilot data dictionary defines `rate` as a numeric numerator/denominator value in the inclusive range 0–1 and says not to compute it when the denominator is zero, but it does not specify decimal places, rounding, or an acceptance tolerance. Exact `Decimal` equality was therefore removed from row validation because it rejects finite CSV representations of repeating ratios such as `1/3` (`0.333333`) and `2/3` (`0.666667`). Validation retains only the documented/unambiguous range, zero-denominator, nonzero-rate presence, and numerator/denominator ordering checks. The precision and rounding policy must be decided before treating rate consistency as fully validated.

## First offline end-to-end assessment workflow (2026-10-18)

The first connected offline engineering slice is implemented in [workflow.py](../../../../src/driftwatch/workflow.py). Its public `assess_csv_rows` entry point validates screening, search-outcome, evidence-provenance, and evidence-annotation rows, converts them through typed adapters, runs evidence-level referential-integrity checks, constructs an `EvidenceBundle`, and invokes the existing `conservative-unanimous-v1` evaluator. Its structured result preserves the assumption ID, aggregate status, rule version, cutoff basis/time, and contributing search, evidence, annotation, and bundle IDs.

The workflow rejects malformed rows and broken provenance before assessment. Valid but failed, empty, mixed, temporally ineligible, or post-cutoff evidence remains `UNCERTAIN`; no confidence, LLM, retrieval, database, or research threshold was added. Synthetic integration coverage increased the full suite to 36 passing tests. This verifies software connectivity only and does not establish research effectiveness, calibration, or pilot feasibility. The pilot remains `NOT STARTED`, preflight remains 6 PASS / 10 UNRESOLVED / 0 FAIL, and approved templates and M0 remain unchanged.

## File-based offline assessment runner (2026-10-18)

The workflow is now executable over four CSV files through public `assess_csv_files(...)` in [workflow.py](../../../../src/driftwatch/workflow.py). It validates exact registered headers and row contracts with file and row context, delegates all domain conversion, referential checks, bundle construction, and aggregation to the existing workflow, and returns deterministic JSON. An explicitly supplied output path may receive the same report; approved templates and pilot-data files are not used as output destinations.

The report contains the assumption ID, aggregate status, aggregation rule version, bundle ID, cutoff basis/time, and sorted search, evidence, and annotation identifiers. Missing files, malformed records, invalid headers, broken provenance, and missing metadata are rejected; failed, empty, mixed, and post-cutoff evidence remain uncertain. Temporary-directory synthetic tests increased the full suite to 37 passing tests. This is a reproducible engineering interface only and does not start the pilot or establish scientific validity.

## File-output safety hardening (2026-10-18)

The file-based runner now resolves output and input paths before writing and rejects destinations that identify an input CSV, any path under the protected repository `data/pilot` tree, or `docs/planning/M0_DECISION_RECORD.md`. Existing-file identity checks also cover aliases such as symlinks and hard links where the platform permits comparison. The repository root is derived from the workflow module location rather than the process working directory; missing output directories are rejected rather than created.

Reports are fully serialized before writing, written to a temporary file in the existing destination directory, flushed and synchronized, then atomically replaced with `os.replace`. Replacement failures preserve the prior ordinary output and remove temporary debris. These safeguards protect project records but do not provide general filesystem permissions or external backup guarantees. Synthetic safety coverage increased the full suite to 38 passing tests; protected research files remain unchanged.

## Reproducible synthetic offline demonstration (2026-10-18)

The first runnable demonstration is stored outside `data/pilot/` under [examples/synthetic_offline_demo/](../../../../examples/synthetic_offline_demo). It contains four small CSV fixtures, each explicitly marked `TEST SYNTHETIC`, a standard-library demonstration script, and exact execution instructions. The script resolves its fixture directory and package source relative to its own file, calls public `assess_csv_files(...)`, and prints the actual deterministic JSON result. The optional output path continues to use the runner's safety checks.

The demonstration was executed successfully and produced `SUPPORTED` under `conservative-unanimous-v1`, with the expected synthetic assumption, bundle, cutoff, search, evidence, and annotation identifiers. The smoke test ran it twice from different working directories and obtained identical JSON while preserving fixture bytes. The full suite passes 39 tests. This confirms reproducible software execution only; it is not a research observation, calibration result, or pilot execution.

## Research preflight closure audit (2026-10-18)

The dated [research preflight closure audit](../research/DRIFTWATCH_RESEARCH_PREFLIGHT_CLOSURE_AUDIT_2026-10-18.md) reconciles the current [preflight checklist](../../../research/PILOT_PREFLIGHT_CHECKLIST.md) and supporting rights, source-license, metadata-discovery, privacy/security, retention, execution, annotation, feasibility, and experiment records. The checklist remains **6 PASS / 10 UNRESOLVED / 0 FAIL** and the pilot remains **NOT STARTED / NOT READY TO START**.

No unresolved gate was promoted to `PASS`. The ten unresolved gates are classified as four internal actions (PF-04, PF-09, PF-10, PF-16), four external approvals (PF-03, PF-05, PF-06, PF-07), and two methodological decisions (PF-02, PF-11). Existing plans make the actions concrete but do not constitute rights, ethics, privacy/security, storage, or publication approval. The highest-priority next action is a coordinated written request to the responsible institutional authorities covering ethics, source/platform terms, privacy/security/data governance, storage, retention, and release conditions. No ADR content may be retrieved until those determinations are recorded and the protocol is frozen. This entry records a state reconciliation, not a change to M0 or authorization to begin.

## Research preflight approval-request package (2026-10-18)

The [approval-request package](../research/DRIFTWATCH_RESEARCH_PREFLIGHT_APPROVAL_REQUEST_PACKAGE_2026-10-18.md) was prepared as a documentation-only deliverable. It contains an internal project-lead methodology decision section and three genuine external request drafts for the institutional ethics/IRB, legal/IP or research-data, and privacy/security/data-governance authorities, plus a common technical summary and a gate checklist preserving PF-02 through PF-16 identifiers and current statuses. The package uses placeholders for institution-specific details and does not imply that any request was sent or any approval was received. The checklist remains **6 PASS / 10 UNRESOLVED / 0 FAIL** and the pilot remains **NOT STARTED**.

## Internal methodology decisions (2026-10-18)

The [internal methodology decisions memo](../research/DRIFTWATCH_INTERNAL_METHODOLOGY_DECISIONS_2026-10-18.md) records the project lead's internal methodology choices without changing M0 or preflight statuses: ADRMiner remains the primary candidate frame; explicit, atomic, checkable ADR assumptions are primary; actual adoption time is preferred and ADR-record time is a labeled proxy; the seeded/date-band sampling defaults and one-expansion rule are retained; annotation is independent-first with conservative missingness handling; and the pilot reports feasibility separately from predictive performance.

The memo explicitly distinguishes adopted internal choices from items not yet frozen (final frame/manifest, guideline v1.0, roles, calibration, subset selection, benchmark metrics/splits) and from external determinations (PF-03/PF-05 rights and platform terms, PF-06 privacy/security/data governance, PF-07 ethics/IRB). The approval package's former faculty methodology request was replaced with an internal project-lead decision section referring to the memo. No data was collected and the pilot remains **NOT STARTED**.

## Repository-to-evidence discovery vertical slice (2026-10-18)

The first local repository-analysis slice is implemented in [discovery.py](../../../../src/driftwatch/discovery.py) and exported through [__init__.py](../../../../src/driftwatch/__init__.py). It adopts an explicit, narrow extraction syntax: only an exact Markdown `## Assumptions` section is read, and each entry must use `- [stable-id] assumption text`; arbitrary ADR prose and inferred assumptions are not converted. Extracted records preserve ADR path, stable assumption ID, section, and source line.

The public `discover_repository_evidence(...)` entry point validates a local Git repository and ADR path, reads reachable `HEAD` history using argument-list subprocess calls, records commit SHA, committer timestamp (`COMMITTER_TIME`), subject, changed paths, and a `git:<sha>` reference, then marks commits at or before the supplied cutoff `INELIGIBLE`. Eligible commits are ranked with a deterministic lexical baseline: two points for each matched assumption term in the commit subject and one point in changed paths; ties sort by score, commit time, and SHA. Candidate records remain unlabeled and are not passed to the aggregate evaluator.

Temporary Git repository tests cover multiple assumptions, malformed/missing sections, relevant and irrelevant commits, cutoff exclusion, empty/no-match cases, deterministic ties, multiple changed paths, Git failures, paths with spaces, repeated runs, and alternate working directories. This is implementation verification over synthetic repositories only; it does not collect research data, establish scientific validity, or claim semantic support/contradiction.

## Provenance-preserving evidence materialization (2026-10-18)

The existing `EvidenceArtifact` contract is intentionally tied to a search outcome, evidence bundle, and later annotation workflow. It therefore cannot represent an unannotated patch without fabricating search or relation fields. The local MVP-2 slice adds [materialization.py](../../../../src/driftwatch/materialization.py) with a separate `MaterializedEvidenceArtifact` type and the public `materialize_repository_evidence(...)` and `discover_and_materialize_repository_evidence(...)` functions.

Materialization reuses the existing discovery result and only processes candidates already marked `ELIGIBLE`. Each changed repository-relative path becomes a separate artifact. The deterministic evidence ID is the SHA-256 digest of the lowercased snapshot SHA, commit SHA, and relative path. The content fingerprint is the SHA-256 digest of the complete patch bytes. Commit identity and committer timestamp are independently re-read and checked against discovery; the current `HEAD` must still equal the discovery snapshot. Git is invoked with argument lists, `--no-ext-diff`, and `--no-textconv`.

Text patches retain their complete content and parsed hunk headers. Binary or non-UTF-8 changes, empty changes, oversized patches, and materialization failures retain provenance and fingerprints where available but receive explicit non-materialization statuses and no silently truncated content. No `SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, `INSUFFICIENT`, or aggregate status is assigned. Temporary synthetic Git tests verify added, modified, deleted, binary, empty, cutoff-excluded, multi-file, repeated-run, unusual-path, large-diff, identity, and repository-state behavior. This remains local engineering verification only; it does not authorize pilot collection or establish research validity.

## Provenance-aware candidate evidence bridge (2026-10-18)

The candidate-to-annotation boundary remains explicit because the existing `EvidenceArtifact` requires search and later workflow context, while `EvidenceRelation` requires a human annotation label. The bridge therefore adds [candidate_bridge.py](../../../../src/driftwatch/candidate_bridge.py), rather than weakening the nine registered CSV contracts or fabricating relation/status values.

`CandidateEvidenceBundle` uses format version `driftwatch-candidate-bundle-v1`. Its deterministic `search_id` and `bundle_id` are SHA-256 identifiers derived from the format version, snapshot SHA, cutoff context, assumption IDs, and ordered candidate IDs. Candidate IDs derive from snapshot SHA and commit SHA. Each `CandidateEvidenceRecord` preserves assumption IDs, ranking score/terms, commit and snapshot provenance, source paths/reference, temporal eligibility, and exclusion reasons. Materialized per-file artifacts remain linked by evidence ID and retain complete patch fingerprints and materialization failures.

JSON serialization is canonical (sorted keys, compact separators, UTC timestamps). Reload validates format version, timestamp shape, SHA fields, candidate/artifact references, snapshot identity, and patch fingerprints. Absolute repository paths are not serialized. The bridge exports a reviewable candidate workload only; it assigns no `SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, `INSUFFICIENT`, human `UNCERTAIN`, or aggregate status. A future annotation step must create the existing search/provenance/relation records before assessment.

## Annotation workload preparation (2026-10-18)

The annotation CSV contract represents completed human evidence-pair records and requires labels, rationale, annotator identity, and guideline version. It is therefore not used as a blank task format. [workload.py](../../../../src/driftwatch/workload.py) adds the separate `AnnotationWorkload` format `driftwatch-annotation-workload-v1` and the public `prepare_annotation_workload(...)` function.

The workload contains one deterministic task for each cross-product pair of an eligible candidate's explicit assumption IDs and fully `MATERIALIZED` artifacts. The task ID is a SHA-256 identifier over the workload format version, candidate bundle ID, assumption ID, and evidence ID. Tasks preserve exact assumption text, complete patch content, content fingerprint, snapshot/commit/path/source provenance, committer event time, and cutoff context. No task is created for post-cutoff, temporally unresolved, empty, binary, oversized, or failed materialization; those cases remain in an ordered exclusion audit with their reason and status.

Round-trip validation rejects unsupported versions, malformed timestamps and SHA values, duplicate task IDs, snapshot/cutoff inconsistencies, and patch fingerprint mismatches. Reviewer instructions explicitly state that labels and annotator assignments are absent and must be recorded only through the approved workflow. This packet is a preparation artifact, not evidence that annotation, adjudication, calibration, or pilot execution occurred.

## Human annotation ingestion and disagreement handling (2026-10-18)

The approved annotation CSV has no separate task identifier; the importer uses its documented shared `annotation_unit_id` as the workload task identifier and requires it to equal a generated task ID. [annotation_ingestion.py](../../../../src/driftwatch/annotation_ingestion.py) validates exact headers and rows through the existing CSV contract and adapter, preserves each original `EvidenceRelation`, records each submission's SHA-256 file fingerprint and declared guideline versions, and rejects unknown tasks, inconsistent search/bundle/evidence/assumption references, non-eligible temporal labels, duplicate annotation IDs, and duplicate reviewer/task submissions.

`AnnotationImportResult` compares each task as `AGREED`, `DISAGREEMENT`, or `MISSING_REVIEW`; disagreements and incomplete reviews enter a deterministic adjudication queue without labels being synthesized or selected by majority vote. Adjudication rows are validated against the registered `adjudication_template.csv` contract. Only an explicit valid `AGREED` or `RESOLVED_BY_ADJUDICATION` evidence-pair row produces a separate `FinalizedRelation`; original annotations remain unchanged. No unresolved comparison or unreviewed relation is passed to `aggregate_status()`. This is synthetic engineering verification only; no human or pilot annotation has occurred.

## Core domain contracts implemented (2026-10-18)

**Decision owner:** Project lead authorized the first tested engineering component within the existing protocol scope.  
**Decision status:** Implemented and verified; this does not authorize repository-content collection or pilot execution.

Implemented dependency-free typed Python contracts in [src/driftwatch/domain.py](../../../../src/driftwatch/domain.py) for assumption records, evidence artifacts, evidence-pair relations, search/retrieval outcomes, temporal eligibility, and evidence bundles. The contracts use the exact approved relation, aggregate-status, retrieval-outcome, temporal-eligibility, cutoff-basis, source-type, and temporal-basis vocabularies; preserve source provenance, snapshot/revision identifiers, timestamps, proxy-relative cutoffs, and relation traceability; reject invalid types, unsupported labels, missing required fields, naive timestamps, and inconsistent retrieval counts. JSON serialization/deserialization is supported for evidence bundles.

No aggregate-status computation, retrieval pipeline, LLM judgment, collection workflow, or external content transfer was implemented. In particular, `NO_EVIDENCE_FOUND`, `PARTIAL`, and `RETRIEVAL_FAILED` remain distinct and no outcome is converted into `CONTRADICTED`. The unresolved details identified by the data dictionary remain open, including final aggregation/adjudication semantics and source-specific rights/data handling.

Initial validation command: `PYTHONPATH=src python -m unittest discover -s tests -v` — 7 tests passed, 0 failed before the independent hardening review. The feasibility pilot remains `NOT STARTED`; preflight remains 6 PASS / 10 UNRESOLVED / 0 FAIL; M0 is unchanged.

## Independent domain-contract review and hardening (2026-10-18)

Three independent read-only reviews were performed for protocol conformance, test coverage, and Python engineering quality. Confirmed defects were fixed: enum values and ISO timestamps are normalized on construction; approved assumption atomicity/checkability fields and evidence-relation join fields are represented; SHA fields require 40 hexadecimal characters; bundle member types and cross-record case/bundle references are validated; and malformed deserialization shapes consistently raise `ValidationError`. No unsupported aggregation, adjudication, retrieval, or collection behavior was added.

The hardened validation command remains `PYTHONPATH=src python -m unittest discover -s tests -v` and now passes 11 tests with 0 failures. `python -m compileall -q src tests` and the documented package import check also pass. The reviews identified broader pilot-schema entities (repository frame, ADR sampling, assessments/adjudication, and funnel records) that remain outside this first component; they are not silently inferred or implemented here. The feasibility pilot remains `NOT STARTED`; preflight remains 6 PASS / 10 UNRESOLVED / 0 FAIL; M0 is unchanged.

## Conservative aggregate-status evaluator (2026-10-18)

The next bounded engineering milestone was selected after an architecture, contract/testing, and research-governance audit. The existing domain, adapter, and integrity layers had no transformation from validated evidence relations to the project's aggregate-status output, while retrieval, collection, benchmark, and rights gates remain unavailable. A pure evaluator was therefore implemented in [assessment.py](../../../../src/driftwatch/assessment.py) and exported through [__init__.py](../../../../src/driftwatch/__init__.py).

The versioned software rule `conservative-unanimous-v1` returns `SUPPORTED` only for nonempty, temporally eligible relations with unanimous `SUPPORTS` labels, completed searches with results, present search provenance, a known cutoff, and referenced evidence with known event time strictly after that cutoff. It returns `CONTRADICTED` under the analogous unanimous `CONTRADICTS` case. Empty search provenance is rejected by the bundle contract and returns `UNCERTAIN` if an invalidly reconstructed bundle reaches the evaluator. `NO_EVIDENCE_FOUND`, `RETRIEVAL_FAILED`, `PARTIAL`, `NOT_ATTEMPTED`, unknown or pre-cutoff evidence time, temporal uncertainty/ineligibility, `IRRELEVANT`, `INSUFFICIENT`, and mixed labels return `UNCERTAIN`. The evaluator does not mutate independent labels, infer contradiction from absence or retrieval failure, create assessment records, or claim calibrated sufficiency.

Focused tests cover decisive cases, missing search provenance rejection, cutoff consistency, late/unknown evidence time, all conservative uncertainty cases, order independence, and non-mutation. The complete suite passes 31/31 and compilation/import checks pass. This implementation is a verified synthetic software contract only; the annotation guideline's sufficiency rule still requires calibration before benchmark use. The pilot remains `NOT STARTED`, preflight remains 6 PASS / 10 UNRESOLVED / 0 FAIL, and M0 is unchanged.

## Finalized human evidence assessment bridge (2026-10-18)

The finalized-review boundary is now connected to the existing assessment engine through [finalized_assessment.py](../../../../src/driftwatch/finalized_assessment.py). The public `assess_finalized_relations` function accepts a validated annotation-import result, workload, candidate bundle, and explicit domain `Assumption` and `SearchOutcome` records. Requiring the latter two prevents the candidate bundle from fabricating case identity, retrieval outcome, or other assessment metadata that it does not contain.

Only `AGREED` or `RESOLVED_BY_ADJUDICATION` finalized relations are converted into a fresh `EvidenceBundle`. Materialized Git artifacts are mapped to `EvidenceArtifact` records using their commit revision, source reference, committer event time, and `COMMITTER_TIME` basis. Candidate/workload/search/bundle/snapshot/cutoff joins and evidence referential integrity are validated before `aggregate_status` runs. Original annotation records and rationales remain attached to the traceable result; finalized relations are not written back into source submissions.

The bridge invokes `conservative-unanimous-v1`. Missing reviews, unresolved disagreements, invalid or absent search outcomes, failed/partial retrieval, pre-cutoff or temporally unverifiable artifacts, mixed labels, and non-decisive relation labels cannot produce a decisive status. The evaluator's cutoff boundary was corrected so evidence strictly after the decision cutoff is eligible, matching discovery and workload semantics. This is synthetic engineering verification only and is not a calibration or scientific evaluation result. Pilot status remains `NOT STARTED`, preflight remains 6 PASS / 10 UNRESOLVED / 0 FAIL, and M0 is unchanged.

## Evidence provenance referential integrity (2026-10-18)

The bounded integrity validator now optionally accepts the existing `EvidenceArtifact` records and checks the documented provenance chain: each artifact references an existing search, each relation references an existing artifact, and relation/search/evidence `search_id` values agree. Search-attempt identifiers are unique within the supplied collection; evidence artifacts may be reused by multiple relations as permitted by the data dictionary, but conflicting search associations are reported. Existing search/annotation-only calls remain supported, and no assessment or research judgment is inferred.

Synthetic regression tests cover connected records, orphaned artifacts and relations, mismatched artifact/search identifiers, duplicate searches, permitted evidence reuse, and empty inputs. The full suite passes 33/33. Pilot status remains `NOT STARTED`, preflight remains 6 PASS / 10 UNRESOLVED / 0 FAIL, and M0 is unchanged.

## Complete pilot CSV contract registry (2026-10-18)

The template inventory contains 9 header-only pilot CSV files. The contract registry now covers all 9: repository frame, ADR sampling, assumption screening, evidence search outcomes, evidence provenance, evidence annotations, assumption assessments, adjudication, and pilot funnel. The four previously unregistered contracts were added using only the data dictionary's exact headers, optional-field semantics, controlled vocabularies, ISO date/timestamp requirements, nonnegative count rules, and 0-1 rate rule.

No CSV template was modified or populated. The complete suite passes 34/34, compilation and public import checks pass, and the pilot remains `NOT STARTED` with preflight `6 PASS / 10 UNRESOLVED / 0 FAIL`. Conditional/cross-field workflow rules that require joins or record context remain outside the scalar row validator and are not claimed as covered by this registry.

## Package-layout verification (2026-10-18)

The actual filesystem contains `src/driftwatch/__init__.py` and `src/driftwatch/domain.py`; it does not contain `src/driftwatch/init.py`. The documented `PYTHONPATH=src` import resolves to `src/driftwatch/__init__.py`. No package-layout correction or domain implementation change was needed.

## Decision update procedure

Add dated entries with decision owner, alternatives, rationale, evidence links, approval state, and consequences. Do not overwrite earlier decisions; record supersession. Update linked research/architecture documents and [PROJECT_STATUS.md](../../../../PROJECT_STATUS.md) when a decision changes a gate or evidence-backed status.
