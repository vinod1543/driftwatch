# DriftWatch: Independent Primary-Source Comparison and Research-Gap Assessment

**Audit date:** 18 October 2026  
**Status:** Targeted independent comparison; literature audit remains **IN PROGRESS**; novelty remains **UNRESOLVED**.  
**Scope:** Compare the proposed DriftWatch task with the closest assumption-mining, ADR-analysis, architecture-conformance, provenance/temporal-validity, and general memory-validity work available by 18 October 2026. This is not an exhaustive systematic review.

## Executive judgment

DriftWatch should not claim novelty for architectural-assumption extraction, validity labels, chronological assumption tracking, generic evidence provenance, generic support/refutation/unknown outcomes, or ADR conformance analysis. All have relevant prior art. The closest threats are not all the same kind:

- **Assumption Miner (2023)** already mines GitHub issues, pull requests, and commits, extracts assumptions, and organizes them in a temporal knowledge graph.
- **AssuEval (2025)** provides a substantial labeled dataset and evaluation for identifying assumptions in real TensorFlow/Keras repository artifacts.
- **Yang et al. (2021)** manually studied self-claimed assumptions and assigned validity categories including valid, invalid, conditional, and unknown.
- **Su et al. (ICSA 2026)** evaluates whether implementation code conforms to ADR decisions; it is a direct domain neighbor, although the target question differs from assumption validity.
- **Gilda & Gilda (2026)** directly frames architectural decisions in terms of epistemic status and temporal validity.
- **PACMI (October 2026 preprint)** evaluates provenance-aware invalidation and propagation of validity changes in a graph; its input graph and benchmark assumptions materially limit direct comparison.
- **ARC** is a publicly available assumption/decision graph and CLI with explicit validation/invalidation operations. It proves that usable assumption-management tooling exists, but its documented commands do not by themselves show automatic evidence-grounded assessment from dated repository artifacts.
- **ATime, STALE, MemConflict, and All-Mem** are methodological neighbors for temporal leakage, stale memory revision, conflicting evidence, provenance, and preserving historical evidence. They operate on different data domains and do not by themselves establish duplication of the specific ADR task.

A defensible *candidate* remains an empirical study of **explicit, checkable ADR assumptions paired with temporally eligible, provenance-linked later repository evidence**, where each evidence item/span receives a human-annotated relation and the assumption receives a separate conservative aggregate status. The contribution would have to be the operationalized task, real repository-based benchmark, leakage-aware comparison, annotation reliability, and failure analysis—not merely a software tool, an LLM pipeline, or three/four labels.

This candidate is **not proven novel**. Direct full-text side-by-side comparisons, backward/forward citation chasing, and independent second-reviewer screening are still required before any novelty statement.

## 1. Proposed task, precisely bounded

**Input:** A particular ADR version frozen at a documented repository revision and cutoff; an explicit, atomic, checkable assumption span from that ADR; and repository artifacts that are demonstrably eligible under the declared temporal policy.

**Evidence unit:** A versioned, provenance-linked artifact or relevant span from a commit, pull request, issue, test, source/configuration file, or documentation file. Record artifact event time separately from retrieval time and snapshot time. A full artifact should not be treated as uniformly supporting or contradicting an assumption if only one bounded span is relevant.

**Evidence-level label:** `SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, or `INSUFFICIENT`.

**Assumption-level aggregate:** `SUPPORTED`, `CONTRADICTED`, or `UNCERTAIN`, derived from eligible evidence under a prespecified conservative rule. Preserve conflicting evidence, no evidence found, failed or incomplete retrieval, and temporal uncertainty separately. No evidence is not evidence of falsity.

**Time:** Actual adoption time and first ADR-introducing commit are different. If adoption time cannot be established, the first-introducing commit is only an operational record-time proxy; results are then relative to ADR-record time, not proof the evidence followed the actual decision.

**Interpretation:** `CONTRADICTED` means that the specified, eligible repository evidence contradicts the stated assumption under the annotation guidelines. It does not prove that the architecture decision was wrong or that the assumption was false when the decision was adopted. Repository evidence is not complete runtime or organizational truth.

## 2. Close-match comparison

### 2.1 Assumption extraction, identification, and validity

| Work | Primary-source record / status | What it already establishes | Key difference and remaining direct-comparison question |
|---|---|---|---|
| Yang et al. (2021), “Self-Claimed Assumptions in Deep Learning Frameworks,” EASE 2021 | DOI: https://doi.org/10.1145/3463274.3463333 ; full text: https://arxiv.org/html/2104.14208 | Manually identifies 3,084 self-claimed assumptions from code comments across nine deep-learning frameworks and analyzes validity categories including valid, invalid, conditional, and unknown. The paper reports a high inter-researcher coding agreement (Cohen's kappa 0.946). | Validity classification is prior art. Its validity coding uses textual indicators and code-comment data; compare precisely how evidence is gathered and how a validity decision is justified. Do not say validity labels themselves are novel. Peer-reviewed conference paper. |
| Yang, Ma, Liang & Liu (2023), “Automatic Identification and Extraction of Assumptions on GitHub” / Assumption Miner, DMS 2023 | Paper: https://arxiv.org/html/2303.06822 ; conference PDF: https://ksiresearch.org/seke/dmsviva23paper/paper071.pdf ; artifact DOI: https://doi.org/10.5281/zenodo.7725115 | Collects GitHub issues, PRs, and commits; identifies self-claimed and potential assumptions; uses keyword/pattern methods and a learned classifier; organizes assumptions in a temporal knowledge graph with release/month/day and PR lifecycle information. The paper reports author-evaluated extraction/identification results on TensorFlow and Keras. | This is the strongest prior-art challenge to claims about repository-based assumption mining and temporal organization. The remaining candidate distinction is whether individually frozen ADR assumptions are paired with *later, temporally eligible evidence spans* and those spans receive relation labels that are adjudicated by humans, with aggregate status and retrieval missingness tracked separately. Verify by an explicit method/label/table comparison; do not assume the distinction from titles alone. Peer-reviewed workshop/conference contribution; do not describe software runtime as independently reproduced. |
| Yang, Liang & Ma (2025), “An exploratory study on automatic identification of assumptions in the development of deep learning frameworks” / AssuEval, *Science of Computer Programming* 240, 103218 | Publisher: https://www.sciencedirect.com/science/article/abs/pii/S0167642324001412 ; DOI: https://doi.org/10.1016/j.scico.2024.103218 ; full preprint: https://arxiv.org/html/2401.03653 | Evaluates sentence-level assumption identification on 15,354 items from TensorFlow/Keras commits, PRs, and issues; labels SCA/PA/NA; dataset is balanced at 5,118 per class. The publisher reports ALBERT F1 0.9584 and Claude 3.5 Sonnet F1 0.8858 for *identification*. | Strong prior art for extraction/identification and an annotation dataset. Equal class sampling is not natural repository prevalence; identification F1 does not measure later-evidence relation classification. Peer-reviewed journal paper. Inspect full methods and dataset construction before using as a comparable benchmark. |
| Yang, Liang & Avgeriou (2016–2018), survey, AADF, assumption-management process, and mapping study | Survey: https://doi.org/10.1016/j.jss.2015.12.016 ; AADF: https://doi.org/10.1016/j.jss.2017.09.007 ; management process: https://doi.org/10.1016/j.scico.2018.08.002 ; mapping: https://doi.org/10.1016/j.infsof.2017.10.003 | Establishes prior art for assumption documentation, traceability, evolution, evaluation, and maintenance. The mapping study includes 134 studies; the AADF has tracing/evolution viewpoints. | The DriftWatch paper must not claim assumption lifecycle monitoring, evaluation, traceability, or evolution is generally unstudied. Compare whether any earlier work already uses dated operational artifacts to label assumption-level support/contradiction at evidence-span granularity. |
| Li et al. (2019), “Automatic Identification of Assumptions from the Hibernate Developer Mailing List” | DOI: https://doi.org/10.1109/APSEC48747.2019.00060 | Establishes automatic assumption-identification work on developer communications. | Different source type and likely task from ADR assumption–later-evidence assessment, but its classifier/task definitions should be inspected as a potential simple baseline. Verify current publication metadata from the official proceedings record before final citation. |
| Xiong et al. (2018), Hibernate mailing-list assumptions / OSS development | Search lead from existing matrix; bibliographic/source verification should be captured in the current search log before final use. | Prior work studies the appearance/trends/lifecycle of assumptions in OSS developer communications. | Do not rely on a vague attribution in the final paper until the exact primary record, author list, title, and evaluation are verified. |

**Conclusion:** assumption extraction, repository mining for assumptions, temporal organization, and broad validity categories are not DriftWatch's novel idea. They should be baseline/comparison tasks and related work.

### 2.2 ADR mining, conformance, and architecture decision tools

| Work | Primary-source record / status | What it already establishes | Key difference and remaining direct-comparison question |
|---|---|---|---|
| Su et al. (ICSA 2026), “Evaluating Large Language Models for Detecting Architectural Decision Violations” | Conference DOI: https://doi.org/10.1109/ICSA66085.2026.00007 ; paper: https://arxiv.org/html/2602.07609 | Evaluates LLM-based ADR conformance/violation classification on 980 ADRs from 109 GitHub repositories, including `Compliant`, `Not Compliant`, and `Code Is Insufficient to Answer`; includes expert checking and a current-code-oriented pipeline. | Closest recent domain-specific research neighbor. Its question is whether current code complies with a decision; DriftWatch's question concerns whether explicit assumptions behind a decision remain supported by temporally eligible later evidence. Compare retrieval, cutoff, label unit, and insufficient-information definitions directly. Its `Not Compliant` class must not be treated as equivalent to an evidence span contradicting an assumption. Peer-reviewed conference paper. |
| Miccio, Tommasel & Diaz-Pace (ECSA 2026), “A Text Mining and Classification Approach for Analyzing Architecture Decision Records” | Publisher chapter: https://doi.org/10.1007/978-3-032-39236-7_13 ; full preprint: https://arxiv.org/html/2609.07375 ; ADRMiner Zenodo latest-version record in current audit: https://zenodo.org/records/20787585 | Mines ADR corpus, topics, classes, and template/section compliance. The study says it uses latest available ADR versions because temporal evolution is outside its scope. | A relevant ADR dataset and preprocessing antecedent, not evidence that historical assumption–evidence pairs have already been benchmarked. Do not treat latest ADR text as if it were known at original decision time. The conference/publisher material reports around 550 repositories; an approximately 300-repository count in another ECSA program description versus 547 projects in artifact-associated material remains an open corpus-stage/count reconciliation. Do not claim that Zenodo record IDs “redirect” unless an explicit URL/HTTP check is logged. Keep separate records/version metadata distinct. |
| Sentinel (CAIS 2026 demo/system) | Public demo repository: https://github.com/rmilev/sentinel-acm-cais-2026-demo ; paper record: https://doi.org/10.1145/3786335.3813195 | Commit-triggered architecture governance, cross-repository change grouping, and ADR/conformance context. | Direct neighboring system for architectural governance and commit intelligence. Compare whether it assesses assumptions and labels evidence at a time-bounded pair level. Public demo claims must not be treated as independent benchmark results. |
| Schellander (2026), “Architectural Decision Enforcement: From Architectural Decisions to Automated Conformance Checks” | University repository/thesis: https://eprints.ost.ch/id/eprint/1381/ | An implemented route for converting ADRs into enforceable conformance checks. | A thesis/tooling neighbor; do not classify it as a journal article or as evidence-grounded assumption assessment without checking the full thesis. It reinforces that turning decisions into automated conformance checks is already being pursued. |
| ARC CLI (public tool; no peer-reviewed performance study identified in this audit) | Repository/README: https://github.com/kegesch/arc | A linked graph of requirements, assumptions, and decisions; ADR import, graph/impact checks, explicit `arc validate` and `arc invalidate` operations, and Git-history relationship tracing. The documented lifecycle lets a user set an assumption as validated or invalidated. | It prevents a claim that no assumption/decision management tooling exists. The inspected CLI/README evidence does not by itself establish automated classification of later repository evidence against a frozen assumption. Label the source as a public tool/README/code inspection, not peer-reviewed evidence or controlled performance. Do not state runtime was tested unless it was actually run. |
| Lucena, Alves & Brunet (ECSA chapter online 7 October 2026; suggested citation year 2027), “Can LLMs Turn Design Discussions into Architectural Tests? An Exploratory Study with Codestral” | Springer DOI: https://doi.org/10.1007/978-3-032-39236-7_15 | Uses about 10,500 pull-request design comments to generate ArchUnit tests; the publisher reports 97% syntactic validity and 67% at least partial semantic alignment for cases with a meaningful generated test. | Important architecture-decision operationalization neighbor; generates conformance tests, not later-evidence assumption validity. Keep online date (2026) separate from the suggested bibliographic year (2027). The reported metrics are publisher/author-reported and must be scoped to the eligible cases described. |

### 2.3 Temporal validity, provenance, and general memory-conflict benchmarks

| Work | Primary-source record / status | What it already establishes | Limits relevant to DriftWatch |
|---|---|---|---|
| Gilda & Gilda (January 2026 preprint), “AI-Assisted Engineering Should Track the Epistemic Status and Temporal Validity of Architectural Decisions” | Full text: https://arxiv.org/html/2601.21116 | Direct conceptual overlap with temporal validity and evidence decay in architecture decisions; proposes a formal epistemic/aggregation framework and reports a retrospective audit across two internal projects. The reported 62 ADRs and 14 stale-evidence cases are author-reported results from two projects. | It directly defeats a broad “first temporal-validity system for architecture decisions” claim. It is not a peer-reviewed, broadly validated repository benchmark in the checked record. Compare formal invariants, evidence model, reference code, case labels, and exact automation scope. The reported small audit is not population prevalence. |
| PACMI (5 October 2026 preprint), “Provenance-Aware Cascading Memory Invalidation for Long-Term LLM Agents” | Full text: https://arxiv.org/html/2610.05732 | Provenance graph, typed evidence–memory links, four-state validity lattice, cascading invalidation, and a diagnostic benchmark of 100 cases / 300 queries over five domains. | A strong adjacent challenge to generic provenance/temporal-invalidation/validity-state claims. Its benchmark provides annotated pre-update dependency edges; graph induction from raw text is out of scope. The benchmark's topology-derived labels make some metrics diagnostic, not direct evidence of open-world repository understanding. Preprint; results have not been independently replicated here. |
| ATime (March 2026 preprint), “ATime-Consistent Benchmark for Repository-Level Software Engineering Evaluation” | Paper: https://arxiv.org/abs/2603.26137 | Freezes repository knowledge at T0 and derives tasks from PRs merged in a later interval, offering a concrete temporal-leakage-control pattern for repository-level evaluations. | Methodological neighbor, not semantic assumption assessment. The current paper's reported experiments are baseline characterization and do not yet supply a paired knowledge-augmented-versus-baseline delta establishing such a benefit. Preprint; use the cutoff design, not as direct task-equivalence evidence. |
| STALE (May 2026 preprint), “Can LLM Agents Know When Their Memories Are No Longer Valid?” | Paper: https://arxiv.org/abs/2605.06527 | Evaluates whether agents revise stale beliefs when later observations conflict implicitly; 400 expert-validated scenarios / 1,200 queries over everyday topics. | Strong general memory-state-revision neighbor, but not ADR/engineering repository evidence. It shows temporal update and retrieval-versus-revision are active research topics outside software architecture too. Preprint. |
| MemConflict (May 2026 preprint), “Evaluating Long-Term Memory Systems Under Memory Conflicts” | Paper: https://arxiv.org/abs/2605.20926 | Separates temporal, factual, and contextual conflict; evaluates both final answers and supporting-memory retrieval/ranking under conflicting histories. | General conversational-memory benchmark built from controlled histories/profile structures, not a DriftWatch data source or direct software repository comparator. Relevant methods for query-conditioned validity and diagnosing retrieval versus answer errors. Preprint. |
| All-Mem (March 2026 preprint), “Agentic Lifelong Memory via Dynamic Topology Evolution” | Paper: https://arxiv.org/abs/2603.19595 | Uses non-destructive consolidation, immutable evidence, typed links, and budgeted traversal between current anchors and archived evidence. | General agent memory, not ADR/evidence-pair labeling. Reinforces that immutable provenance and traversable historical evidence are not novel as general memory ideas. Preprint. |
| Context Rot (June 2026 preprint), “Context Rot in AI-Assisted Software Development: Repurposing Documentation Consistency for AI Configuration Artifacts” | Paper: https://arxiv.org/html/2606.09090 ; artifact: https://zenodo.org/records/20588740 | Two-snapshot check for stale code-element references in AI coding configuration files. The study reports a 356-repository sample. | Useful deterministic baseline idea for lexical/identifier staleness, but not semantic assumption–evidence assessment. Preprint; reported measurements should remain author-reported unless reproduced. |
| FEVER (NAACL-HLT 2018), general fact verification | ACL Anthology: https://aclanthology.org/N18-1074/ | Establishes the generic support/refute/not-enough-information claim-verification benchmark pattern. | The three-way taxonomy itself is not new. DriftWatch must define software-specific evidence provenance, historical cutoffs, source spans, assumption checkability, and uncertainty semantics. |

## 3. Explicitly disallowed novelty claims

The current literature does **not** support claiming that DriftWatch is:

1. The first to identify or extract software/architectural assumptions.
2. The first to assign valid/invalid/conditional/unknown-like status to assumptions.
3. The first to organize assumptions or artifacts temporally.
4. The first to monitor architectural decisions for validity or stale evidence.
5. The first to create links/provenance graphs for decisions, assumptions, or evidence.
6. The first to classify a claim as supported/refuted/unknown/insufficient.
7. The first to apply LLMs/RAG to ADRs, architecture conformance, or repository artifacts.
8. The first to produce architecture conformance checks from ADRs.

These ideas are established independently or in close neighbors. Any claim of novelty must name a precise unit of analysis, time policy, labels, data construction method, and evaluation not already present in the closest work.

## 4. Narrow candidate research contribution — still a hypothesis

> **Empirically evaluate whether methods can assess explicit, checkable assumptions recorded in ADRs against temporally eligible, provenance-linked repository artifacts, using evidence-span relation labels, independently adjudicated annotations, and leakage-aware baselines, while separating no evidence/retrieval failure from genuine contradiction.**

Possible contribution components, only if supported by audit and feasibility:

- Operational definition of the ADR-assumption-to-later-evidence task and annotation unit.
- Reproducible historical snapshot/cutoff and artifact timestamp/provenance policy.
- Human-annotated artifact/span relations plus separately aggregated assumption statuses.
- Comparison against simple keyword/identifier, current-snapshot-only, and historical-evidence retrieval/assessment baselines.
- Inter-annotator agreement and error breakdowns for temporal ambiguity, missing evidence, conflicts, and artifact types.
- A benchmark release only if real-case yield, annotation quality, reproducibility, license/terms, privacy, and retention permit redistribution.

**Important:** This is an evaluation question, not a settled “gap.” Because the approved initial pilot is only about 40 ADRs, its first purpose is feasibility and protocol calibration; it is not automatically large enough to substantiate a broad accuracy or generalization claim. If too few independent cases survive, narrow the paper claim or stop/reframe rather than inflate the sample repeatedly or invent data.

## 5. Recommended next research steps

1. **Direct comparison table:** For Assumption Miner, AssuEval, Yang et al. (2021), Su et al. (2026), Gilda & Gilda (2026), PACMI, and ARC, quote exact source sections/pages for task unit, input artifacts, timestamp policy, labels, dataset construction, baselines, and evaluation. Resolve by actual text, not titles or assumed task differences.
2. **Source verification and bibliographic cleanup:** Verify the ARC CLI and code behavior actually referenced; reconcile ADRMiner's differing project/repository counts by paper methods and artifact manifest; check Zenodo record/version metadata by opening each record and recording what it returns, without calling distinct record IDs redirects unless the HTTP/publisher behavior was observed and logged. Keep article online dates distinct from suggested citation years.
3. **Backward/forward citation chasing:** Start from assumption validity and traceability work, Assumption Miner, AssuEval, Su et al., Gilda & Gilda, PACMI, Sentinel, and ATime. Record queries, access dates, inclusion/exclusion reasons, and verification depth.
4. **Independent screening:** Ask a second reviewer to screen a prespecified subset of candidate papers and document disagreements. This is a research-audit step, not faculty approval.
5. **Then assess feasibility:** Only after the literature question is bounded, complete the approved pilot preflight and data-rights checks. No collection until that gate is met.

## 6. Required state and workflow constraints

- Literature audit: **IN PROGRESS**.
- Novelty: **UNRESOLVED**.
- Feasibility pilot: **NOT STARTED**.
- Application implementation: **NOT STARTED**.
- Approved M0 decisions remain unchanged.
- No dummy, synthetic, fake, placeholder, or fabricated DriftWatch research data. Real source artifacts only when collection is authorized; blank templates remain empty.
- Do not run experiments, implement application code, or collect real repositories as part of literature-document integration.
- Keep any source not independently reopened clearly attributed to a previous audit/review record; do not claim a new verification.

## 7. Primary and official source index

- Assumption Miner (2023): https://arxiv.org/html/2303.06822
- AssuEval (2025 journal paper): https://www.sciencedirect.com/science/article/abs/pii/S0167642324001412
- Yang et al. (2021): https://arxiv.org/html/2104.14208
- Li et al. (2019): https://doi.org/10.1109/APSEC48747.2019.00060
- Su et al. (ICSA 2026): https://arxiv.org/html/2602.07609
- Gilda & Gilda (2026): https://arxiv.org/html/2601.21116
- PACMI (October 2026 preprint): https://arxiv.org/html/2610.05732
- ATime (2026 preprint): https://arxiv.org/abs/2603.26137
- STALE (2026 preprint): https://arxiv.org/abs/2605.06527
- MemConflict (2026 preprint): https://arxiv.org/abs/2605.20926
- All-Mem (2026 preprint): https://arxiv.org/abs/2603.19595
- ARC public tool: https://github.com/kegesch/arc
- Sentinel public demo: https://github.com/rmilev/sentinel-acm-cais-2026-demo
- ADRMiner publisher chapter: https://doi.org/10.1007/978-3-032-39236-7_13
- ADRMiner Zenodo record noted in this audit: https://zenodo.org/records/20787585
- Architectural decision enforcement thesis: https://eprints.ost.ch/id/eprint/1381/
- Lucena et al. architectural test generation: https://doi.org/10.1007/978-3-032-39236-7_15
- Context Rot: https://arxiv.org/html/2606.09090
- FEVER: https://aclanthology.org/N18-1074/

## Evidence-depth statement

This memo combines direct source inspections recorded earlier in the ongoing audit with the current publisher/record results. It does not claim that every linked item was reopened on 18 October 2026. In the updated project matrix, each paper/tool must retain its own evidence-depth status (full text, abstract/metadata, README/code, or unverified), publication status, and unresolved questions. A citation or repository URL is not proof the method was reproduced.
