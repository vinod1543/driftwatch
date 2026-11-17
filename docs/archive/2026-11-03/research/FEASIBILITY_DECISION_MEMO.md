# DriftWatch Feasibility Decision Memo

The [Pilot Data Dictionary](../../../research/PILOT_DATA_DICTIONARY.md) is the canonical field and controlled-vocabulary reference for the blank pilot templates.

**Date:** 2026-10-17  
**Decision:** **Project lead approved the M0 working defaults on 2026-10-17. Prepare for the small exploratory feasibility pilot only; do not start it until execution pre-flight and data-handling readiness checks are complete. Full benchmark and application implementation are not approved by this decision.**  
**Basis:** Expanded targeted literature audit; no DriftWatch pilot data has been collected, so this is a decision about whether to run the pilot—not a finding that the project is feasible.

## 1. Decision summary

The project lead has approved the working protocol defaults recorded in [M0_DECISION_RECORD.md](../../../planning/M0_DECISION_RECORD.md) and operationalized in [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md). The pilot remains **not started**. Before collection, complete pre-flight checks for the selected source/version/terms, privacy/security, retention/access controls, and any applicable ethics requirements; this memo does not claim those checks are complete. Keep full-scale dataset creation, model development, and dashboard implementation conditional on pilot outcomes and further literature review.

Why this is a **GO to pilot**:

- There are viable candidate discovery frames. Buchgeher et al. report 921 repositories with ADRs from a frame of 1,267 and more than 5,000 ADRs; ADRMiner's official ECSA 2026 artifact reports 4,316 ADRs from 547 projects and includes a curated corpus, annotations, and a replication pipeline. These establish candidate availability, not that assumptions/evidence pairs are usable.
- The target uncertainty is empirically important. The 2016 practitioner survey reports inconsistent understandings of architectural assumptions, while Yang et al.'s 2018 mapping study included 134 studies and found that only 21 defined the assumption concept. The 2017 AADF and 2018 AAM process also show extensive prior work on assumption traceability, evolution, evaluation, and maintenance.
- The main feasibility risk is not whether ADR files exist; it is whether enough ADRs yield **explicit, atomic, checkable assumptions with temporally eligible later artifacts that independent people can judge**.

Why this is **not** a GO to full implementation:

- The pilot funnel and label-class yield are unknown.
- The novelty is not proven: assumption recovery/management/evolution is established, and adjacent modern work includes ADR violation detection, commit-based architecture governance, documentation staleness, ADR mining, and evidence-validity methods.
- A successful pilot does not establish system performance, statistical power, or publication acceptance.

## 2. Research framing to use during the pilot

Use this task definition provisionally:

> Given an ADR and a declared repository snapshot/cutoff, identify an explicitly documented, checkable assumption and assess whether accessible repository artifacts recorded after the cutoff support, contradict, or leave it unresolved.

The scope is **evidence available in the repository**, not objective proof of real-world truth. If the decision-adoption date is unknown, describe observations as relative to the ADR-record-time proxy, not necessarily subsequent to actual decision adoption.

## 3. Pilot design to freeze before screening

### Sampling

- Target approximately 40 ADRs across approximately 10 repositories, aiming for at least 8 repositories and about 4 ADRs per repository.
- Prefer the ADRMiner corpus/artifact as the discovery frame only after checking its exact version, access, provenance, and terms; otherwise use the predeclared reproducible GitHub-search fallback. Do not treat the corpus as ground truth.
- Select by a predeclared procedure, not by looking for contradicted or superseded decisions. Record candidate, selected, unselected and excluded cases.
- Prefer an ADR-introduction date proxy only when actual adoption time cannot be established; keep timestamps and uncertainty distinct.
- Use random seed `20261017`, retain the randomized candidate order, and seek a six-month opportunity window between operational cutoff and frozen snapshot for primary ADRs where feasible; record exceptions.

### Primary and secondary categories

- Primary: explicit assumption statements.
- Secondary: inferred assumptions, retained separately and excluded from primary yield metrics unless the protocol is amended before screening.
- Checkability must be judged before searching later evidence, to avoid selecting assumptions because a convenient artifact was found.

### Required funnel

1. Repositories sampled and eligible.
2. ADRs selected and screened.
3. ADRs containing at least one explicit assumption.
4. Explicit assumptions judged checkable.
5. Checkable assumptions with at least one candidate later artifact found under the documented search protocol.
6. Cases with enough context for independent annotation; select at least 20 assumption-level evidence bundles reproducibly for double annotation (all eligible bundles if fewer) and a separate completed-no-evidence control of up to five cases where available.

Report counts, denominator-based transition rates, repository-level concentration, exclusions, missingness, chronology quality, and evidence types. This is exploratory and should not be presented as representative of all ADRs.

## 4. Provisional proceed / expand / revise / stop gate

These are project-lead-approved working rules dated 2026-10-17, not accepted statistical standards or universal thresholds.

- **Proceed to full benchmark design:** at least 10 independently annotatable cases across at least 5 repositories; annotation rules are workable; access is reproducible; data handling is acceptable; and the literature supports a bounded question.
- **Expand once:** permit one additional tranche of approximately 20 ADRs only if genuinely inconclusive: e.g., 5–9 annotatable cases across at least 3 repositories; at least 10 cases but insufficient breadth with suitable underrepresented candidates in the frame; or a documented correctable frame/availability shortfall. Use the pre-generated unsampled ordering and do not select by evidence outcome.
- **Revise/stop:** fewer than 5 annotatable cases across fewer than 3 repositories after Stage 1, irreducible ambiguity, unreproducible access, or unresolved data-rights/security/privacy blockers trigger revision or no-go rather than repeated expansion.
- **Revise scope:** if low yield or disagreement is traceable to an addressable issue, such as a repository convention, decision cutoff, or assumption category. Any protocol change must be logged; do not pool results without noting the change.
- **Stop or redirect:** if useful cases remain too sparse, core labels remain irreducibly ambiguous, evidence cannot be reproduced/accessed responsibly, or the literature audit shows no meaningful contribution.

The 30%/50%/50% funnel percentages are contextual indicators only; absolute counts, repository representation, annotation feasibility, access/data handling, ambiguity, and literature scope also determine the decision. A threshold of 10 annotatable cases is only a signal to proceed to benchmark design. It is not a justification for final benchmark performance claims, representativeness, statistical power, or implementation.

## 5. Data and artifact reuse guardrails

- ADRMiner's source code artifact is Apache-2.0 according to its repository, but the ADR text in its dataset comes from source repositories. Respect each source repository's license and do not assume the tool license covers the collected ADR content.
- Do not republish source excerpts or raw ADR documents unless rights and applicable terms permit it. Prefer to release manifests, stable URLs, commit hashes, labels, guidelines and derived results where lawful.
- Public visibility is not blanket permission to republish text or send it to an external LLM.
- Default to no external LLM processing during the pilot. An exception requires prior rights/provider-term/privacy/security/prompt-injection review and explicit project-lead approval. These checks have not been completed.

## 6. Literature risk statement

The audit supports these statements:

- Assumption identification, documentation, traceability, evolution, evaluation, and maintenance are established areas of research.
- ADR mining and conformance/violation detection with LLMs are active, closely related lines of work.
- Documentation staleness and generic evidence-grounded claim verification have related methods and benchmarks.
- An ADR-specific benchmark for assessing explicitly documented assumptions against later repository evidence remains a **candidate contribution**, but no claim of novelty is established until the search/citation-chasing protocol and full-text comparisons are completed.

Do not write “first system,” “no prior work,” or “no direct link” in project/paper materials.

## 7. Current status

- M0 working defaults: approved by the project lead on 2026-10-17.
- Literature audit: partially completed targeted first pass; systematic search, second-reviewer screening, and complete direct-paper comparisons remain outstanding.
- Feasibility pilot: **not started**.
- Benchmark: **not built**.
- DriftWatch application: **not implemented**.
- Research results and publication outcome: **none**.

## Primary references and checked records

- Roeller, Lago & van Vliet (2006), “Recovering Architectural Assumptions,” JSS. https://doi.org/10.1016/j.jss.2005.10.017
- Lago & van Vliet (2005), “Explicit Assumptions Enrich Architectural Models,” ICSE. https://doi.org/10.1109/ICSE.2005.1553563
- Yang, Liang & Avgeriou (2016), “A Survey on Software Architectural Assumptions,” JSS. https://doi.org/10.1016/j.jss.2015.12.016
- Yang et al. (2017), AADF industrial case study. https://doi.org/10.1016/j.jss.2017.09.007
- Yang et al. (2018), “Evaluation of a Process for Architectural Assumption Management.” https://doi.org/10.1016/j.scico.2018.08.002
- Yang, Liang & Avgeriou (2018), “Assumptions and Their Management in Software Development: A Systematic Mapping Study.” https://doi.org/10.1016/j.infsof.2017.10.003
- Buchgeher et al. (2023), “Using Architecture Decision Records in Open Source Projects—An MSR Study on GitHub.” https://doi.org/10.1109/ACCESS.2023.3287654
- Soliman et al. (2025), “Mining Software Repositories for Software Architecture—A Systematic Mapping Study.” https://doi.org/10.1016/j.infsof.2025.107677
- Su et al. (ICSA 2026), ADR violation detection. https://doi.org/10.1109/ICSA66085.2026.00007
- Gilda & Gilda (2026), temporal validity position paper. https://arxiv.org/abs/2601.21116
- Miccio, Tommasel & Diaz-Pace (ECSA 2026), ADR mining; official chapter record. https://doi.org/10.1007/978-3-032-39236-7_13
- ADRMiner replication artifact. https://zenodo.org/records/20787572
- PACMI (2026 preprint), adjacent memory invalidation benchmark. https://arxiv.org/abs/2610.05732
- FEVER (NAACL-HLT 2018), generic evidence-based claim verification benchmark. https://aclanthology.org/N18-1074/
