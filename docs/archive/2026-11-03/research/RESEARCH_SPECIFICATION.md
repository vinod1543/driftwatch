# DriftWatch Research Specification

> **Scope notice — 3 November 2026:** this document remains the repository-only study specification and retains its historical protocol meaning. The complete college product and prospective combined repository/runtime study are now planned in [FULL_SYSTEM_RESEARCH_PLAN.md](../../../research/FULL_SYSTEM_RESEARCH_PLAN.md) and [MASTER_PLAN.md](../../../planning/MASTER_PLAN.md). Earlier product exclusions here do not remove required final features. No earlier sampling/annotation results are retroactively relabeled as combined-evidence results.

**Document state:** Provisional research framing. No contribution, novelty, or result is established.

## Evidence and status

- **Confirmed:** The intended topic is evidence-grounded assessment of assumptions behind architectural decisions using repository evolution. The targeted audit and dated comparison memos identify substantial prior work; per-entry verification depth and limits are recorded in [RELATED_WORK_MATRIX.md](<../../../research/RELATED_WORK_MATRIX.md>) and [LITERATURE_SEARCH_LOG.md](../../../research/LITERATURE_SEARCH_LOG.md). The primary-source comparison memo was read locally for this integration; its linked external sources were not independently reopened.
- **Proposed:** Research questions and candidate contributions below guide feasibility and literature work.
- **Open:** Whether suitable cases exist, whether independent annotators can agree, whether automation is reliable, and whether a sufficiently distinct contribution remains after the literature audit is completed.
- **Project-lead-approved working defaults (2026-10-17):** Pilot sampling targets, explicit-assumption primary scope, temporal proxy policy, labels, double annotation, one-expansion limit, and practical feasibility gate; see [M0_DECISION_RECORD.md](../../../planning/M0_DECISION_RECORD.md) and [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md).
- **Open:** Pilot remains **NOT STARTED** pending pre-flight/data-handling checks; final research question and contribution scope remain conditional on pilot outcomes and further literature verification.
- **Implemented / verified / evaluated:** No system, benchmark, or experiment exists. The first-pass audit includes works whose metadata and/or content were inspected at differing depths; it is not a complete or exhaustive review, and some close-work comparisons remain outstanding.
- **Current state:** Literature audit **IN PROGRESS**; novelty **UNRESOLVED**; feasibility pilot **NOT STARTED**; application implementation **NOT STARTED**. See [PROJECT_STATUS.md](../../../../PROJECT_STATUS.md) for the current project record.

## Provisional problem

Given an ADR and a declared repository-history cutoff, identify decision assumptions, retrieve relevant later repository artifacts, and assess whether the observed evidence supports, contradicts, or leaves each assumption uncertain. The task is bounded to observable repository evidence; repository silence does not establish falsity, and an assumption's status does not establish whether the decision was correct.

## Literature-grounded framing and interpretation

**Findings supported at the source depth recorded in the matrix:** Assumption extraction, validity categories, temporal organization, provenance graphs, generic support/refute/unknown outcomes, assumption-management frameworks, ADR mining, and ADR conformance are prior art. Existing records include full-text/preprint inspections, publisher abstracts/metadata, and tool README evidence, with limits stated per source. AssuEval's SCA/PA/NA labels and identification metrics concern sentence-level identification, not evidence relations for a frozen ADR assumption; its balanced classes are not repository prevalence. Su et al.'s code-compliance labels and architectural-test generation are related but distinct from assumption validity. ARC is an actual public assumption/decision-management CLI, but its explicit validation/invalidation operations do not establish automated later-artifact evidence classification. The new memo's STALE, MemConflict, and All-Mem summaries are adjacent general-memory work, but their underlying sources were not independently inspected during this integration. Do not turn a preprint, abstract, metadata record, or README into stronger evidence than it provides.

**Evidence-level versus assumption-level labels:** An evidence relationship is a judgment about one artifact–assumption pair (`SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, `INSUFFICIENT`). An assumption-level status (`SUPPORTED`, `CONTRADICTED`, `UNCERTAIN`) aggregates the eligible evidence under an explicit sufficiency rule. They are different units and must not be collapsed or derived by mechanical label counts. Conflicting eligible evidence must be retained. No candidate evidence, an empty search, retrieval failure, incomplete retrieval, and temporal uncertainty are distinct states and do not by themselves mean contradiction. `CONTRADICTED` describes the assumption relative to the specified evidence and does not prove the architectural decision was wrong.

**Interpretation and hypothesis about DriftWatch:** Candidate question (provisional):

> For explicitly documented, checkable assumptions in ADRs, how reliably can methods retrieve repository artifacts eligible under a declared historical cutoff and classify artifact-level evidence relationships, and what measurable effect do temporal filtering and explicit abstention have on the precision and coverage of resulting assumption assessments?

The unit is one frozen explicit ADR assumption, a temporally eligible later artifact/evidence span, its artifact-level relation label, and a separate assumption-level aggregate. This is a question to test against prior work, not a novelty claim. A reusable public benchmark is conditional on enough real cases, annotator agreement, reproducible time/provenance, and data rights permitting release. The candidate distinction may overlap with prior methods; close full-text comparison, backward/forward citation chasing, and independent second-reviewer screening remain necessary. Do not claim DriftWatch is first or that assumption extraction, validity categories, temporal validity, provenance graphs, or supported/refuted/insufficient labels are individually novel.

**Planned comparisons (provisional, conditional on feasibility and later protocol approval):** Compare a lexical/identifier retrieval baseline, a current-snapshot-only baseline, and a historically filtered evidence-retrieval/assessment method. Evaluate retrieval separately from pair-level relation classification and assumption-level aggregation. Independently annotate a prespecified subset under the approved two-annotator policy; measure agreement separately for assumption identification/checkability, artifact-pair relation, and aggregate status, preserving initial labels and adjudication. Compare method outputs against the human-labeled units, report abstention/coverage alongside precision, and stratify errors for missing, conflicting, or temporally uncertain evidence. These are candidate experimental comparisons, not completed work or a change to M0.

See the [literature audit plan](../../../research/LITERATURE_AUDIT_PLAN.md), [related-work matrix](<../../../research/RELATED_WORK_MATRIX.md>), [search log](../../../research/LITERATURE_SEARCH_LOG.md), [M0 decision record](../../../planning/M0_DECISION_RECORD.md), and [pilot execution plan](../../../research/PILOT_EXECUTION_PLAN.md). M0 defaults were approved by the project lead on 2026-10-17. That approval authorizes preparing to execute the pilot under the frozen protocol, not bypassing pre-flight or data-handling checks, and it does not authorize full benchmark construction or implementation.

## Research questions

- **RQ1 — Feasibility:** In repositories selected under a documented sampling frame, what proportion of screened ADRs yield identifiable assumptions, checkable assumptions, later evidence, and independently annotatable cases?
- **RQ2 — Human reliability:** Can trained annotators consistently identify assumptions, judge evidence relevance, and assign relation labels and aggregate statuses under provisional guidelines?
- **RQ3 — Automated assessment:** On a leakage-controlled benchmark, how do candidate automated methods perform on assumption identification, evidence retrieval/ranking, evidence-relation classification, and aggregate status compared with meaningful baselines and human agreement?
- **RQ4 — Error sources:** Which stages, artifact types, temporal ambiguities, and evidence patterns account for major errors or uncertainty?
- **RQ5 — Component value (conditional):** Do evidence retrieval, explicit temporal filtering, and provenance-grounded language-model assistance improve measured outcomes over simpler alternatives?

RQ1 and protocol development are required before full implementation. The approved working pilot targets approximately 40 ADRs from approximately 10 public GitHub repositories, aiming for at least 8 repositories and roughly 4 ADRs per repository, with seed `20261017`; the [execution plan](../../../research/PILOT_EXECUTION_PLAN.md) specifies the preferred ADRMiner discovery frame, fallback search, and six-month opportunity window. It permits at most one approximately 20-ADR expansion only under the approved inconclusive criteria (including 5–9 annotatable cases across at least 3 repositories, or specified breadth/frame limitations). The practical threshold to proceed to benchmark design is at least 10 independently annotatable cases across at least 5 repositories, workable annotation, reproducible access, acceptable data handling, and a bounded question supported by literature. The 30%/50%/50% funnel percentages are contextual indicators only, not standalone gates. This is not a representative sample or a statistical-power threshold. Screening sample, independent annotation subset, and eventual benchmark are distinct. RQ2 is necessary to assess annotation workability and benchmark interpretability, not to claim definitive validation from pilot agreement. RQ3 and RQ4 require a viable benchmark. RQ5 is conditional on pilot feasibility and resource availability.

## Potential contributions (not claims)

Candidate contributions to investigate—not assert—include:

1. A carefully operationalized task for linking ADR assumptions to later repository evidence.
2. A human-annotated, provenance-rich benchmark, if feasible and ethically shareable.
3. An evaluation of automated evidence retrieval and relation assessment with temporal/leakage controls.
4. Empirical analysis of ambiguity, retrieval failure, disagreement, and evidence types.

The literature audit must determine whether and how these differ from prior ADR analysis, software traceability, architecture conformance/drift, repository mining, and evidence-grounded NLP systems. Novelty is undecided.

## Key concepts requiring operational definitions

ADR; architectural decision; decision time; assumption; atomic/checkable assumption; observable evidence; source artifact; event time versus retrieval time; evidence relevance; relation label; aggregate status; independent annotation; annotatability; missingness; retrieval coverage.

Use controlled labels in [ANNOTATION_GUIDELINES.md](../../../research/ANNOTATION_GUIDELINES.md). Do not treat implementation conformance as assumption validity.

## Competing explanations for observed performance

- Apparent assessment accuracy could arise from lexical overlap or artifact popularity rather than grounded reasoning.
- Strong results could reflect a benchmark dominated by explicit, easy assumptions or a small number of repository conventions.
- Poor results could reflect irrecoverable ambiguity in ADRs rather than model limitations.
- High agreement could be inflated by shared guidelines, correlated annotators, or easy cases; report prevalence and category-specific agreement.
- Retrieval gains may be caused by temporal leakage, duplicate artifacts, or repository-specific identifiers.
- Evidence absence may indicate retrieval limitations or poor documentation, not a false assumption.

## Assumptions requiring validation

- A useful number of public, ethically usable ADRs contain identifiable assumptions.
- Some assumptions can be made sufficiently atomic and checkable without over-interpreting author intent.
- Actual decision-adoption time can be distinguished from the first ADR-introducing commit in enough cases; proxy-based evidence can be interpreted as relative to ADR-record time and tested for temporal sensitivity.
- Later repository artifacts can be temporally ordered and linked with sufficient provenance.
- Independent annotators can apply the distinction between support, contradiction, and uncertainty.
- Candidate baselines and source snapshots can be constructed without leakage.
- Data collection, storage, and release are compatible with applicable licenses, privacy, and research-ethics requirements.

## Claims not to make without evidence

- That DriftWatch is novel or first of its kind.
- That repository evidence establishes real-world architectural truth or runtime outcomes.
- That missing evidence means an assumption is contradicted.
- That a contradicted assumption makes the decision wrong.
- That a system is reliable based on anecdotal examples or a single aggregate score.
- That any benchmark is representative absent a sampling argument.
- Any dataset size, prevalence, annotation agreement, accuracy, cost, or performance result not actually measured under a recorded protocol.

## Study sequence and gates

1. Complete outstanding close-work comparisons and further verification in the [literature audit plan](../../../research/LITERATURE_AUDIT_PLAN.md), matrix, and search log. The AssuEval record includes 15,354 balanced SCA/PA/NA items and identification-task metrics as reported by prior audit materials; verify source details directly before final scholarly use and do not treat those labels/metrics as evidence-relation assessment or natural prevalence. Compare Assumption Miner, Yang et al. (2021), Su et al. (2026), Gilda & Gilda, PACMI, ATime, ARC, Sentinel, Context Rot, and architecture conformance-test generation at the precise source depth still outstanding. Inspect STALE, MemConflict, and All-Mem papers directly; their local-memo summaries remain unverified here. Compare exact units, evidence, time policies, labels, baselines, and evaluations; conduct backward/forward citation chasing and independent second-reviewer screening. Reconcile ADRMiner's approximately 300 versus 547/approximately 550 counts against full-text methods and verify Zenodo record/version metadata by direct official-source checks; do not claim record IDs redirect unless the exact URL/HTTP behavior is checked and logged. Then reassess whether any bounded contribution remains.
2. Execute the project-lead-approved staged [feasibility pilot](../../../research/FEASIBILITY_PILOT.md) only after completing the [execution-plan pre-flight](../../../research/PILOT_EXECUTION_PLAN.md), including source terms, data handling, retention/access controls, and annotator assignments. Approval of defaults is not evidence that these checks are complete.
3. Follow the approved [annotation guidelines](../../../research/ANNOTATION_GUIDELINES.md) and record any pre-execution protocol amendment.
4. Only if feasibility, literature, and scope gates pass, approve the [experiment plan](EXPERIMENT_PLAN.md) and consider conditional milestones in [IMPLEMENTATION_PLAN.md](../planning/IMPLEMENTATION_PLAN.md).

Pilot-based claims must distinguish evidenced adoption-time cases from proxy/unknown-time cases. When the first ADR-introducing commit is used as a proxy, results are relative to ADR-record time and do not establish that evidence postdates actual adoption. The pilot's practical proceed-to-benchmark-design threshold does not determine the sample size or statistical power of the eventual evaluation.
