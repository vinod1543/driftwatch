# DriftWatch — Independent Close-Match Literature Audit

**Audit date:** 18 October 2026  
**Purpose:** Continue the independent review after Copilot integrated the 2026-10-18 v2 addendum.  
**State:** Targeted close-match audit; **IN PROGRESS**. Research novelty: **UNRESOLVED**. Feasibility pilot: **NOT STARTED**.  
**Important limitation:** This is not an exhaustive systematic review. Primary publisher pages and accessible full-text/preprint HTML were inspected for the studies identified below. For some works, only an abstract, README, or proceedings record was available. Inspection status is noted per entry; the conclusions are bounded by that evidence.

## 1. Executive conclusion

Copilot’s integration report is consistent with the project protocol: the four literature documents were updated, the local-link check reportedly passed, and the pilot remains unstarted. This independent follow-up adds a more granular comparison of the closest methods and highlights several methodological consequences.

The strongest prior-art warning is that multiple distinct subproblems already exist:

- assumption recovery and assumption lifecycle management;
- automated assumption extraction from code comments, commits, pull requests, issues, and mailing-list text;
- assumption-validity categories such as valid, invalid, conditional, and unknown;
- time-ordered assumption/decision representations and graph-based traceability;
- ADR mining and LLM-based ADR violation/conformance detection;
- automated conversion of design discussions into executable architecture checks;
- general provenance-aware memory invalidation and time-consistent software-engineering evaluation;
- simple two-snapshot detection of stale repository references.

The candidate task that remains worth testing is not any one of those broad concepts. It is the **empirical evaluation of artifact-level evidence relationships for a frozen, explicit ADR assumption under a declared historical cutoff**, with immutable artifact provenance, a separate aggregate assumption status, and explicit abstention/missingness. No evidence found in this targeted pass establishes that this exact combination is novel. The burden is to prove a meaningful task/evaluation distinction through close full-text comparison and citation chasing—not by renaming prior work.

## 2. Direct comparison findings

### 2.1 AssuEval — Yang, Liang & Ma (2025), *Science of Computer Programming*

**Primary sources:** [Publisher page](https://www.sciencedirect.com/science/article/abs/pii/S0167642324001412), [DOI](https://doi.org/10.1016/j.scico.2024.103218), [full-text preprint](https://arxiv.org/html/2401.03653).

**Inspection depth:** Publisher metadata/abstract and accessible full-text HTML inspected.

**What the paper actually studies:** Automated identification of sentence-level assumptions in TensorFlow and Keras GitHub artifacts. The paper identifies three classes: self-claimed assumptions (SCA), potential assumptions (PA), and non-assumptions (NA). The full text describes a 15,354-item dataset with 5,118 examples in each class. The authors collected commits, pull requests, and issues; the dataset includes commit messages and PR/issue title, body, and comments. The paper describes a first-author labeling process, followed by coauthor review and consensus. The publisher abstract reports ALBERT F1 = 0.9584 and Claude 3.5 Sonnet F1 = 0.8858 for this identification task.

**Overlap:** Strong prior art for detecting explicit/potential assumptions in GitHub text and constructing an assumption-identification benchmark. This makes assumption mining and a benchmark label alone indefensible as novelty claims.

**Important boundary:** Its task labels whether a text item is SCA, PA, or NA. They are not evidence-pair labels indicating whether a later artifact supports or contradicts a particular frozen ADR assumption. The reviewed methods do not describe the proposed DriftWatch-style historical cutoff and post-cutoff artifact assessment. The dataset was balanced by selecting the same number of PAs and NAs as the identified SCAs, so the benchmark’s class proportions must not be mistaken for natural repository prevalence.

**Research implication:** Compare the annotation unit, cutoff policy, provenance model, later-artifact relation labels, and leakage controls explicitly. Do not report AssuEval’s F1 scores as comparable to DriftWatch scores because the tasks and units differ.

### 2.2 Assumption Miner — Yang et al. (2023)

**Primary sources:** [Full-text preprint](https://arxiv.org/html/2303.06822), [paper PDF](https://ksiresearch.org/seke/dmsviva23paper/paper071.pdf), [artifact DOI](https://doi.org/10.5281/zenodo.7725115).

**Inspection depth:** Accessible full-text HTML and linked tool/artifact record inspected; software was not installed or executed.

**What the paper actually studies:** Assumption Miner collects GitHub issues, PRs, and commits; identifies self-claimed assumptions using assumption-related keywords; extracts matching sentences; uses a learned classifier for potential-assumption identification; and supports a knowledge graph organized by release, month, and day, including artifact-state changes such as PR publication, merge, and closure. The paper reports checks of data collection and assumption identification/extraction on several repositories. In the Keras/TensorFlow evaluation, the authors report that it identified 1,961 of 2,066 SCAs and correctly extracted 1,913 of those 1,961 identified SCAs.

**Overlap:** This is a particularly close method/tool antecedent. It already combines GitHub artifact collection, assumption extraction, time-organized knowledge, and graph representation. DriftWatch must not claim that extracting assumptions from repository artifacts or organizing them temporally is new.

**Boundary still requiring comparison:** The reviewed sections describe identification/extraction and a temporal graph of assumptions/artifact states. They do not establish an evaluation in which an individually frozen ADR assumption is paired with each later eligible repository artifact and labeled `SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, or `INSUFFICIENT`. The full method/artifact should be checked for any additional functionality not obvious in the paper sections reviewed.

**Research implication:** Assumption Miner is both a required related-work comparison and a potential discovery/extraction baseline candidate—not a drop-in replacement for DriftWatch’s proposed evaluation task.

### 2.3 Self-Claimed Assumptions in Deep Learning Frameworks — Yang et al. (2021)

**Primary sources:** [Full-text HTML](https://arxiv.org/html/2104.14208), [DOI](https://doi.org/10.1145/3463274.3463333).

**Inspection depth:** Accessible full-text HTML inspected.

**What the paper actually studies:** An exploratory study of 3,084 self-claimed assumptions from code comments in nine deep-learning frameworks. It classifies assumption validity as valid, invalid, conditional, or unknown, and describes the assumptions’ context and impacts. Crucially, the paper says it used the latest version of the source code for extraction rather than reconstructing a historical sequence of snapshots for the validity analysis. Its validity coding uses explicit indicators in the extracted text; when there is no validity indicator, the coding described in the paper treats the assumption as valid.

**Overlap:** Assumption-level validity states and the idea that validity can change over time are prior art.

**Boundary:** Those status categories are not equivalent to an independently annotated, time-bounded relation between a dated ADR assumption and individual later repository evidence. The coding shortcut based on explicit textual indicators also differs from judging evidence retrieved from a frozen history.

**Research implication:** Define the validity construct carefully. DriftWatch must show how statuses are inferred from eligible evidence and how uncertainty is handled, rather than merely adopting different label names.

### 2.4 Architectural Assumption Management (AAM) and AADF — Yang et al. (2018, 2017)

**Primary sources:** [AAM process, publisher](https://www.sciencedirect.com/science/article/pii/S0167642318303253), [AADF, publisher](https://www.sciencedirect.com/science/article/pii/S0164121217301966).

**Inspection depth:** Primary publisher abstracts/records inspected.

AAM explicitly includes making, description, evaluation, and maintenance of architectural assumptions and reports two studies involving 88 students and five practitioners. AADF has detail, relationship, tracing, and evolution viewpoints, assessed in two industrial cases. These works preclude claims that assumption evaluation, tracing, maintenance, or evolution are new concepts. The possible distinction would have to be the specific automated, historical evidence-assessment task and a defensible empirical comparison—not a new assumption graph or lifecycle label by itself.

### 2.5 ARC — public command-line tool (not a peer-reviewed paper)

**Source:** [GitHub repository and README](https://github.com/kegesch/arc).

**Inspection depth:** Public README/CLI reference inspected. No install, execution, or independent runtime test was performed.

The README describes a Git-friendly linked graph of requirements, assumptions, and decisions; ADR Markdown import as decisions; relationship tracing and impact queries; `arc validate` and `arc invalidate` commands for assumption states; a `diff` command across Git refs; and an `arc related <file>` command described as tracing rationale for a code file via Git history.

**Overlap:** ARC demonstrates that a usable assumption/decision traceability and manual validation workflow is already implemented as a public tool. DriftWatch cannot claim there is no assumption management or validation tool.

**Boundary evidenced by the README:** The documented `validate`/`invalidate` commands are explicit state-setting actions. The README does not establish an automated pipeline that retrieves temporally eligible later artifacts and evaluates artifact-level support/contradiction relations. Because the code was not run or fully reviewed, this is a boundary of the documentation inspected—not a universal claim about all implementation behavior.

**Research implication:** Classify ARC as a relevant living tool, not peer-reviewed evidence of performance. A later code-level comparison is warranted before finalizing novelty language.

### 2.6 ADR violation detection — Su et al. (ICSA 2026)

**Primary sources:** [Full-text preprint](https://arxiv.org/html/2602.07609), [publisher DOI](https://doi.org/10.1109/ICSA66085.2026.00007).

**Inspection depth:** Accessible full-text HTML and conference metadata inspected.

The paper analyzes 980 ADRs across 109 GitHub repositories and extracts 1,471 decisions, using an LLM-based primary screen with three additional LLM validators and expert evaluation. It distinguishes compliant, not compliant, and “Code Is Insufficient to Answer.” Its reported results highlight that the insufficient-information class is especially difficult and that code-only evidence cannot resolve organizational, deployment, or cost-related decisions.

**Overlap:** A close modern comparator for LLM-based ADR analysis, evidence retrieval, multi-model validation, uncertainty labels, and empirical evaluation.

**Boundary:** The target judgment is whether implementation code complies with an ADR decision—not whether each later repository artifact supports or contradicts an assumption underlying the ADR. The inspected study design focuses on compliance with decisions in code; historical replay against a declared pre-evidence cutoff is not described as a central study variable.

**Research implication:** A task-label distinction alone is weak. DriftWatch must demonstrate that evaluating assumption–evidence pairs under explicit temporal eligibility answers a different, useful, measurable question.

### 2.7 ADRMiner / ADR text mining — Miccio, Tommasel & Diaz-Pace (ECSA 2026)

**Primary sources:** [Official Springer proceedings chapter](https://doi.org/10.1007/978-3-032-39236-7_13), [full-text preprint](https://arxiv.org/html/2609.07375).

**Inspection depth:** Official Springer conference chapter page and accessible full-text preprint inspected.

The ECSA 2026 chapter applies text mining, topic modeling, LLM classification, and template-compliance checks to ADRs from roughly 550 open-source repositories. The full text expressly says that, because the study did not focus on temporal evolution, it retrieved the latest available version of each ADR. It reports that alternatives, decision drivers, and some quality concerns are often under-documented.

**Overlap:** A current ADR corpus, analysis pipeline, and ADR classification baseline are already available. The work also raises a direct feasibility concern: ADRs can omit the information needed to identify a clean, testable assumption.

**Boundary:** It studies ADR content/taxonomies/template quality, not historical evidence assessment of a frozen assumption. Latest ADR text should not be treated as the historical text available when the decision was recorded.

**Research implication:** If ADRMiner or any other corpus is used as a discovery frame, reconstruct eligible revisions and history independently and verify reuse terms. The reported artifact identifier discrepancy in the project documents remains unresolved until checked against the canonical artifact records.

### 2.8 Turning design discussions into executable architectural tests — Lucena, Alves & Brunet (ECSA 2026)

**Primary source:** [Official Springer chapter](https://doi.org/10.1007/978-3-032-39236-7_15). Springer states “First Online: 07 October 2026,” while its suggested formal citation displays the chapter year as 2027. For consistency, record both the ECSA 2026 conference context and the publisher citation year when preparing the final bibliography; do not silently conflate first-online date with the citation year.

**Inspection depth:** Publisher chapter and abstract inspected.

This recent study applies Codestral to about 10,500 design-related GitHub pull-request comments to generate ArchUnit tests. It reports that, excluding cases where no meaningful test could be generated, 97% of outputs were syntactically valid and 67% had at least partial semantic alignment with the intended constraint.

**Overlap:** Natural-language architectural intent in repository discussions is already being transformed into executable conformance checks. This strengthens the need to separate explicit assumption validity assessment from architectural constraint/test generation and implementation conformance.

**Boundary:** The target is generating executable tests from design discussions. It is not, as described by the publisher abstract, the same as labeling later repository artifacts as evidence for or against a frozen ADR assumption.

**Research implication:** Include this paper as a close 2026 neighbor, and compare input artifact, task unit, output, evidence provenance, time policy, and evaluation.

### 2.9 Temporal validity framework — Gilda & Gilda (2026 preprint)

**Primary source:** [Full-text preprint](https://arxiv.org/html/2601.21116).

**Inspection depth:** Accessible full-text HTML inspected; preprint, not treated as an independently replicated production evaluation.

The paper proposes the First Principles Framework for epistemic status and temporal validity, with formalized aggregation properties and an anonymized reference implementation described as an existence proof. It reports a retrospective two-project audit of 62 ADRs, with stale evidence detected for 14 decisions (about 23%), and an average reported evidence-validity window of 53 days.

**Overlap:** This is direct conceptual prior art for temporal validity of architectural decisions, evidence decay, and conservative aggregation. The numbers are from the authors’ retrospective audit of two internal projects and should not be generalized to public repositories without replication.

**Boundary:** The paper is a framework/proposal with a retrospective audit, not evidence that a public, human-annotated benchmark for artifact-level ADR assumption–evidence relations already exists. But it is close enough that any such claim needs a full comparison of the reference implementation and methodology.

**Research implication:** DriftWatch cannot claim the broad idea of temporal decision validity is new. The candidate value is an operationalized, reproducible historical evidence-assessment evaluation—if no equivalent is found.

### 2.10 PACMI — Wang et al. (October 2026 preprint)

**Primary source:** [Full-text preprint](https://arxiv.org/html/2610.05732).

**Inspection depth:** Accessible full-text preprint inspected; arXiv preprint dated 5 October 2026, not treated as peer-reviewed or independently replicated.

PACMI represents memories and new evidence in a provenance graph, classifies evidence–memory relations, propagates validity changes through typed dependencies, and uses a four-state validity lattice. Its diagnostic benchmark contains 100 cases and 300 queries across five domains. The paper reports performance on that controlled benchmark, including the authors’ claim of a significant paired difference in final-answer accuracy versus their strongest baseline; the propagation ablation improves memory-state correctness, while its final-answer difference does not reach the reported significance threshold.

**Overlap:** This is a strong adjacent threat to broad novelty claims about provenance graphs, evidence–claim relation classification, temporal invalidation, validity states, and uncertainty-aware retrieval.

**Boundary:** PACMI focuses on long-term LLM-agent memory across domains, rather than a public software-repository benchmark centered on explicit ADR assumptions and historical repository artifacts. That domain/task difference may matter, but cannot be assumed to be enough.

**Research implication:** DriftWatch must be more specific than “provenance-aware evidence classification” or “stale premise detection.” Its proposed repository-time protocol and architecture-assumption evaluation must be the main empirically tested object.

### 2.11 ATime — time-consistent repository evaluation (March 2026 preprint)

**Primary source:** [Full-text preprint](https://arxiv.org/html/2603.26137).

**Inspection depth:** Accessible full-text preprint inspected.

ATime snapshots a repository at time \(T_0\), builds knowledge only from artifacts available by that snapshot, and evaluates tasks derived from pull requests merged during a future interval \((T_0,T_1]\). It explicitly addresses temporal contamination and prompt/task construction as threats to evaluation validity.

**Overlap:** It does not assess ADR assumption validity, but supplies directly relevant methodology for avoiding future-information leakage in a repository-evolution benchmark.

**Research implication:** DriftWatch’s cutoff must be operational, immutable, and auditable. The protocol should separate the historical knowledge snapshot from the later evidence window and record each artifact’s event time versus retrieval time. When adoption time is unknown, results must be described as proxy-relative to ADR-record time.

### 2.12 Context Rot — two-snapshot staleness detection (June 2026 preprint)

**Primary source:** [Full-text preprint](https://arxiv.org/html/2606.09090).

**Inspection depth:** Accessible full-text preprint inspected.

This study adapts an existing documentation consistency checker to AI configuration files. It compares code-element references present at a configuration file’s first commit with those present at current HEAD. Across 356 repositories and 612 configuration files, it reports 230 stale references; among 50 inspected detected elements, 32 were judged genuine, 12 false positives, and six ambiguous by one annotator.

**Overlap:** It shows a lightweight history-based staleness baseline can provide useful, imperfect signals in real repositories.

**Boundary:** It detects syntactic references to code elements disappearing between snapshots—not semantic support/contradiction of an architectural assumption.

**Research implication:** Consider a deterministic reference/temporal baseline where assumptions contain identifiable entities, paths, APIs, or versions. Do not claim the broader semantic task is solved by a lexical two-snapshot check.

### 2.13 Automated identification of architecture-erosion symptoms — Li et al., arXiv version updated July 2026

**Primary source:** [arXiv:2306.08616](https://arxiv.org/abs/2306.08616).

**Inspection depth:** Current arXiv/indexed abstract inspected; this work’s history and peer-review status need to be checked against the source before final citation.

This line classifies architecture-violation symptoms from code-review comments using ML, DL, and LLMs; the indexed abstract reports GPT-4o F1 of 0.851 and a controlled experiment in which detected symptoms improved developers’ violation-detection rate. It is adjacent to finding architecture problems in repository text, but is not, as described in the abstract, a temporal ADR-assumption evidence relation task.

**Research implication:** Add it to the direct-neighbor set and inspect the latest version / official publication status. Do not rely solely on the preprint’s original 2023 ID or assume that its current version was unchanged.

### 2.14 Additional adjacent input-generation research

**GADR (August 2026 preprint):** [paper](https://arxiv.org/abs/2608.17694), [public artifact](https://github.com/ldcss/GADR). Generates ADR drafts from meeting transcripts, using a multi-stage agentic workflow and retrieval enrichment; the paper reports initial evaluation on five real meeting transcripts, four senior architects, and fifteen students. Its main task is ADR creation, not later evidence assessment, but its discussion of transcript-unfaithful enrichment reinforces the need for provenance and human-grounded labels when extracting architectural intent.

**FEVER (2018):** [ACL Anthology](https://aclanthology.org/N18-1074/). Generic evidence-grounded claim verification already uses supported/refuted/insufficient-information categories. Such categories are not novel alone; the question is the software-architecture-specific evidence unit and historical protocol.

## 3. What this changes in DriftWatch’s research framing

### Claims to avoid

Do not claim novelty for:

- identifying or extracting assumptions from GitHub artifacts;
- tracking assumptions by release, month, or day;
- assigning assumption validity labels such as valid/invalid/conditional/unknown;
- assumption evaluation, traceability, lifecycle management, or evolution in general;
- generic provenance graphs, evidence–claim relation labels, invalidation propagation, or temporal validity;
- LLM/RAG analysis of ADRs or source repositories;
- architecture conformance or generating architectural tests;
- a benchmark merely because it contains annotations.

### Candidate question (still provisional)

> For explicitly documented, checkable assumptions in ADRs, how reliably can methods retrieve repository artifacts eligible under a declared historical cutoff and classify artifact-level evidence relationships, and what measurable effect do temporal filtering and explicit abstention have on the precision and coverage of resulting assumption assessments?

This is a question to test against prior art—not a novelty statement. It may still overlap with an existing method not identified in this targeted pass.

### Potential contribution should be phrased as an empirical study first

A careful candidate contribution is:

> An empirical evaluation of historical, evidence-linked assessment of explicit ADR assumptions, separating artifact-level support/contradiction judgments from assumption-level status aggregation and measuring the effects of temporal eligibility and abstention.

Treat a reusable public benchmark/dataset as a conditional outcome, not an assumed contribution. It depends on the pilot yielding enough genuinely annotatable cases, on inter-annotator reliability, on stable artifact/time provenance, and on data rights allowing the planned distribution.

## 4. Methodological implications

1. **Freeze before retrieving:** freeze an ADR revision and the repository snapshot/cutoff. Retrieve candidate evidence only from the declared later window for the history-aware condition. Never use later ADR edits as if they were present at the cutoff.
2. **Distinguish adoption time from record time:** use verified adoption time only when evidence supports it; otherwise label the ADR-introducing commit as a proxy. Do not call evidence after that proxy proof of post-adoption evidence.
3. **Separate tasks:** evaluate assumption identification, evidence retrieval, pair-level relation classification, and aggregate assumption status separately. AssuEval scores concern identification and do not replace any of these downstream evaluations.
4. **Do not collapse missingness:** a completed search with no eligible candidate evidence, retrieval failure, partial retrieval, temporal uncertainty, irrelevant evidence, and contradictory evidence are different states.
5. **Predeclare aggregation:** before full annotation, specify what evidence is sufficient for an assumption-level status and what happens if evidence conflicts. One contradictory-looking artifact should not automatically invalidate an assumption if scope, date, conditions, or context do not match.
6. **Measure coverage as well as accuracy:** report abstention/uncertainty and precision–coverage trade-offs. A method that declines to assess difficult cases may have high conditional accuracy but low coverage.
7. **Use fair baselines:** candidate baselines include deterministic keyword/entity matching and lexical retrieval/classification over the same eligible window. A current-HEAD-only system is not historically fair if it can see future information; any such condition must be labelled a leakage/snapshot comparison, not a clean baseline.
8. **Avoid premature model training:** the approved 40-ADR pilot is for feasibility and annotation workability, not a powered model benchmark. The sample size and data quality must be decided from the approved pilot outcomes, not from desired results.
9. **Keep source licensing separate from software licensing:** a code artifact’s open-source licence does not automatically grant permission to redistribute ADR contents taken from many source repositories.

## 5. Next literature work—priority order

1. Complete side-by-side full-text extraction for AssuEval, Assumption Miner, the 2021 validity study, AAM/AADF, Su et al., ADRMiner, Gilda & Gilda, PACMI, and the ECSA 2026 architectural-test study. Record each task’s unit, source artifact, labels, cutoff/time semantics, data and annotation construction, baselines, metrics, repository split, threats, and available artifacts.
2. Inspect ARC's code and tests enough to confirm whether `arc related`, ADR import, or other commands implement any automated evidence extraction/classification not stated in its README. Do not infer tested behavior from CLI documentation alone.
3. Follow backward and forward citations from Assumption Miner, AssuEval, AAM/AADF, Gilda & Gilda, Su et al., ADRMiner, PACMI, ATime, and the 2026 design-discussion-to-tests paper. Search alternate terms around assumption invalidation, repository-history evidence, historical claim verification, rationale change, decision evidence decay, and architectural assumption evolution.
4. Reconcile the ADRMiner artifact record IDs noted in the project docs (including `20787572` and `20787585`, plus any alternate link surfaced in prior notes) against the official publisher paper and Zenodo record metadata. Do not choose an identifier by guess.
5. Have a second reviewer screen a prespecified subset of close-work papers and record agreements/disagreements. One author’s own search is not an independent novelty certification.
6. Only after the direct comparison, decide whether the candidate question remains distinguishable and adequately bounded. Then complete the approved pilot’s preflight and rights/data-handling checks before starting collection.

## 6. Status and limits

- Research audit: **IN PROGRESS**.
- Research novelty: **UNRESOLVED**.
- Feasibility pilot: **NOT STARTED**.
- No public repositories were collected for DriftWatch in this audit.
- No sample rows, synthetic annotations, or dummy research data were created.
- No application was implemented or evaluated here.
- Findings about papers/tools are reported at the evidence depth stated above. The linked articles and repositories should be retained in the project’s search log; the audit must not be marked complete until the remaining citation chasing and independent screening are done.
