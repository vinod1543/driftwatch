# DriftWatch Feasibility Pilot — Execution Plan

**Version:** 1.1 draft (operational details added 2026-10-18; not frozen)  
**Protocol decision:** M0 working defaults approved by the project lead on 2026-10-17; this version's operational elaborations await final review and external gates  
**Full pilot execution status:** NOT STARTED — no sample selection, screening, ADR-content collection, annotation, or evaluation has occurred.  
**Metadata-only discovery (2026-10-18):** PARTIAL. `gh auth status` succeeded. The seven exact queries were attempted, then the six initial rate-limited queries were retried sequentially after per-retry quota checks and reset waits. Five queries returned 1,000 results and reached the CLI limit; `filename:adr.md` also returned 1,000; `path:architecture/decisions` returned 926. Combined outputs contain 5,531 unique repository/path candidates across 3,179 repositories. Metadata succeeded for 3,159 repositories; 20 could not be resolved through GraphQL. Of the successfully queried repositories, 1,795 returned SPDX identifiers. GitHub CLI does not expose page totals or `incomplete_results`; candidate paths were not verified against captured trees. See [metadata-only output](../../data/pilot/metadata_discovery/2026-10-18/manifest.json). This does not start the full pilot or authorize ADR-content retrieval.  
**Purpose:** Operational checklist for running the approved exploratory feasibility pilot. This is not the full benchmark protocol and is not a claim of statistical power or representativeness.

## 1. Goal and decision to be informed

Determine whether a reproducibly selected set of public GitHub repositories contains enough clearly identifiable, checkable **explicit ADR assumptions** and temporally scoped subsequent repository evidence to justify designing a larger human-annotated benchmark.

The pilot does not evaluate DriftWatch model performance because no system is implemented. It does not estimate how common checkable assumptions are in all ADRs. It must report selection, exclusions, missingness, and repository-level concentration.

## 2. Project-lead-approved defaults

| Item | Approved working default | Constraint |
|---|---|---|
| Initial sample | Target 40 ADRs from approximately 10 public GitHub repositories; aim for at least 8 repositories and roughly 4 ADRs per repository where available | Feasibility sample only; not a representative or powered benchmark |
| Primary assumption population | Explicitly documented assumptions | Inferred assumptions are counted separately as secondary exploratory cases |
| Temporal cutoff | Use verified decision-adoption time if directly supported; otherwise use the first commit introducing the ADR as a clearly labelled proxy | Proxy-relative results must not be represented as proof that evidence arose after actual adoption |
| Evidence labels | `SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, `INSUFFICIENT` | Contradiction requires direct, scoped, temporally eligible evidence |
| Aggregate statuses | `SUPPORTED`, `CONTRADICTED`, `UNCERTAIN` | Missing evidence and retrieval failure do not mean contradiction |
| Independent annotation | At least two independent annotators for a prespecified, repository-diverse subset | Keep initial judgments, disagreement, and adjudication separate |
| External model processing | Disabled for the pilot by default | Do not send collected repository text to external LLMs until data rights, provider terms, privacy/security, and prompt-injection risks are checked and explicitly approved by the project lead |
| One expansion at most | One additional tranche of approximately 20 ADRs, only if Stage 1 is genuinely inconclusive under the predeclared decision rule | No repeated sampling until a favorable result appears |
| Full implementation | Conditional on feasibility, literature, and data-governance gates | This pilot does not authorize full application development |

These defaults are approved by the project lead for DriftWatch planning. They are not represented as institutional approval or as a validated scientific standard. Any material deviation must be logged before it is applied.

## 3. Candidate-frame strategy

### Preferred starting frame

Use the ADRMiner corpus/artifact as the first candidate-discovery frame **only after confirming that the specific artifact version is accessible, its repository references are usable, and its license/terms permit the intended screening and metadata use**. The corpus is a discovery frame, not ground truth for assumptions or evidence relationships.

### Fallback

If ADRMiner is unavailable, insufficiently documented, or unusable under its terms, the proposed fallback is the GitHub code-search procedure below. Its query set is predeclared but not protocol-frozen or legally cleared. The project lead authorized metadata-only discovery on 2026-10-18. All seven exact queries were attempted through `gh search code`, which uses GitHub's legacy code-search engine. The initial attempt for q01-q05 and q07 hit code-search API rate limits. Each was retried sequentially after checking `code_search` quota; the retries returned 1,000 results for q01-q04 and q07, and 926 for q05. q06 (`filename:adr.md`) returned 1,000 results on its original attempt. All 1,000-result queries are partial at the CLI limit; only q05 returned fewer than the cap. No file contents were requested. Combined output is a partial discovery frame, not a census or pilot sample. This limited authorization does not start the full pilot or authorize ADR-content retrieval. Do not mix frames invisibly.

Use the GitHub REST code-search endpoint (`GET https://api.github.com/search/code`) with `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2026-03-10` (the version shown by the official API documentation when checked 2026-10-18; recheck before execution), and `per_page=100`. The official [Search code REST documentation](https://docs.github.com/en/rest/search/search#search-code) states that each search returns at most 1,000 results and code search is authenticated/rate-limited; official [legacy code-search syntax documentation](https://docs.github.com/en/search-github/searching-on-github/searching-code) specifies `path`, `filename`, `extension`, and `in:path`. Path-scoped code searches require a search term, so execute each of these exact queries separately, in listed order:

```text
adr in:path path:docs/adr extension:md
adr in:path path:doc/adr extension:md
adr in:path path:adr extension:md
adr in:path path:docs/architecture/decisions extension:md
adr in:path path:architecture/decisions extension:md
filename:adr.md
filename:adr-001.md
```

The `path:` and `filename:` qualifiers are the predeclared ADR location/name patterns; the `adr in:path` term satisfies code-search syntax and searches the indexed path, not source content. Do not add queries after observing likely assumption or evidence outcomes. At the authorized search, record actual UTC start/completion times, exact query, endpoint, API version, authenticated account identifier (never token), page numbers, `total_count`, `incomplete_results`, response status, and rate-limit/error state. Request at most 100 results per page, follow all pages up to the documented 1,000-result ceiling per query, and preserve minimally necessary response metadata without requesting text-match snippets. If a query reaches the ceiling, reports incomplete results, or cannot be fully paginated, mark that query `PARTIAL`; do not infer absence or silently treat the candidate frame as complete. Preserve query responses and the normalized union only in the approved restricted study location after rights/privacy approval. Hash exact response bytes and the canonical frame export as described below. Record overlap and deduplicate repository candidates by lower-cased `owner/repository`; preserve all discovery queries for each candidate.

This is a discovery frame from GitHub's indexed code, not a complete census. Per the official code-search documentation, only default-branch code is indexed; archived repositories are not searchable; forks are indexed only under stated activity/star conditions; files at or above the documented size limit and repositories at or above the file-count limit may be omitted; and only repositories with recent activity or recent search-result presence are searchable. Record these known coverage limits and query date. At execution, verify current documentation and account/rate-limit behavior again. If the limits prevent a reproducible, adequately broad frame, stop before sampling and report the frame limitation under M0; do not supplement with ad hoc searches or silently alter eligibility.

This fallback strategy requires live verification at execution that GitHub still supports the endpoint/qualifiers and that access terms permit the planned use. If query syntax, endpoint behavior, or pagination differs, stop before sampling, document the observed limitation, and obtain approval for a dated protocol amendment; do not improvise a replacement query set.

### Repository eligibility

A repository may enter the frame if it is public and accessible, has inspectable version history, contains at least one ADR or clearly ADR-like decision record, and has sufficient history after the candidate ADR's operational cutoff to search for later artifacts. Prefer canonical repositories; detect and record forks, mirrors, duplicates, and archived/inaccessible candidates. Do not exclude a repository because its later evidence does not support the assumption.

For the pilot, require a minimum six-month opportunity window between the operational ADR-record cutoff and the repository snapshot for primary sampled ADRs where feasible. This is a scope rule to provide a reasonable opportunity to observe evolution, not a claim that six months is theoretically sufficient. Record any ADR that cannot meet this rule separately rather than silently dropping it.

## 4. Reproducible sampling procedure

1. **Freeze this protocol before searching.** Record protocol version and the numeric random seed `20261017`. Do not change the seed after seeing evidence outcomes.
2. **Build the candidate frame.** Record source, exact query/date, candidate repository URL/ID, primary language/ecosystem when available, access status, and duplicate/fork relationships. Save the raw response-page hashes and a hash of the final candidate-frame export. For the GitHub fallback, use the exact separately paginated queries in Section 3.
3. **Apply eligibility without reviewing whether a decision was later vindicated.** Record every inclusion/exclusion and a controlled reason.
4. **Select approximately 10 repositories.** Use the deterministic SHA-256 ranking defined below. Where the frame has multiple non-null primary-language/ecosystem strata, take the highest-ranked repository from each stratum in deterministic stratum-rank order, up to the target, then fill remaining places by the global repository rank. If the frame cannot support this diversity step, use the global rank only and record why; do not invent strata or outcome-based quotas. Report the observed ecosystem distribution and rank/order for every eligible repository.
5. **Enumerate eligible ADRs in each selected repository.** Record each path, revision, first-introducing commit, date basis, and eligibility. Do not inspect later evidence to choose ADRs.
6. **Select roughly four ADRs per repository.** Apply the chronological bands and deterministic interleaving rule below. Keep the ADR candidate list, unsampled IDs, seed, rank, and selection result. Avoid selecting solely on ADR quality or apparent outcomes.
7. **Handle shortfall prospectively.** If a selected repository has fewer than four eligible ADRs, record the shortfall and take the next repository from the pre-generated deterministic ranked order, preferably within the same broad stratum if feasible. Continue until approximately 40 ADRs are selected or the frame is exhausted. Aim to retain at least eight repositories; if that cannot be achieved, report it and apply the decision rule rather than improvising.
8. **Freeze each repository snapshot.** At collection start, record UTC capture time, HEAD commit SHA, repository URL/ID, API/source versions, and any incomplete history. All search results must be reproducible relative to that snapshot where possible.

### Deterministic ranking and stable identifiers

Use SHA-256 ranking rather than a language-specific pseudorandom-number generator. The seed remains the approved decimal string `20261017`. Normalize repository keys as lower-case `owner/repository`; normalize ADR paths to Unicode NFC with `/` separators and preserve their case. For each selection stage, calculate:

```text
rank = SHA256(UTF8("DriftWatch-M0-v1\0" + stage + "\0" + "20261017" + "\0" + stable_key))
```

Sort by the 32-byte digest in ascending byte/hex order, then by the normalized stable key as a tie-breaker. For repository selection, `stage` is `repository` and `stable_key` is `owner/repository`; retain the full global ranked list. For a non-null primary-language/ecosystem stratum, rank the stratum key with `stage = ecosystem` and `stable_key = <normalized stratum>`; order strata by that rank, and take each stratum's highest-ranked eligible repository once before filling any remaining target places by the global repository rank. The diversity step is only applied when metadata provides at least two identifiable strata and does not impose ecosystem quotas beyond one first-pass slot per represented stratum. For ADR selection, `stage` is `adr:<lower-case owner/repository>` and `stable_key` is `<NFC repository-relative path>\0<first-introducing commit SHA>`.

For each selected repository, sort eligible ADRs by first-introducing commit timestamp in UTC, then normalized path, then introducing SHA. Divide that ordered list into three contiguous near-equal bands (older, middle, newer): for `n` records, let `q, r = divmod(n, 3)` and assign `q+1` to each of the first `r` bands and `q` to the remaining bands. Within each band, order by the ADR-stage SHA-256 rank. Select by cycling oldest, middle, newest, skipping exhausted bands, until four are selected or the frame is exhausted. If first-introducing time is unknown, it cannot be placed in a date band; record the reason and keep it out of the date-banded primary draw unless the approved protocol's existing shortfall handling is invoked and documented. Do not use later evidence, assumption clarity, or likely status in ranking.

Use stable study keys without personal names or secrets: `repository_id = gh:<lower-case owner/repository>`; `adr_id = <repository_id>:<NFC path>@<first-introducing commit SHA>`. Other identifiers are deterministic within their documented parent scope and must not encode identities. Keep excluded candidates in the frame with an exclusion reason; never delete a candidate row to simplify the draw.

### Frame export and SHA-256 manifest

The frame export is UTF-8 CSV with a single header row and LF line endings, columns in the [Pilot Data Dictionary](PILOT_DATA_DICTIONARY.md) order, rows sorted by `repository_id` then `canonical_url`, and RFC 4180 quoting. Hash the exact exported bytes with SHA-256; retain the export hash, byte length, creation UTC time, query-page response hashes, and tool/API version in the restricted run record. Do not hash a spreadsheet rendering or a reserialized copy.

After all external decisions are recorded and the project lead approves final freeze, create a canonical UTF-8 JSON manifest (no BOM, LF line ending, sorted object keys, compact JSON separators). Include protocol version, freeze UTC timestamp, seed, and a lexicographically path-sorted array of `{path, sha256, byte_length}` entries. Hash raw file bytes without newline conversion for each of: `docs/planning/M0_DECISION_RECORD.md`, this execution plan, `docs/research/PILOT_RUNBOOK.md`, `docs/research/PILOT_DATA_DICTIONARY.md`, `docs/research/ANNOTATION_GUIDELINES.md`, and all CSV headers under `data/pilot/templates/`. The manifest excludes itself, the preflight checklist, status, and decision log: those are the gate/record of the freeze and changing them must not alter the protocol payload hash. Compute the aggregate protocol hash as SHA-256 of the exact canonical manifest bytes. Record manifest bytes/hash, each component path/hash, generator/runtime version, and freeze UTC timestamp in the preflight checklist and dated decision log before the first candidate search. Any later protocol-input edit requires a new version and manifest before work resumes; retain the old manifest rather than overwriting its record. Until then, there is no frozen protocol hash.

## 5. Temporal and source rules

### Repository and artifact provenance

For each repository, preserve canonical URL and GitHub repository ID, discovery source/query/date, fork/upstream/duplicate determination, default branch at capture, full snapshot commit SHA, tree SHA where available, UTC capture time, GitHub API version/tool version, and whether history is shallow, incomplete, or unavailable. Pin ADR source text to the first introducing commit or closest reconstructable revision; retain its path, blob SHA, introducing commit SHA, commit parent/reachability, author and committer timestamps, and the method used to identify that first introduction.

For every evidence artifact, retain source type, stable URL/native ID, immutable commit/blob/revision SHA where available, relevant path/span locator, source-specific creation/update/merge/event timestamps and their basis, retrieval UTC timestamp, snapshot cutoff, API/tool/version, and retrieval outcome. Hash retrieved content only when retaining the content is permitted. Do not treat a content hash as a substitute for a source license or as proof of event time.

If content changes between searches, preserve each permitted revision separately and note which version was assessed. If an artifact is deleted or inaccessible, record its known stable ID/URL and the attempted retrieval, timestamp, and failure reason; use the appropriate `RETRIEVAL_FAILED` or `PARTIAL` outcome. Do not replace it with a current lookalike. If a commit/blob is unavailable, a source is truncated, a history is shallow, or a mutable issue/PR's relevant pre-cutoff state cannot be reconstructed, record the missingness/version uncertainty and mark chronology `TEMPORALLY_UNCERTAIN` where ordering or content-at-cutoff cannot be established. Retrieval time is never event time. Keep negative search results scoped to the exact completed query and source window.

### Data handling proposal (not clearance)

Proposed minimum handling, subject to institutional review and approval before acquisition:

- Store any permitted raw repository material and working frame only on an institution-approved, encrypted local device or restricted institutional storage with named individual accounts, MFA, automatic screen lock, and access logging. Do not place collected content in a public repository, personal cloud drive, unapproved OneDrive/sync folder, notebook service, or external LLM.
- Use four role-based accounts: project lead/data custodian, annotator A, annotator B, and adjudicator. The custodian controls raw-source access and frame exports; annotators receive only their assigned, minimized evidence bundles and cannot see each other's labels; the adjudicator receives both locked records after independent annotation. Access changes are logged. Names/usernames are excluded unless essential; use study pseudonyms, omit unrelated profile data, and do not collect secrets. If secrets or sensitive personal content are encountered, do not copy them; stop work on that artifact, restrict/delete any accidental capture under the approved incident procedure, and notify the custodian.
- Retain no more source text than needed for review and annotation. Proposed deletion point: securely delete local clones, raw API bodies, and working text extracts within 30 days after the adjudicated pilot report/decision, whichever occurs first, unless the institution requires a different approved schedule or an unresolved audit need is documented. Retain only approved minimal provenance, URLs/revision identifiers, hashes, decisions, and annotations under the institution's approved retention schedule. No deletion or longer retention is authorized by this proposal alone.
- Do not publish or redistribute ADRMiner's pickle/corpus, repository snapshots, full ADRs, issue/PR bodies, or substantial source excerpts. Publish only the methods, aggregate results, and minimal quotations/locators that have been cleared for the particular source and purpose. If quotation/release rights are uncertain, omit text and provide a permitted stable locator/hash or paraphrase that does not expose protected or personal content.
- External-LLM processing stays disabled under M0. Any exception requires the stipulated rights, provider terms/retention, privacy/security, and prompt-injection review plus explicit project-lead approval before any text is transmitted.

The four-role access model, storage location, retention interval, release limits, and incident procedure remain proposals until accepted by the institution/project lead and any applicable source/platform requirements are reviewed. No legal, ethics, or privacy clearance is implied.

### ADR text and cutoff

- Preserve the ADR text from its first introducing revision (or the closest reconstructable initial version) for primary assumption identification, to avoid using later edits as if they existed originally.
- Record the actual decision-adoption time only when a source supports it. Otherwise record `decision_adoption_time = unknown` and use `adr_first_commit_time` as an operational proxy.
- Label every proxy-timed case as `PROXY_RELATIVE`. Do not state that an artifact necessarily postdates actual decision adoption in such cases.
- Record later ADR revisions separately. An assumption first added in a later revision must not be silently attributed to the original ADR state.

### Subsequent evidence sources

Search only declared and accessible sources in the frozen scope, including commits, pull requests, issues/comments, source-code changes, configuration, documentation, and tests. For each artifact preserve a stable ID/URL, revision when available, source type, relevant exact span, timestamps, and retrieval outcome.

Use source-specific time fields rather than a single `date`:

- Commits: committer timestamp as primary event proxy; preserve author timestamp and parent/reachability information too.
- Issue/PR/discussion comments: comment creation time.
- PRs: creation time, update time, merge time, and body/comment history where available. If a pre-cutoff item was materially edited after cutoff but the relevant version cannot be reconstructed, mark chronology/content-version uncertainty.
- Source, configuration, test, or documentation changes: identify the commit that introduced or materially modified the relevant span/state. Current HEAD content alone is not enough to establish when the relevant claim first became true.
- All artifacts: keep event time, commit/author time, retrieval time, and snapshot time distinct.

The observation end is the frozen repository snapshot/collection time. Exclude artifacts not available within the declared snapshot. Preserve ambiguous chronology as uncertain; do not use retrieval time as event time.

## 6. Screening and evidence workflow

For each of the approximately 40 selected ADRs:

1. Confirm it is an ADR-like record of an architectural decision; record the basis.
2. Identify explicit assumptions only for the primary analysis. Quote the exact source span.
3. Split compound claims into atomic assumptions only when meaning is preserved. Record every transformation.
4. Before searching later evidence, judge checkability: the claim must be atomic, scoped, have an observable implication, and have a plausible source in the declared repository/time window.
5. Record inferred assumptions separately, with rationale citations; do not mix them into the primary explicit-assumption funnel.
6. For each checkable explicit assumption, search the predeclared artifact classes after its cutoff and before the frozen snapshot. Record search scope, query/paths, API/tool/version, result IDs, access limitations, and completion state.
7. Keep `NO_EVIDENCE_FOUND` distinct from `RETRIEVAL_FAILED`, `PARTIAL`, `NOT_ATTEMPTED`, and inaccessible/deleted source states.
8. Collect exact evidence spans and relevant context. Do not label status based on an LLM explanation or similarity score alone.
9. Preserve all excluded or ambiguous cases and reasons in the funnel. Do not remove difficult cases after seeing likely labels.

Use the canonical retrieval-outcome values in the [Pilot Data Dictionary](PILOT_DATA_DICTIONARY.md): `COMPLETED_WITH_RESULTS`, `NO_EVIDENCE_FOUND`, `PARTIAL`, `RETRIEVAL_FAILED`, and `NOT_ATTEMPTED`. These are search outcomes, never evidence-pair labels.

## 7. Annotation plan

### Prespecified double-annotation subset

Before labels or model outputs are reviewed, select at least 20 assumption-level evidence bundles for independent annotation; annotate all eligible bundles if fewer than 20 exist. Use a reproducible selection and ensure repository diversity. Include distinct evidence situations where available. If there are completed searches with no candidate evidence, include a separately identified small no-evidence control subset (target up to five cases if available) to test conservative `UNCERTAIN` handling; do not count these as evidence-bearing stage-five cases.

After eligible real assumption/evidence bundles exist, select the double-annotation subset before annotators see any labels or system predictions. Rank each bundle with the same SHA-256 formula, using `stage = double-annotation` and stable key `<repository_id>\0<case_id>\0<evidence_bundle_id>`. Within each repository sort by digest, then stable key. Order repositories by their already-calculated repository rank. Select one highest-ranked bundle from each repository in that order, then cycle the same repository order taking the next ranked bundle from each until reaching at least 20 bundles or exhausting all eligible bundles. This provides repository spread without changing the approved minimum, requiring artificial quotas, or inspecting outcomes. If fewer than 20 eligible bundles exist, double-annotate all.

For the separate completed-no-evidence control, rank eligible completed `NO_EVIDENCE_FOUND` bundles with `stage = no-evidence-control` and the same stable-key construction; take at most five in digest order. Keep these controls separate from the evidence-bearing funnel and report the number available. Do not label a partial, failed, or unattempted search as a completed no-evidence case.

Two annotators independently assess the source context, assumption identity/checkability, evidence eligibility, pair relations, and aggregate status using a frozen guideline version. They must not see each other's initial judgments or any system prediction during independent annotation. A third team member or a designated adjudicator records resolution, rationale, and guideline changes. Keep both original labels; if evidence cannot resolve a disagreement, preserve ambiguity rather than force consensus.

Report raw agreement, label prevalence, per-label confusion, and suitable chance-corrected agreement (Cohen's kappa where appropriate and a prevalence-robust measure such as Gwet's AC1 as a complement). With a small pilot, treat these as descriptive calibration results, not a definitive reliability claim. Do not set an arbitrary universal kappa pass threshold after inspecting the data.

## 8. Required outputs (empty templates only until collection begins)

Before authorization to collect data, the files under [`data/pilot/templates/`](../../data/pilot/templates/) are blank schemas only. Their exact headers, record grains, fields, controlled values, blank semantics, and join rules are defined once in the [Pilot Data Dictionary](PILOT_DATA_DICTIONARY.md). The dictionary supersedes any earlier illustrative header lists in this plan.

The current templates cover the repository frame, ADR sampling, assumption screening, search outcomes, evidence provenance, evidence-pair annotations, aggregate assessments, adjudication workflow, and funnel. Preserve exclusions and protocol deviations in the designated reason/notes fields or a separately versioned report; do not add untracked vocabularies. The pilot report should include method, full funnel, exclusions, repository concentration, annotation feasibility, temporal uncertainty, access/privacy constraints, deviations, and proceed/expand/revise/stop recommendation.

Use stable IDs; never place credentials or tokens in these files. Preserve lawful source links/hashes rather than bulk-copying content where reuse rights are unclear.

## 9. Feasibility decision rule

Apply the rule only after the initial sample is screened, and report counts as well as proportions. Percentages are contextual indicators, not standalone gates.

### Proceed to full benchmark design (not full implementation automatically)

Recommend proceeding if all are true:

- At least 10 independently annotatable assumption-level cases across at least 5 repositories.
- At least two annotators can apply the draft rules to the prespecified subset and disagreements can be analyzed/adjudicated without pervasive dependence on facts unavailable in the declared evidence scope.
- Repository snapshots/evidence can be accessed and reproduced sufficiently for the task.
- No unresolved data-rights, privacy, security, or retention blocker.
- Literature review still supports a meaningful, bounded research question.

This is a practical project gate only. It does not establish statistical power, population representativeness, a usable final benchmark size, system reliability, or novelty.

### Expand once (only if genuinely inconclusive)

Permit one approximately 20-ADR expansion only when the initial outcome is neither a clear proceed nor a clear revise/stop, for example:

- 5–9 independently annotatable cases across at least 3 repositories; or
- 10 or more cases but insufficient repository breadth, where the predeclared candidate frame contains suitable underrepresented repositories; or
- a documented frame/availability shortfall that can be corrected without selecting ADRs by outcome.

Before expansion, record the reason, new selection list/order, seed or continuation rule, and the question the expansion is intended to resolve. Do not look at contradiction/support outcomes to select additional cases. Do not expand to fix irreducible annotation disagreement, legal/ethical blockers, or fundamentally uncheckable claims.

### Revise scope or stop

Recommend revising or stopping full implementation when there are fewer than five independently annotatable cases across fewer than three repositories after the initial sample, evidence cannot be collected reproducibly, assumption/checkability judgments are irreducibly ambiguous, or data handling cannot be made responsible. A clear no-go must not trigger repeated expansions until a favorable result appears.

If thresholds are narrowly missed for a reason not covered above, document the exception and make a single explicit judgment, including alternatives and limitations, in the decision log. Do not change thresholds post hoc and then describe them as predeclared.

## 10. What the pilot cannot establish

The pilot cannot establish that DriftWatch is novel, that a full dataset will be sufficiently powered, that automated assessments are accurate, that findings generalize to all ADRs, or that a contradicted assumption makes a decision wrong. Those questions require literature verification, a larger and separately designed benchmark, human ground truth, and actual experiments.

## 11. Pre-flight checklist before any data collection

- [ ] This plan and the linked annotation rules are saved in the repository and assigned a version.
- [ ] Candidate-frame source, query, date, license/terms and fallback are documented.
- [ ] Random seed `20261017` and ADR selection procedure are frozen.
- [ ] Decision-time and artifact-specific timestamp rules are frozen.
- [ ] Explicit/inferred policy and checkability criteria are frozen.
- [ ] Evidence-search scope and observation end/snapshot rules are frozen.
- [ ] The independent-annotation subset selection rule and annotator roles are assigned.
- [ ] The no-evidence control procedure is specified.
- [ ] Thresholds and one-expansion rule are frozen before screening.
- [ ] Data minimization, retention, access, release and external-LLM restrictions are recorded.
- [ ] A dated protocol hash/version is recorded before the first screening action.

Until these checks are complete, do not begin screening or collect repository data.
