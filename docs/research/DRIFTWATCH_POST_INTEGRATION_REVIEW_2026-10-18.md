# DriftWatch — Post-Integration Review and Independent Research Corrections

**Review date:** 2026-10-18  
**Purpose:** Reconcile Copilot's latest literature-integration report with observed validation evidence and a small follow-up check of primary/public sources. This is not a completed literature review and establishes no novelty claim.

## 1. Review of the Copilot report

Copilot reports that it modified:

- `docs/research/LITERATURE_AUDIT_PLAN.md`
- `docs/research/LITERATURE_SEARCH_LOG.md`
- `docs/research/RELATED_WORK_MATRIX (1).md`
- `docs/research/RESEARCH_SPECIFICATION.md`

It reports 28 local Markdown path links checked with no broken paths. That check result is recorded as reported by Copilot.

Two issues remain:

1. `PROJECT_STATUS.md` was not among the files modified, despite the repository's permanent instruction that meaningful milestone changes be reflected there.
2. Two content-validation commands exited with code `1` (the transcript records failed executions at the checks around lines 429 and 460) before the final report states that content checks passed. This may be due to brittle assertions or real documentation inconsistencies, but the transcript does not provide an itemized successful rerun. Do not claim content validation passed until each condition has an explicit result and the final process exits successfully.

## 2. External source checks and corrections

### 2.1 ADRMiner artifact record: canonical latest record can be clarified

Official Zenodo pages checked:

- v1.0.0 record: https://zenodo.org/records/20735795
- v1.0.1 record: https://zenodo.org/records/20787572
- v1.0.1 record: https://zenodo.org/records/20787585

Both 20787572 and 20787585 display an ADRMiner v1.0.1 entry. However, the official `20787572/latest` URL resolves to `20787585`, and `20735795/latest` also resolves to `20787585`. The most defensible current citation is therefore **Zenodo record 20787585 as the canonical latest record**, while retaining the other IDs in the search log as alternate/earlier surfaced record URLs. Avoid saying the discrepancy is still wholly unresolved; record the observed redirect behavior and the date checked. Do not infer the cause of the duplicate-looking record unless maintainers or Zenodo metadata establish it.

The v1.0.1 record describes an artifact with a curated ADR dataset, manually annotated calibration/evaluation samples, preprocessing, topic-modeling and LLM-classification notebooks, a non-LLM baseline, and analysis outputs. It reports the study corpus as 4,316 ADRs from 547 open-source projects. Source: https://zenodo.org/records/20787585

A count inconsistency still requires reconciliation against the final paper: the ECSA conference-program abstract describes roughly 300 repositories, while the artifact/publisher-associated materials describe 547 projects/repositories. Treat these as differing reported counts until the final methods section explains the corpus stages; do not silently harmonize them. Sources: https://conf.researchr.org/details/ecsa-2026/ecsa-2026-technical-track/22/A-Text-Mining-and-Classification-Approach-for-Analyzing-Architecture-Decision-Records and https://zenodo.org/records/20787585

### 2.2 ARC is a public assumption/decision management tool, not yet a verified research competitor

Repository: https://github.com/kegesch/arc

The README describes a CLI for a linked graph of architecture decisions, requirements, and assumptions, including commands to trace/impact/check relationships and mark assumptions validated or invalidated. The repository is publicly viewable and shows an MIT license. The README/source tree is evidence of implemented intent, not independent proof of effectiveness. No peer-reviewed evaluation was established by this check. Compare it as an existing assumption-management artifact; do not describe it as doing temporally bounded raw repository-evidence classification unless code inspection proves that capability.

### 2.3 An additional adjacent tool called `drift`

Repository: https://github.com/mick-gsk/drift
Study document: https://github.com/mick-gsk/drift/blob/main/docs/STUDY.md

The repository describes a Claude Code plugin and standalone static analyzer for symbol duplication and structural boundaries/import drift across several programming languages. Its study document reports repository scans and a benchmark of architectural drift detection. This is an important adjacent implementation to list in a tool landscape because it handles structural drift and uses a similar name, but the README/study content inspected does not indicate ADR-assumption validity assessment or evidence-level support/contradiction labels. Record it as adjacent, not a direct task-equivalent competitor. Treat performance figures as author-reported until independently reproduced.

### 2.4 PACMI: important overlap, but its current benchmark does not induce the evidence graph from raw text

Preprint: https://arxiv.org/abs/2610.05732 (submitted 2026-10-05)

The paper describes provenance graphs, typed relations between new evidence and existing memory, a four-state validity lattice, non-destructive preservation of historical records, and a 100-case/300-query diagnostic benchmark across five domains. Its limitations section explicitly says pre-update dependency edges are provided by annotation and that graph induction from raw memory text is not studied. It also notes its current benchmark labels are deterministic from graph topology, making some propagation metrics diagnostic rather than evidence of comparative advantage. Therefore PACMI is a strong neighbor for generic provenance-aware invalidation, temporal validity, and relation labels, but not proven to solve historical ADR assumption assessment from raw repository sources. Cite the limitation, not just its headline performance.

### 2.5 ATime: temporal evaluation precedent, with an incomplete main comparison

Preprint: https://arxiv.org/abs/2603.26137 (submitted 2026-03-27)

ATime freezes repository knowledge at T0 and derives evaluation tasks from PRs merged in a future interval. This is a relevant precedent for preventing temporal leakage in DriftWatch's benchmark. Its own discussion says the currently reported experiments are a baseline-characterization/calibration study and do not yet include the paired knowledge-augmented-versus-baseline deltas that would complete the causal comparison. Use it for the temporal evaluation design principle, not as evidence that it has already validated an assumption-assessment method.

### 2.6 UACFinder and EPIcuRus are adjacent but task-different

- UACFinder: https://doi.org/10.1145/3375405. It mines syntactic carriers of unspecified assumptions in medical cyber-physical-system design models; domain experts validate whether candidates actually carry assumptions. It is not a later-repository-evidence status classifier.
- EPIcuRus: https://github.com/SNTSVV/EPIcuRus and https://doi.org/10.1145/3368089.3409737. It synthesizes environment assumptions for component requirements using search-based testing, machine learning, and model checking. Its notion of assumption and evidence differs materially from ADR rationale and historical repository artifacts.

Keep them in adjacent-method categories, not as direct competitors.

### 2.7 Latest architecture/ADR research already in the matrix still matters

- Gilda & Gilda (2026 position/framework preprint): https://arxiv.org/abs/2601.21116 — epistemic status, temporal validity, conservative aggregation, evidence decay, and a small two-project retrospective audit. Its stated results are author-reported and not independently replicated by this review.
- Su et al. (ICSA 2026): https://arxiv.org/abs/2602.07609 — 980 ADRs across 109 repositories, with explicit uncertainty (`Code Is Insufficient to Answer`) in architectural decision violation detection.
- Miccio Palermo, Tommasel & Diaz-Pace (ECSA 2026): https://arxiv.org/abs/2609.07375 and the official proceedings at https://link.springer.com/book/10.1007/978-3-032-39236-7 — ADR mining/classification and template compliance at scale; the corpus count above needs reconciliation between venue and artifact descriptions.
- Lucena, Alves & Brunet (ECSA 2026): official proceedings table of contents at https://link.springer.com/book/10.1007/978-3-032-39236-7 — generates architectural tests from design discussion/comments. This is relevant to decision enforcement, not an equivalent assumption-evidence validity classifier.

## 3. Research interpretation

The proposed contribution remains a **candidate only**:

> For explicitly documented, checkable ADR assumptions, empirically evaluate how reliably humans and automated methods assess temporally eligible later repository artifacts with traceable provenance, distinguish artifact-level relations from aggregate assumption status, and handle insufficient, conflicting, or missing evidence conservatively.

The distinction is more specific than generic assumption extraction, validity labels, or temporal-validity frameworks. It is not yet established as novel; a close prior method may already combine these elements. Novelty remains **UNRESOLVED**.

## 4. Required next actions in the local repository

1. Update `PROJECT_STATUS.md` with this meaningful literature milestone. Preserve: audit **IN PROGRESS**, novelty **UNRESOLVED**, pilot **NOT STARTED**, implementation **NOT STARTED**. Link the updated audit documents; summarize next blockers rather than copying the matrix.
2. Re-run the previously failing content checks. Print every assertion as `PASS` or `FAIL`, capture the output, inspect each failure, and make only justified corrections. The final script must exit successfully with no failed assertions before reporting content validation passed. If the original assertions were wrong, document which condition was corrected and why; do not weaken a check merely to obtain green output.
3. Update the matrix and search log with ARC and `mick-gsk/drift` as adjacent public tools, with task boundaries and evidence depth explicit.
4. Replace “Zenodo IDs 20787572 and 20787585 unresolved” with the observed canonical latest redirect to 20787585; retain alternates and query date in the log. Record the ~300 versus 547 repository-count discrepancy as open pending final-paper method reconciliation.
5. Keep the audit status and M0 decisions unchanged. Do not collect pilot data, fill templates with example rows, run experiments, install packages, or implement the application.

## 5. Sources consulted for this review

- Official ScienceDirect article record for AssuEval (publisher abstract): https://www.sciencedirect.com/science/article/abs/pii/S0167642324001412
- Official Zenodo ADRMiner records: https://zenodo.org/records/20735795, https://zenodo.org/records/20787572, https://zenodo.org/records/20787585
- ARC repository/README: https://github.com/kegesch/arc
- Drift adjacent tool and study: https://github.com/mick-gsk/drift and https://github.com/mick-gsk/drift/blob/main/docs/STUDY.md
- PACMI full preprint: https://arxiv.org/abs/2610.05732
- ATime preprint: https://arxiv.org/abs/2603.26137
- UACFinder institutional publication record: https://experts.illinois.edu/en/publications/uacfinder-mining-syntactic-carriers-of-unspecified-assumptions-in
- EPIcuRus project and ESEC/FSE 2020 paper: https://github.com/SNTSVV/EPIcuRus and https://doi.org/10.1145/3368089.3409737
- Gilda & Gilda: https://arxiv.org/abs/2601.21116
- Su et al.: https://arxiv.org/abs/2602.07609
- Miccio Palermo et al.: https://arxiv.org/abs/2609.07375 and https://link.springer.com/book/10.1007/978-3-032-39236-7
