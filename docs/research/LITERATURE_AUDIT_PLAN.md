# Literature Audit Plan

**Document state:** Search and verification protocol with a partially completed targeted first pass. The audit is not exhaustive and remains in progress.

## Evidence and status

- **Confirmed:** The targeted first pass and dated follow-ups, including the project-lead v2 addendum, [independent close-match audit](../archive/2026-11-03/research/DRIFTWATCH_INDEPENDENT_CLOSE_MATCH_AUDIT_2026-10-18.md), post-integration review, and [independent primary-source comparison memo](../archive/2026-11-03/research/DRIFTWATCH_PRIMARY_SOURCE_COMPARISON_2026-10-18.md), are recorded in [LITERATURE_SEARCH_LOG.md](LITERATURE_SEARCH_LOG.md) and compared in [RELATED_WORK_MATRIX.md](<RELATED_WORK_MATRIX.md>). This integration read the local memo but did not independently reopen its linked external sources; verification depth remains source-specific and is stated per entry.
- **Proposed:** The search, screening, verification, and comparison process below.
- **Open:** Systematic coverage across indexes and venues, complete backward/forward citation chasing, second-reviewer screening, and full-text comparisons for all close matches.
- **Project-lead decision (2026-10-17):** M0 pilot working defaults are approved; the pilot remains not started pending execution pre-flight and data-handling readiness.
- **Open:** Remaining search scope and second-reviewer coverage before treating the audit as sufficient to freeze a contribution; further literature review must support a bounded question before full benchmark design.
- **Implemented / verified / evaluated:** The targeted first pass and dated follow-ups are partially completed. Earlier follow-ups added limited aggregator checks; dated memos report varying publisher-abstract, accessible full-text/preprint, conference-metadata, institutional-record, and artifact/README checks. This integration read the new local memo but did not reopen its linked sources. The audit is not complete and novelty remains **UNRESOLVED**. Do not promote abstract/record-level claims to full-text-verified findings.

## Audit objective

Identify the closest research papers and existing systems to the proposed task: extracting or representing ADR assumptions, linking them to evolving repository evidence, assessing whether evidence supports or contradicts assumptions, and evaluating reliability. The audit informs scope and contribution; it must not be reverse-engineered to justify a novelty claim.

## Current synthesis (first pass plus limited follow-up through 2026-10-18)

The targeted audit identifies established prior work on architectural-assumption recovery, documentation, tracing, evolution, evaluation, maintenance, assumption identification/extraction, and validity categories. The independent close-match audit reports full-text HTML inspection for AssuEval, Assumption Miner, and Yang et al. (2021): AssuEval's balanced `SCA`/`PA`/`NA` dataset and identification metrics are not later-evidence relations; Assumption Miner includes GitHub assumption extraction and temporal organization; Yang et al. (2021) studies assumption-level validity categories. This integration additionally read a local primary-source comparison memo that identifies generic provenance graphs, support/refute/unknown outcomes, ADR conformance, and temporal/memory validity as prior art. Its new STALE, MemConflict, and All-Mem summaries are not independently verified against their linked papers here. Source depth and the no-reopening limit are recorded per entry in the matrix/log. None of these concepts is claimed as DriftWatch novelty.

ADR conformance/violation detection is a close but distinct task: Su et al. classify code compliance (`Compliant`, `Not Compliant`, `Code Is Insufficient to Answer`), while the Lucena et al. ECSA study generates ArchUnit tests from design comments. ADRMiner analyzes ADR corpora and template/content classification using latest ADR versions rather than historical evidence assessment. Gilda & Gilda, PACMI, ATime, Context Rot, STALE, MemConflict, and All-Mem challenge broad novelty around temporal validity, provenance, temporal contamination, staleness, and memory conflict. ARC is a real public assumption/decision-management CLI, but its documented `validate`/`invalidate` commands do not by themselves establish automated later-artifact evidence classification. All claims remain qualified to the reported inspection depth; see matrix and log.

The revised candidate question is provisional:

> For explicitly documented, checkable assumptions in ADRs, how reliably can methods retrieve repository artifacts eligible under a declared historical cutoff and classify artifact-level evidence relationships, and what measurable effect do temporal filtering and explicit abstention have on the precision and coverage of resulting assumption assessments?

The research unit is a frozen explicit assumption, a temporally eligible later artifact/evidence span, its artifact-level relation, and a separate aggregate assumption status. This question is not a novelty claim. A reusable public benchmark remains conditional on enough real cases, workable independent annotator agreement, reproducible time/provenance, and data rights permitting release. Assumption extraction, validity categories, temporal organization, provenance graphs, generic support/refute/unknown outcomes, and ADR conformance are prior art, not individual novelty claims. No evidence candidate, retrieval failure, or ambiguous timestamp implies contradiction; an assumption contradicted by specified evidence does not establish that its architectural decision was wrong. Close full-text comparison, backward/forward citation chasing, and independent second-reviewer screening remain necessary; no novelty conclusion is supported.

The audit remains **IN PROGRESS** and novelty **UNRESOLVED**. Searches remain targeted, not exhaustive. Direct full-text comparison, backward/forward citation chasing, independent second-reviewer screening, and code/artifact inspection for close neighbors including AssuEval, Assumption Miner, Yang et al. (2021), Su et al., Gilda & Gilda, PACMI, Sentinel, Context Rot, ARC, and architecture-test generation remain required; the STALE, MemConflict, and All-Mem details in the new memo have not been independently checked against those papers here. ADRMiner's approximately 300 versus 547/approximately 550 repository/project counts remain unreconciled pending full-text methods review. Zenodo records/version identifiers `20735795`, `20787572`, and `20787585` must be checked against official metadata; no canonical/latest-record relation is established by this integration. Dataset rights, temporal-history reconstruction, and benchmark feasibility have not been established. The project lead approved M0 working defaults on 2026-10-17; the pilot remains **NOT STARTED**, pending its [execution-plan pre-flight](PILOT_EXECUTION_PLAN.md), including confirmation of source terms and data-handling readiness. No pilot data or experiment was produced by this literature-document integration.

## Search themes and candidate query concepts

Search combinations, record exact query/date/database:

1. ADR / architectural decision records + assumption, rationale, evolution, validation, mining.
2. Software architecture decision knowledge + traceability, rationale, evidence, history.
3. Architecture conformance, architecture drift, erosion + repository mining, change history.
4. Requirements/decision traceability + commits, pull requests, issue links, evidence retrieval.
5. Software repository mining + claims, hypotheses, assumptions, decision rationale.
6. Evidence-grounded NLP / information retrieval / language models + software engineering artifacts.
7. Human annotation, reliability, and benchmarks for software architecture or repository artifacts.

Use backward and forward citation searching from close matches. Candidate sources include scholarly indexes and publisher proceedings/journals relevant to software engineering, empirical software engineering, software architecture, and mining software repositories. Record what was searched; do not assume an index is exhaustive.

## Inclusion criteria

- Peer-reviewed research, preprints clearly labeled as such, or a maintained system with inspectable documentation/source relevant to the research question.
- Directly studies at least one of: ADR analysis; architectural decisions and rationale; architecture evolution/conformance/drift; software traceability; evidence retrieval or classification over repository artifacts; human reliability/benchmarking for these tasks.
- Provides enough accessible content to extract task, data, methods, evaluation, limitations, and publication status.
- English-language for the initial audit unless team-approved expansion is feasible.

## Exclusion criteria

- Search duplicates, unrelated use of “decision” or “assumption,” marketing material without technical detail, or inaccessible abstracts with no verifiable full text.
- Work whose task has no meaningful relation to the proposed problem after full-text screening.
- Unverified bibliographic snippets as evidence for claims.
- Repositories or product pages without a maintained artifact or sufficiently documented behavior (record separately as leads, not papers).

## Search and screening procedure

1. Freeze a dated protocol version and query log.
2. Search selected indexes and venue proceedings; export citations and deduplicate by DOI/title/authors.
3. Screen title/abstract against criteria; retain exclusion reason.
4. Retrieve full text for candidates and screen methods/results/limitations.
5. Perform backward/forward citation chasing for included close matches; log the seed and each search.
6. Independently screen a subset with a second reviewer; resolve disagreements and report the procedure.
7. Verify metadata and content before citing. Preserve a verification record and version/date.
8. Update the comparison matrix and write a bounded synthesis; state search limitations.

## Paper-verification requirements

For every cited paper, verify title, authors, year, venue/publication status, and DOI or stable publisher/preprint URL against a primary publisher, proceedings, DOI registry, or author-hosted manuscript. Inspect the actual paper text—not search snippets—to verify every attributed method, dataset, and finding. Distinguish published, accepted, preprint, and technical report. Store access date and exact supporting section/page. If any field or claim cannot be confirmed, mark it **unverified** and do not use it as established related-work evidence.

## Seed references and current verification status

The following names were initially treated as unverified search leads. The targeted first pass has since located and inspected material for each, but verification depth differs; consult the matrix and search log before using any specific claim. A reference is not a fully verified method/result source merely because its metadata or abstract was found.

| Candidate as supplied | Verification status | Permitted use / remaining check |
|---|---|---|
| Gilda & Gilda (2026) | arXiv full text and identifier inspected; a position/framework paper. Status is preprint-level as recorded in the matrix; not an evaluated production system. | Cite only with preprint status and the scope/limits recorded in the matrix; further comparative analysis remains. |
| Su et al. (2026) | Full arXiv text and conference metadata inspected; publisher DOI recorded in the matrix. | Cite for the specific ADR conformance/violation task and details checked; complete independent full-text comparison remains. |
| Palermo et al. (2026) | Official ECSA 2026 Springer chapter record, arXiv full text, and ADRMiner artifact inspected, as recorded in the matrix. | Cite with verified proceedings metadata; distinguish paper claims from artifact properties and verify any reuse/licensing conditions separately. |

Verification labels in this plan follow the matrix: primary metadata/content inspection, abstract/record-level inspection, or unverified. The search log preserves the sequence of searches and corrections. This seed list is not a completed literature search and does not imply that these are the only or closest relevant works.

## Related-work matrix and search log

The detailed comparison and per-entry verification statuses are maintained in [RELATED_WORK_MATRIX.md](<RELATED_WORK_MATRIX.md>). The dated queries, source routes, screening notes, and follow-up status are maintained in [LITERATURE_SEARCH_LOG.md](LITERATURE_SEARCH_LOG.md). These are current first-pass artifacts, not completed audit outputs: gaps and further work are recorded in both documents.

## Outputs and completion criteria

Deliver a reproducible search log, deduplicated candidate bibliography, inclusion/exclusion log, completed matrix with verified entries, and a synthesis that identifies overlap, differences, and remaining uncertainty. Completion requires checking primary metadata and relevant full text for every citation used in the argument. Completion does not itself prove novelty; contribution claims remain conditional on the evidence.

## Current audit artifacts

- Comparison and verification-depth record: [RELATED_WORK_MATRIX.md](<RELATED_WORK_MATRIX.md>).
- Dated query/source/screening trail: [LITERATURE_SEARCH_LOG.md](LITERATURE_SEARCH_LOG.md).
- Exploratory pilot recommendation and limits: [FEASIBILITY_DECISION_MEMO.md](../archive/2026-11-03/research/FEASIBILITY_DECISION_MEMO.md).

These artifacts document a targeted first pass only. The audit is not complete. M0 working defaults are approved by the project lead, but pilot execution remains subject to the operational pre-flight and data-handling readiness checks; the research contribution remains unresolved.
