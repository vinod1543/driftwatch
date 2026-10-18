# DriftWatch M0 Decision Record

**Decision date:** 2026-10-17  
**Decision owner:** Project lead (user)  
**Decision status:** APPROVED AS WORKING PROJECT DEFAULTS BY PROJECT LEAD  
**Execution status:** NOT STARTED  
**Important distinction:** This records the project lead's decision. It does not assert that a pilot has run, that literature novelty is established, or that external data rights have been cleared.

## Approved decisions

1. Target approximately 40 ADRs from approximately 10 public GitHub repositories; aim for at least 8 repositories and approximately 4 ADRs per repository where available.
2. Use explicit assumptions in the primary feasibility analysis. Track inferred assumptions separately as exploratory secondary cases.
3. Use verified decision-adoption time where directly supported. Otherwise use the first commit introducing the ADR as a clearly labelled temporal proxy and describe outcomes as proxy-relative.
4. Use pair labels `SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, `INSUFFICIENT` and aggregate statuses `SUPPORTED`, `CONTRADICTED`, `UNCERTAIN`.
5. Keep no-evidence, retrieval failure, partial search, inaccessible sources, and temporal ambiguity distinct. None by itself means contradiction.
6. Double-annotate a prespecified, repository-diverse subset with at least two independent annotators, preserving initial labels and adjudication separately.
7. Do not send collected repository text to external LLM services during the pilot unless data rights, provider terms, privacy/security, and prompt-injection concerns have been reviewed and the project lead explicitly approves an exception.
8. Permit at most one expansion of approximately 20 ADRs only if the initial outcome is genuinely inconclusive under the predeclared rule.
9. Proceed to full benchmark design only if there are at least 10 independently annotatable cases across at least 5 repositories, annotation is workable, access is sufficiently reproducible, data handling is acceptable, and the literature review supports a bounded research question.
10. Treat these as pilot-feasibility defaults only. Full benchmark sample size and power must be justified separately after pilot results and variance are known.

## Sampling defaults

- Preferred candidate-discovery source: ADRMiner's public artifact/corpus, after verifying the exact version, access, source provenance, and applicable license/terms.
- Fallback: reproducible GitHub search with predeclared ADR path/name patterns. Record exact queries and dates.
- Random seed: `20261017`.
- Choose repositories reproducibly from the eligible frame without examining whether later evidence vindicates a decision.
- Where metadata supports it, sample with broad ecosystem diversity without imposing unsupported quotas on a small pilot.
- Select ADRs across date bands where possible. Retain selected and unselected candidate lists and all exclusions.
- Record each repository's snapshot SHA and UTC capture time.
- Where possible, select ADRs with at least six months between the operational cutoff and snapshot. Treat this as a scope constraint, not a universal standard.

## Feasibility decision thresholds

Percentages such as 30% ADRs with an identifiable assumption, 50% identifiable assumptions checkable, and 50% checkable assumptions with later evidence are provisional contextual indicators only. They cannot alone authorize proceeding.

- **Proceed to benchmark design:** ≥10 independently annotatable cases across ≥5 repositories, workable annotation, reproducible access, acceptable data handling, and a defensible research question after literature review.
- **One expansion may be used:** approximately 20 extra ADRs if 5–9 annotatable cases across ≥3 repositories, insufficient repository breadth with a suitable predeclared candidate frame, or a documented frame shortfall is making the result genuinely inconclusive.
- **Revise/stop:** fewer than 5 annotatable cases across fewer than 3 repositories after the initial sample, irreducible ambiguity, unreproducible evidence access, or unresolved data rights/security/privacy blockers. Do not repeatedly expand to seek favorable results.

These thresholds are practical decision rules for the project, not universal research standards, representative prevalence estimates, statistical-power guarantees, or sufficient evaluation sample sizes.

## Deferred decisions / controls

- Full benchmark size, power analysis, train/dev/test design, primary confirmatory hypotheses, and venue choice remain undecided until pilot results and literature review are complete.
- No external LLM processing by default until the stated review is complete.
- Dashboard, recommendations, production monitoring, multi-agent architecture, and automatic architecture redesign remain out of the MVP unless justified by a measurable need.
- No pilot data has been collected and no application has been implemented as a result of this decision.

## Related files

- `docs/research/FEASIBILITY_PILOT.md`
- `docs/research/ANNOTATION_GUIDELINES.md`
- `docs/research/RESEARCH_SPECIFICATION.md`
- `docs/research/EXPERIMENT_PLAN.md`
- `docs/planning/IMPLEMENTATION_PLAN.md`
- `docs/planning/DECISION_LOG.md`
- `PROJECT_STATUS.md`
- `docs/research/PILOT_EXECUTION_PLAN.md`
- `docs/research/PILOT_DATA_DICTIONARY.md`
