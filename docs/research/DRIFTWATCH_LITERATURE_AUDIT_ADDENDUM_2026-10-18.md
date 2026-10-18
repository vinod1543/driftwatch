# DriftWatch Literature Audit Addendum — 2026-10-18

**Status:** Targeted external-source verification update. This is not an exhaustive systematic review and does not establish novelty.

## Scope and basis

This addendum supplements the existing `LITERATURE_AUDIT_PLAN.md`, `LITERATURE_SEARCH_LOG.md`, `RELATED_WORK_MATRIX (1).md`, and `RESEARCH_SPECIFICATION.md`, which describe a targeted first pass as of 2026-10-17. New findings below were checked against publisher, conference, author-hosted full-text, or institutional research records where available. Some entries are still abstract/metadata-level; do not represent those as fully compared methods.

## Important omissions found in the current matrix

### 1. Self-Claimed Assumptions in Deep Learning Frameworks: An Exploratory Study (Yang, Liang, Fu & Li, EASE 2021)

- **Primary record:** https://doi.org/10.1145/3463274.3463333
- **Accessible full text:** https://arxiv.org/abs/2104.14208
- **What it did:** Manually identified 3,084 self-claimed assumptions in code comments from nine deep-learning framework repositories and classified them by content and validity. The paper distinguishes `Valid`, `Invalid`, `Conditional`, and `Unknown` assumptions.
- **Why it matters:** Assumption validity categories, explicit-assumption analysis, repository-based assumption datasets, and unknown/conditional status are prior art. Do not claim those concepts or a validity label taxonomy as novel.
- **Potential distinction:** This study analyzes SCAs found in code comments and characterizes their validity and impact; it does not, based on inspected sections, present DriftWatch's proposed ADR-record-cutoff protocol with per-evidence relation labels, temporally eligible later artifacts, provenance-preserving evidence bundles, and an evaluated retrieval/classification pipeline. Verify the full method and data annotations before claiming this difference.

### 2. An Exploratory Study on Automatic Identification of Assumptions in the Development of Deep Learning Frameworks (Yang, Liang & Ma, *Science of Computer Programming*, 2025)

- **Publisher record:** https://doi.org/10.1016/j.scico.2024.103218
- **Preprint/full text:** https://arxiv.org/abs/2401.03653
- **What it did:** Introduced/evaluated AssuEval, a 15,354-item dataset built from TensorFlow and Keras commits, pull requests, and issues. Its three equal-sized groups are self-claimed assumptions (SCA), potential assumptions (PA), and non-assumptions (NA); it evaluates automated assumption-identification models.
- **Why it matters:** Automatic assumption identification from GitHub artifacts and a substantial labeled assumption dataset already exist. This is a major omission from the current related-work matrix. Assumption extraction should be treated as a component/baseline, not the main novelty claim.
- **Potential distinction:** The task is assumption detection/classification, not a time-scoped benchmark of whether later eligible repository evidence supports or contradicts an explicitly recorded ADR assumption. Confirm this distinction with the full method and dataset schema.

### 3. Automatic Identification and Extraction of Assumptions on GitHub (Yang, Ma, Liang & Liu, 2023 preprint/tool paper)

- **Preprint:** https://arxiv.org/abs/2303.06822
- **Replication/deployment artifact DOI linked from the paper:** https://doi.org/10.5281/zenodo.7725115
- **What it did:** Presented Assumption Miner, a tool that collects GitHub artifacts (including commits, pull requests, and issues) and identifies/extracts self-claimed and potential assumptions.
- **Why it matters:** There is already a software tool for repository-based assumption extraction; avoid presenting DriftWatch as the first repository assumption-mining tool. Verify current availability, implementation status, exact evaluation, and artifact license before deciding whether it can be a comparison baseline.

### 4. Automatic Identification of Assumptions from the Hibernate Developer Mailing List (Li et al., APSEC 2019)

- **Institutional/publisher-linked record:** https://doi.org/10.1109/APSEC48747.2019.00060
- **Institutional full-text record:** https://research.rug.nl/en/publications/automatic-identification-of-assumptions-from-the-hibernate-develo/
- **What it did:** Evaluated seven classifiers on a dataset of 400 assumption and 400 non-assumption sentences from the Hibernate developer mailing list; the reported SVM F1 score was 0.819.
- **Why it matters:** Automated assumption-identification baselines have prior art predating LLMs. This is relevant to historical baselines and should be in the matrix.

### 5. Assumptions in OSS Development: An Exploratory Study through the Hibernate Developer Mailing List (Xiong, Liang, Yang & Liu, APSEC 2018)

- **DOI:** https://doi.org/10.1109/APSEC.2018.00060
- **Available record/search source:** https://www.researchgate.net/publication/329626281_Assumptions_in_OSS_Development_An_Exploratory_Study_through_the_Hibernate_Developer_Mailing_List
- **What it did:** Examined 9,006 Hibernate developer mailing-list posts, identified 832 assumptions, and analyzed assumption expression, categories, trends over time, and related software artifacts.
- **Why it matters:** Assumption evidence, time trends, and related artifacts in software evolution have been studied. Its temporal analysis is not automatically equivalent to tracing post-ADR evidence, but that distinction needs to be argued from the full text.

## Other relevant neighboring methods to screen

- **UACFinder — Mining Syntactic Carriers of Unspecified Assumptions in Medical Cyber-Physical System Design Models** (Fu et al., 2020), https://doi.org/10.1145/3375405. This mines syntactic carriers of unspecified assumptions in design models; adjacent tool prior art, different artifacts/task.
- **Mining Assumptions for Software Components using Machine Learning / EPIcuRus** (Gaaloul et al., ESEC/FSE 2020), https://doi.org/10.1145/3368089.3409737 and https://github.com/SNTSVV/EPIcuRus. It synthesizes environment assumptions from testing/model-checking evidence; a different formal/component-verification task but relevant to evidence-grounded assumption reasoning.
- **An Industrial Case Study on an Architectural Assumption Documentation Framework (AADF)** (Yang et al., 2017), https://doi.org/10.1016/j.jss.2017.09.007. Its documentation framework expressly includes tracing and evolution viewpoints.
- **Evaluation of a Process for Architectural Assumption Management in Software Development** (Yang, Liang & Avgeriou, 2018), https://doi.org/10.1016/j.scico.2018.08.002. It includes assumption evaluation and maintenance intended to identify/reduce invalid assumptions.

These are not all direct competitors. Maintain the matrix's distinction between direct overlap, adjacent methods, and foundational context.

## Updated synthesis

### Claims that must remain out of the novelty statement

Do not claim novelty for:

1. Discovering or extracting assumptions from software artifacts.
2. Recording, tracing, or managing architectural assumptions over time in general.
3. Assigning assumptions a validity/invalidity/conditional/unknown status.
4. Using GitHub commits, PRs, issues, code comments, or LLMs to analyze assumptions.
5. The general notion of support/refutation/insufficient evidence; this is well established in claim-verification research and adjacent ADR conformance work.

### Candidate narrow research task (still conditional)

> For an explicitly documented, checkable assumption in an ADR frozen at a declared record-time cutoff, how reliably can automated methods retrieve repository artifacts that are temporally eligible relative to that cutoff and classify each artifact's relationship to the assumption, while preserving provenance and abstaining when evidence is insufficient?

A possible empirical contribution is a task-specific, human-annotated evaluation set plus a leakage-controlled comparison of simple lexical/retrieval baselines, current-snapshot-only context, and history-aware evidence-grounded methods. Whether this exact formulation is novel remains **unresolved** until the direct papers are compared in full and backward/forward citation chasing is completed.

### Required methodological distinctions

- **Assumption validity vs. evidence relation:** an assumption-level judgment like `VALID`/`INVALID` from prior work is not identical to a per-artifact label such as `SUPPORTS`/`CONTRADICTS`/`IRRELEVANT`/`INSUFFICIENT`. DriftWatch must empirically justify how individual evidence labels aggregate into an assumption status.
- **Record time vs. decision adoption time:** the first ADR-introducing commit is only an operational proxy when the adoption time cannot be independently established. Report results as relative to ADR-record time in that case.
- **Historical input vs. latest text:** do not use a latest ADR version as the source of an assumption for a historical cutoff if that version contains later edits. Freeze the ADR revision/input and enforce the cutoff against candidate evidence.
- **No evidence vs. contradiction:** a completed empty search, retrieval failure, partial collection, and a contradiction are distinct states.
- **Benchmark vs. application:** the research contribution should be the measured task and evaluation. A dashboard is not a research contribution on its own.
- **Dataset reuse vs. evidence validity:** an existing assumption corpus may assist discovery or provide baselines, but it does not replace version-aware evidence collection and human annotation for DriftWatch's proposed task. Recheck source-repository rights before redistribution.

## Suggested revised primary research question

> How accurately can automated methods retrieve temporally eligible repository evidence for explicitly recorded ADR assumptions and classify the evidence-assumption relationship against independent human annotation, with an explicit uncertainty/abstention policy?

Feasibility/yield and annotation reliability remain prerequisite pilot questions, not results to claim in advance. Component-ablation questions about temporal filtering should be kept conditional on enough eligible cases. The approved M0 pilot defaults must not be changed as a side effect of literature cleanup.

## What remains open

- Full-text side-by-side comparison of Roeller et al. (2006), AADF/AAM, Yang et al. (2021), Assumption Miner/AssuEval (2023–2025), Su et al. (2026), Sentinel (2026), and Gilda & Gilda (2026).
- Backward and forward citation chasing, especially from assumption-evaluation and AssuEval papers.
- Coverage of ACM Digital Library, IEEE Xplore, Scopus/Web of Science/OpenAlex or equivalent indexes and relevant proceedings; preserve exact queries/date/results.
- Whether enough explicitly documented ADR assumptions have later, time-eligible, attributable repository evidence for a useful benchmark.
- Whether the eventual dataset can be shared lawfully and reproducibly.

**Current decision:** Do not freeze a novelty claim. Update the existing matrix, search log, audit plan, and research specification with these omissions, continue the audit, and leave the pilot not started until its approved preflight and data-handling checks are complete. No project data was collected for this addendum.
