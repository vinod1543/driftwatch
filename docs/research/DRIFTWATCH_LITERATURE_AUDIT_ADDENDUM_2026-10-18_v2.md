# DriftWatch Literature Audit Addendum v2

**Independent follow-up date:** 2026-10-18  
**Scope:** Targeted primary-source and artifact check of important omissions and recent work; this is not a completed systematic review.  
**Project state:** Literature audit **IN PROGRESS**; research novelty **UNRESOLVED**; feasibility pilot **NOT STARTED**.  
**Use:** Integrate this addendum into the existing `LITERATURE_SEARCH_LOG.md`, `RELATED_WORK_MATRIX (1).md`, `LITERATURE_AUDIT_PLAN.md`, and `RESEARCH_SPECIFICATION.md`. Do not replace their existing search history.

## 1. Executive assessment

The earlier matrix is directionally cautious, but it under-represents the assumption-identification line and several 2026 tool/method neighbors. Most importantly, **AssuEval is an identifiable 2025 journal paper**, so the statement in the current Copilot report that the alleged Yang et al. (2025)/AssuEval reference remains unidentified should be corrected. The publisher record identifies the paper, authors, journal, volume, article number, DOI, research question, dataset, model comparison, and main abstract-level results.

Other searches establish the identity of **Assumption Miner** (GitHub assumption extraction), **EPIcuRus** (component environment-assumption synthesis), **UACFinder** (mining potential assumption carriers in design models), and the 2019 Hibernate mailing-list identification study. These are not all direct competitors, but their roles and task boundaries should be correctly represented rather than left as unresolved names.

The literature supports these conclusions:

- Assumption identification/extraction from source comments, commits, pull requests, issues, and mailing lists is established prior work.
- Assumption-level validity/unknown categories, assumption management through evolution, and generic supported/refuted/unknown reasoning are not new by themselves.
- ADR mining, LLM-based ADR analysis, conformance/violation checking, decision/intent extraction from commits, source-document staleness detection, and provenance-aware temporal invalidation are all active neighboring lines—including several papers and tools from 2026.
- The candidate difference is still potentially meaningful but narrow: **evaluate, under an explicit historical cutoff, artifact-level relations between a frozen ADR assumption and later eligible repository artifacts, preserving provenance and uncertainty, then measure how temporal filtering and abstention affect assessment quality against human annotations.** This exact distinction has not been proven novel.
- A new “benchmark” alone is not sufficient: AssuEval already contributes an assumption-identification dataset, ADRMiner contributes a large curated ADR corpus and labeled classification samples, and FEVER is a long-established claim-verification benchmark. The proposed data unit and research question must be substantively distinct and supported by an audit.

No new repository data has been collected, no pilot has been run, and no implementation has been tested as part of this addendum.

## 2. Corrections to current project documents

### 2.1 Correct the AssuEval status

**Primary source:** Chen Yang, Peng Liang, and Zinan Ma, “An exploratory study on automatic identification of assumptions in the development of deep learning frameworks,” *Science of Computer Programming* 240 (2025), article 103218, DOI [10.1016/j.scico.2024.103218](https://doi.org/10.1016/j.scico.2024.103218). [Publisher page](https://www.sciencedirect.com/science/article/abs/pii/S0167642324001412); [arXiv preprint](https://arxiv.org/abs/2401.03653).

The publisher abstract says the authors constructed AssuEval from TensorFlow and Keras GitHub artifacts, including issues, pull requests, and commits, and compared seven non-transformer models, ALBERT, and three decoder-only LLMs (ChatGPT, Claude, Gemini). The abstract reports ALBERT F1 = 0.9584 and Claude 3.5 Sonnet F1 = 0.8858 as the second-best listed result. This is prior work on **assumption identification**, not evidence that AssuEval evaluates later-artifact `SUPPORTS` / `CONTRADICTS` / `INSUFFICIENT` relations for a time-frozen ADR assumption.

**Action:** Replace “not identified” with “primary publisher record identified; publisher abstract reviewed; full-text and dataset/artifact details still need a direct comparison.” Do not call the paper or dataset unverified. Do not repeat dataset-size figures unless confirmed in the paper/artifact itself.

### 2.2 Add Assumption Miner

**Primary sources:** Chen Yang, Zinan Ma, Peng Liang, and Xiaohua Liu, “Automatic Identification and Extraction of Assumptions on GitHub” (2023), [paper/preprint](https://arxiv.org/abs/2303.06822), [conference paper PDF](https://ksiresearch.org/seke/dmsviva23paper/paper071.pdf), [artifact DOI](https://doi.org/10.5281/zenodo.7725115).

The paper describes a tool that collects GitHub artifacts and identifies/extracts self-claimed assumptions (SCAs) and potential assumptions (PAs), and can organize extracted knowledge by project/release/time. It reports evaluations on open-source projects including Keras and TensorFlow. This is direct prior art for GitHub-based assumption mining and temporal organization of extracted assumptions. It does not, on the source inspected here, establish the same task of classifying each temporally eligible later artifact as evidence for or against a previously recorded ADR assumption. Compare the full method, dataset, and evaluation before making a stronger distinction. Check current artifact availability and license before considering reuse.

### 2.3 Resolve named leads instead of leaving them unexplained

- **EPIcuRus:** Gaaloul et al., “Mining assumptions for software components using machine learning,” ESEC/FSE 2020, [DOI](https://doi.org/10.1145/3368089.3409737), [institutional record](https://pure.ul.ie/en/publications/mining-assumptions-for-software-components-using-machine-learning/), [project repository](https://github.com/SNTSVV/EPIcuRus). This work synthesizes environment assumptions for software components using model-based/search/testing and machine-learning techniques. It is relevant prior work on assumption discovery/verification, but not an established ADR-history evidence-classification system.
- **UACFinder:** Fu et al., “UACFinder: Mining Syntactic Carriers of Unspecified Assumptions in Medical Cyber-Physical System Design Models,” [DOI](https://doi.org/10.1145/3375405), [institutional record](https://experts.illinois.edu/en/publications/uacfinder-mining-syntactic-carriers-of-unspecified-assumptions-in/). The task is locating syntactic carriers of unspecified assumptions in design models; adjacent, not direct temporal ADR evidence assessment.
- **Xiong et al. (2018):** “Assumptions in OSS Development: An Exploratory Study through the Hibernate Developer Mailing List,” [DOI](https://doi.org/10.1109/APSEC.2018.00060). The abstract reports analysis of 9,006 Hibernate mailing-list posts and 832 identified assumptions, with analysis of assumption expression/type, time trends, and related artifacts. Check full text before using finer method details.
- **Li et al. (2019):** “Automatic Identification of Assumptions from the Hibernate Developer Mailing List,” APSEC 2019, [DOI](https://doi.org/10.1109/APSEC48747.2019.00060), [institutional record](https://research.rug.nl/en/publications/automatic-identification-of-assumptions-from-the-hibernate-developer-mailing-list/). This is prior work on automated assumption identification from development text; exact algorithm/metrics need full-text verification.

## 3. Close and recent work that must be compared

Evidence-depth labels in this table are deliberately conservative. A public abstract, conference record, or README is not the same as a reviewed full method/results section.

| Work / year | Source and evidence inspected | Why it matters | Comparison still required |
|---|---|---|---|
| **AssuEval — Yang, Liang & Ma (2025)** | Publisher record and abstract; [publisher](https://www.sciencedirect.com/science/article/abs/pii/S0167642324001412), [DOI](https://doi.org/10.1016/j.scico.2024.103218) | Assumption-identification benchmark using TensorFlow/Keras issues, PRs and commits; tests conventional and language-model classifiers. | Full-text comparison of annotation unit, source timestamping, label definitions, temporal window, leakage controls, and dataset license. Do not confuse identifying an assumption with judging subsequent evidence for it. |
| **Assumption Miner — Yang et al. (2023)** | Paper/preprint and project/artifact record; [arXiv](https://arxiv.org/abs/2303.06822), [artifact](https://doi.org/10.5281/zenodo.7725115) | Automated collection/extraction of self-claimed and potential assumptions from GitHub and time-organized outputs. | Compare assumption sources, release/history reconstruction, gold labels, evaluation design, and what it actually does with later evidence. |
| **Self-Claimed Assumptions in Deep Learning Frameworks — Yang et al. (2021)** | [arXiv/full-text route](https://arxiv.org/abs/2104.14208), [DOI](https://doi.org/10.1145/3463274.3463333) | Reports a corpus of assumptions from nine DL frameworks and validity categories including valid, invalid, conditional, and unknown. Assumption-level validity labels already exist. | Verify how validity was assessed and whether later artifacts, temporal order, and evidence links were used. |
| **Roeller et al. (2006), RAAM** | [DOI](https://doi.org/10.1016/j.jss.2005.10.017), [VU record](https://research.vu.nl/en/publications/recovering-architectural-assumptions/) | Architectural assumption recovery and evolution/invalidation are longstanding concepts. | Full-text method comparison; do not assert it lacked a capability without confirming. |
| **Yang et al. (2017), AADF** | [DOI](https://doi.org/10.1016/j.jss.2017.09.007) | Assumption documentation framework includes relationship, tracing, and evolution viewpoints. | Compare manual/process-based traceability with automatic historical evidence relations. |
| **Yang et al. (2018), AAM process** | [DOI](https://doi.org/10.1016/j.scico.2018.08.002) | Explicitly studies making, describing, evaluating, and maintaining architectural assumptions, including invalid assumptions. | Compare the target and unit of evaluation, evidence sourcing, and automation. |
| **ADR mining / ADRMiner — Miccio et al. (ECSA 2026)** | Official chapter [DOI](https://doi.org/10.1007/978-3-032-39236-7_13), [preprint](https://arxiv.org/abs/2609.07375), [Zenodo artifact candidates](https://zenodo.org/records/20787585) | 4,316 ADRs across roughly 547 projects; text mining, classification, section/template analysis and human-labeled samples. The paper says it used latest available ADR versions because temporal evolution was out of scope. | Critical data-source precedent; reconstruct historical ADR versions for DriftWatch and do not treat a latest version as the original record. Confirm the canonical Zenodo record: project notes contain both `20787572` and `20787585`. Check source licenses independently. |
| **ADR violations — Su et al. (ICSA 2026)** | [Publisher DOI](https://doi.org/10.1109/ICSA66085.2026.00007), [preprint](https://arxiv.org/abs/2602.07609); abstract plus publication metadata | 980 ADRs across 109 repos; multi-LLM detection of architectural decision compliance/violations plus an insufficient-information option. Closest recent academic ADR-assessment study. | Direct full-text table-by-table comparison: task/unit, candidate evidence, temporal treatment, labels, baselines, annotators, and failure modes. |
| **Sentinel — Milev & Kanagala (CAIS 2026)** | [DOI](https://doi.org/10.1145/3786335.3813195), [demo repository](https://github.com/rmilev/sentinel-acm-cais-2026-demo) | Commit-triggered architectural governance links changes with ADR and project context and flags conformance drift. | Inspect paper and runnable artifact; distinguish conformance governance from assumption–artifact validity relations. Do not compare README demo claims to benchmarked performance. |
| **Decision extraction from commits — Karan et al. (ECSA 2026)** | [Official conference page](https://conf.researchr.org/details/ecsa-2026/idea-arch-2026/8/Can-LLMs-Extract-Architectural-Design-Decisions-from-Source-Code-Commits-A-Prelimi), [preprint](https://arxiv.org/abs/2609.03721) | Recent study of four LLMs extracting architectural design decisions from 30 developer-written targets in commits. | Read full paper for extraction method, weak spots, and evaluation; this is upstream architectural-knowledge extraction, not necessarily subsequent evidence assessment. |
| **Temporal validity of architectural decisions — Gilda & Gilda (2026 preprint)** | [arXiv](https://arxiv.org/abs/2601.21116) | Very high conceptual overlap: epistemic status, conservative aggregation, evidence decay and temporal validity. Includes a retrospective audit of two internal projects; it is a position/framework paper, not independent large-scale evaluation. | Compare formal state model, time assumptions, evidence expiry, reference implementation, audit design and limitations. Do not claim temporal-validity tracking itself is new. |
| **PACMI — Wang et al. (2026 preprint, posted Oct 5)** | [arXiv](https://arxiv.org/abs/2610.05732) | Very recent provenance graph and cascading memory invalidation framework with a four-state validity model and a diagnostic benchmark. Important adjacent threat to broad claims about provenance-aware validity/invalidation. | Compare temporal facts vs. repo artifacts, memory dependency propagation vs. assumption–evidence links, benchmark data, labels, and baselines. Preprint; independent replication not established. |
| **ATime-Consistent Benchmark (2026 preprint)** | [arXiv](https://arxiv.org/abs/2603.26137) | Direct methodological relevance: evaluates repository-level systems with a T0 snapshot and future PR-derived tasks to control temporal contamination. | Use as methodology guidance for freezing historical state and defining evidence/task cutoffs; not a DriftWatch task competitor. |
| **Context Rot — Treude & Baltes (2026 preprint)** | [arXiv](https://arxiv.org/abs/2606.09090), [artifact](https://zenodo.org/records/20588740) | Syntactic stale-reference detection in AI coding configuration files across 356 repositories; reports stale references in 23% of sampled repos. | Consider a lightweight deterministic baseline; it tests code-element reference existence, not semantic assumption/evidence relations. |
| **Architectural Decision Enforcement — Schellander (2026 thesis)** | [thesis/record](https://eprints.ost.ch/id/eprint/1381/) | A working tool translates decisions into enforceable conformance checks. Adjacent implementation work that challenges generic automated ADR validation claims. | Check tool behavior, evaluation scope and artifact availability; separate enforcement of a decision from truth/status of its underlying assumptions. |
| **ARC CLI — current public tool** | [GitHub README/source](https://github.com/kegesch/arc) (tool documentation, not a peer-reviewed paper) | Explicitly tracks assumptions and decisions as a linked graph, checks contradictions/orphans and lets users validate/invalidate assumptions, trace rationale and diff graph revisions. Refutes claims that assumption tracking/validation tools do not exist. | Inspect code and releases before claims about maturity. README does not establish that ARC automatically searches time-eligible later repository artifacts and classifies each as supporting/contradicting. |
| **Evidence-grounded architecture-document recovery — El Outmani et al. (ICSA-C 2026 Stage 1)** | [DOI](https://doi.org/10.1109/ICSA-C68850.2026.00097), [public record](https://eurekamag.com/research/109/998/109998421.php) | Registered Stage 1 study includes source-grounded traceability for architecture documentation recovery; results are not available by design at Stage 1. | Adjacent retrieval/provenance work; compare task and planned treatments. Do not report outcomes not released. |
| **GADR — Costa da Silva & Gama (2026 preprint)** | [arXiv](https://arxiv.org/abs/2608.17694) | Generates ADR drafts from meeting transcriptions using agents/RAG; relevant to ADR generation and grounding risk. | Upstream generation task rather than post-record assumption monitoring. |
| **FEVER — Thorne et al. (2018)** | [ACL Anthology](https://aclanthology.org/N18-1074/), [DOI](https://doi.org/10.18653/v1/N18-1074) | Established evidence-based claim verification benchmark with Supported/Refuted/NotEnoughInfo labels. | Labels alone are not novel; DriftWatch would need a software-specific, historically cut-off task and a justified evaluation. |
| **EPIcuRus — Gaaloul et al. (ESEC/FSE 2020)** | [DOI](https://doi.org/10.1145/3368089.3409737), [repository](https://github.com/SNTSVV/EPIcuRus) | Synthesizes environment assumptions for components with ML, search/testing and model checking. | Formal component assumptions differ from prose ADR assumptions and later-history evidence. |
| **UACFinder — Fu et al.** | [DOI](https://doi.org/10.1145/3375405), [institutional record](https://experts.illinois.edu/en/publications/uacfinder-mining-syntactic-carriers-of-unspecified-assumptions-in/) | Mines syntactic carriers of unspecified assumptions in design models. | Adjacent assumption discovery, not temporal evidence-relation evaluation. |
| **Xiong et al. (2018); Li et al. (2019)** | [Xiong DOI](https://doi.org/10.1109/APSEC.2018.00060); [Li DOI](https://doi.org/10.1109/APSEC48747.2019.00060) | Assumption characterization and automatic identification from the Hibernate development mailing list. | Full-text verification and citation chasing remain necessary; direct evidence that assumption identification predates DriftWatch. |

### Additional recent works to screen before freezing scope

- **GADR: Gathering Architecture Decision Records from Meeting Transcriptions** (Aug 2026 preprint): [arXiv:2608.17694](https://arxiv.org/abs/2608.17694).
- **Can LLMs Turn Design Discussions into Architectural Tests? An Exploratory Study with Codestral** (ECSA 2026 proceedings listing): [ECSA 2026 program](https://conf.researchr.org/program/ecsa-2026/program-ecsa-2026/).
- Broader evidence grounding, temporal fact verification, traceability and retrieval benchmarks, plus backward/forward citations from AssuEval, Assumption Miner, Gilda & Gilda, Su et al., PACMI, ATime and ARC must be chased. This list is a priority set, not an exhaustive inventory of 2026 research.

## 4. What DriftWatch must not claim

Do not claim novelty for:

1. Automatically identifying assumptions in GitHub issues, pull requests, commits, code comments or mailing lists.
2. Assigning an assumption a validity or unknown state in general.
3. Tracking assumptions or architecture knowledge through evolution in general.
4. Monitoring evidence decay or temporal validity of architectural decisions as a broad idea.
5. Using LLMs/RAG on ADRs or source repositories.
6. Detecting whether an implementation conforms to an ADR.
7. Using support/refute/insufficient-information labels in isolation.
8. Having a “benchmark” as an abstract contribution without distinguishing its unit, evidence timeline, annotations and evaluation from AssuEval, ADRMiner and general claim-verification work.
9. Being the “first” system or proving no equivalent exists based on this targeted audit.

## 5. Candidate research framing after this audit

### Candidate question (still provisional)

> For explicitly documented, checkable assumptions in ADRs, how reliably can methods retrieve repository artifacts that are eligible under a declared historical cutoff and classify artifact-level evidence relationships, and what measurable effect do temporal filtering and explicit abstention have on the precision and coverage of the resulting assumption assessments?

This wording is intentionally about the **evaluation question**, not a claim that the proposed method is the first to do it. If full-text comparison finds an equivalent method, narrow or change the question rather than retrofitting a novelty argument.

### Unit and temporal policy

- **Input unit:** one explicit, checkable assumption extracted from a frozen ADR version at a declared cutoff.
- **Evidence unit:** an individual repository artifact or a tightly defined evidence span with source, immutable revision/URL, event timestamp, retrieval timestamp, and timestamp-basis record.
- **Pair-level judgment:** `SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, or `INSUFFICIENT`.
- **Assumption-level judgment:** `SUPPORTED`, `CONTRADICTED`, or `UNCERTAIN`, under a predeclared aggregation rule.
- **Missingness:** no eligible candidate found, retrieval failure, partial retrieval, and unavailable/ambiguous timestamps must remain separate from contradictory evidence.
- **Decision time:** actual adoption time requires evidence. Otherwise, first ADR-introducing commit is an operational record-time proxy. Never call a proxy proof that an artifact is post-adoption.
- **Leakage prevention:** freeze the ADR version and repo snapshot/cutoff before retrieving later evidence. Do not assess a historical ADR using the latest ADR text or artifacts that were visible only after the allowed window. ATime is useful methodology precedent for temporal control.

### Minimum comparison design to consider after the pilot

Do not finalize this before literature and feasibility gates. Candidate comparisons:

1. A lexical/sparse baseline over the same eligible artifact window.
2. A non-LLM or simpler text-classification baseline for evidence-pair relations, where sufficient labeled data exists.
3. A history-aware evidence-grounded method with timestamp eligibility and provenance.
4. A temporal-filtering ablation or leakage stress test with clear labelling; a current-HEAD snapshot containing future knowledge is not a fair historically valid method.
5. An explicit-abstention analysis reporting both precision and coverage, not just aggregate accuracy.

Evaluate retrieval separately from pair relation classification and aggregate assumption status. Human agreement, repository-level splits, source/time leakage, class prevalence, uncertainty, and clustered cases per repository all matter. The planned 40-ADR pilot is a feasibility study, **not** a statistically powered confirmatory benchmark and not permission to claim generalized model accuracy.

## 6. Required next literature tasks

Priority sequence:

1. **Full-text side-by-side comparison:** AssuEval (2025), Assumption Miner (2023), Yang et al. (2021), RAAM, AADF/AAM, Su et al. (ICSA 2026), ADRMiner (ECSA 2026), Gilda & Gilda, and PACMI. Extract each work's exact task unit, assumptions source, relation/status labels, timestamp semantics, historical freezing, evidence provenance, dataset and annotation procedure, baselines, metrics, error analysis, and artifacts.
2. **Artifact verification:** identify the canonical ADRMiner Zenodo record (project notes mention both `20787572` and `20787585`); check code/data licenses, commit availability, dataset versioning, and whether source ADR text can legally be redistributed.
3. **Citation chasing:** backward and forward from AssuEval, Assumption Miner, Gilda & Gilda, Su et al., ADRMiner, Sentinel, PACMI, and ATime. Search title variants for assumption invalidation, assumptions in code review/issue discussions, evidence temporal consistency, architecture knowledge evolution, historical traceability, and temporal claim verification.
4. **Inspect ARC as a working neighbor:** determine whether it only manages manually written assumption entities and their states or has an unreported automated historical evidence pipeline. Inspect source and release docs; do not infer runtime behavior solely from README.
5. **Second-person screen:** have another reviewer independently screen a prespecified subset and record disagreements. Avoid having one author certify their own novelty claim.
6. **Decide on scope:** only after the above, judge whether the time-bounded relation-evaluation question is distinct and likely feasible enough to run the already-approved pilot.

## 7. Source and status corrections to make in local documents

- Replace the statement that Yang et al. (2025)/AssuEval remains unidentified with its confirmed publisher record and explicit verification limits.
- Promote EPIcuRus and UACFinder from unresolved terms to identified adjacent work, while preserving full-text/abstract verification depth accurately.
- Add Assumption Miner and the 2021 validity-label study as important direct prior work for assumption identification and validity classification.
- Add ARC as an inspected public tool (not peer-reviewed research) and characterize only the behaviors documented in its repository. Do not say no assumption management/validation tool exists.
- Add PACMI and ATime as 2026 preprints; mark their publication status accurately and do not treat the new preprint's own results as independently replicated.
- Treat Sentinel, ADRMiner, Su et al., Karan et al., Context Rot, the ICSA-C Stage 1 work, and GADR as relevant neighboring work with task-specific boundaries.
- Use **audit IN PROGRESS / novelty UNRESOLVED / pilot NOT STARTED** consistently.
- Retain the exact M0 sampling/feasibility decisions. No data collection, mock data, synthetic examples or app implementation is authorized by this addendum.

## 8. Scope and verification limitations

This addendum is a targeted independent follow-up current to 2026-10-18. The AssuEval description is grounded in the publisher's accessible abstract; assumption-tool identity and broad task boundaries are grounded in linked primary records/repositories; several listed papers have abstracts or metadata inspected but still require complete methods/results comparison. Preprints and theses are identified as such, not peer-reviewed papers. The existence of a paper is not proof that its implementation works, and a README is not a controlled evaluation. Searches have not exhausted all scholarly indexes, citation networks, theses, industry tools, or unpublished systems. No “no prior work exists” or “first” claim is supported.
