# DriftWatch Experiment Plan

> **Scope notice — 3 November 2026:** this is the historical repository-evidence experiment plan. The prospective full-system study, including controlled runtime measurements, strong monitoring baselines and scoped uncertainty assessment, is specified separately in [FULL_SYSTEM_RESEARCH_PLAN.md](../../../research/FULL_SYSTEM_RESEARCH_PLAN.md). The complete product roadmap is [MASTER_PLAN.md](../../../planning/MASTER_PLAN.md). Original pilot records and schemas retain their existing meaning; product features described as optional below are now required in the final product.

**Document state:** Proposed evaluation plan. No experiment has been run.

For pilot CSV schemas, identifier relationships, controlled values, and annotation/adjudication record handling, use the canonical [Pilot Data Dictionary](../../../research/PILOT_DATA_DICTIONARY.md). The feasibility pilot remains not started; this schema does not imply collected data or experimental results.

## Evidence and status

- **Confirmed:** No corpus, labels, trained system, baseline output, or measured result exists.
- **Proposed:** Research questions, hypotheses, and evaluation procedures below.
- **Project-lead-approved working pilot defaults (2026-10-17):** See [M0_DECISION_RECORD.md](../../../planning/M0_DECISION_RECORD.md) and [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md).
- **Open:** Benchmark feasibility, final benchmark labels, sample size/power, selected methods, compute budget, and confirmatory analysis plan.
- **Implemented / verified / evaluated:** None of the proposed experiments is implemented, verified, or evaluated.

## Questions and testable hypotheses

| ID | Question | Provisional hypothesis (to preregister/refine) |
|---|---|---|
| E1 / RQ1 | Can the pilot yield enough cases across repositories? | Feasibility is an empirical gate; apply the project-lead-approved practical decision rules, without treating them as universal standards or a power threshold. |
| E2 / RQ2 | Can independent annotators apply the scheme consistently? | Explicit, atomic assumptions and direct evidence may yield higher agreement than inferred or temporally ambiguous cases. |
| E3 / RQ3 | How do systems perform on extraction, retrieval, relation labels, and aggregate status? | Source-grounded methods may outperform lexical/simple baselines on some tasks; this is unproven and must be tested per stage. |
| E4 / RQ4 | Where do errors arise? | Temporal ambiguity, implicit assumptions, retrieval misses, and mixed evidence may be major error categories; measure rather than presume. |
| E5 / RQ5 | Do selected components help? | Temporal filtering and provenance-grounded assistance may improve one or more measures; conditional, not guaranteed. |

Every hypothesis will be versioned before the corresponding confirmatory evaluation. Pilot observations are exploratory and cannot be reframed as preregistered confirmation.

## Essential experiments

1. **Feasibility funnel (E1):** Follow the approved execution plan: target approximately 40 ADRs across approximately 10 public GitHub repositories, aim for at least 8 repositories and roughly 4 ADRs each, use seed `20261017`, and apply the predeclared candidate-frame, date-band, snapshot, and six-month opportunity-window rules. Screen the entire funnel; permit one ~20-ADR expansion only under the approved inconclusive conditions. Report absolute counts, repository coverage, annotation feasibility, data-access/handling readiness, ambiguity, and percentage indicators together per [FEASIBILITY_PILOT.md](../../../research/FEASIBILITY_PILOT.md). Apply the ≥10 cases across ≥5 repositories joint proceed-to-benchmark-design condition; this is not a power, performance, representativeness, or implementation threshold.
2. **Annotation workability (E2):** Before seeing labels or model outputs, reproducibly select at least 20 assumption-level evidence bundles (all eligible bundles if fewer) across repositories for at least two independent annotators; include a separate completed-no-evidence control of up to five cases where available. Report explicit-assumption primary results separately from inferred-assumption secondary results; preserve initial labels, disagreements, and adjudication. Agreement in this small pilot is descriptive evidence of workability, not definitive validation.
3. **Stage-wise benchmark evaluation (E3):** If data gates pass, separately evaluate assumption identification/extraction, evidence retrieval/ranking, relation classification, and status derivation. Include end-to-end performance and abstention/uncertainty behavior.
4. **Error and uncertainty analysis (E4):** Categorize false support/contradiction, missed evidence, temporal leakage, inappropriate certainty, unsupported extraction, access failure, and source-type/repository variation.
5. **Reproducibility audit:** Rerun a fixed sample from archived snapshots/configuration and compare outputs, provenance, and variability.

## Baselines

Subject to pilot and literature audit, implement only comparable, justified baselines:

- **Human reference:** Independent annotators and adjudicated labels, with disagreement bounds; not a perfect oracle.
- **Rule/metadata baseline:** ADR pattern detection and temporal/artifact metadata filters.
- **Lexical retrieval baseline:** BM25 or another documented sparse lexical method over eligible artifacts.
- **Simple classification baseline:** Majority/prevalence or transparent lexical classifier for relation/status labels.
- **LLM-only baseline:** Direct prompt assessment without retrieved evidence, only if separately approved after review of data rights, provider terms/retention, privacy/security, and prompt-injection risks. Until then, do not send collected repository text to an external LLM. If approved, this baseline tests whether retrieval grounding adds value.
- **Retrieval-grounded model:** Candidate source passages plus constrained labeling and citation/locator output.
- **Ablation baseline:** Remove temporal filters, provenance context, or retrieval stages one at a time.

Finalize baselines only after verifying prior systems and ensuring identical split, context, and source access. Do not compare incomparable tasks or give one method future information.

## Metrics

- **Extraction:** precision, recall, F1 at assumption-span/claim level; exact versus adjudicated semantic matching should be defined.
- **Retrieval:** recall@k, precision@k, MRR/nDCG where relevance judgments support them; report evidence coverage and retrieval failure separately.
- **Relation/status classification:** per-class precision/recall/F1, macro-F1, confusion matrix, calibration if scores are meaningful, and selective/abstention performance.
- **End-to-end:** fraction of cases with correctly grounded status and valid source provenance; decompose errors by stage rather than hiding failures in one score.
- **Human reliability:** raw agreement, suitable chance-corrected agreement, intervals, prevalence, and adjudication changes.
- **Efficiency:** latency, tokens, API/compute use and cost under recorded conditions; not a substitute for quality.

Define matching tolerance, unit, denominators, treatment of `UNCERTAIN`, and handling of unanswerable cases before scoring. For retrieval, distinguish “no relevant evidence exists in the snapshot” from “retriever failed to find it.”

## Data splits and leakage controls

- Prefer repository-level holdout so near-duplicate conventions and history do not cross train/dev/test. If insufficient repositories, report limitations and use grouped temporal validation without claiming independent generalization.
- Keep all artifacts from a repository/decision lineage in one split; deduplicate forks, mirrored repos, copied ADRs, and near-identical commits.
- Enforce decision-time cutoffs; exclude future artifacts, later-edited ADR text, labels, and model-generated summaries from input features.
- Distinguish evidenced actual decision-adoption time from the first ADR-introducing commit. When adoption time is unavailable, label that commit as a proxy cutoff; describe findings as relative to ADR-record time, not as necessarily post-adoption. Report groups separately and perform sensitivity analysis with plausible alternative cutoffs and/or by excluding temporally ambiguous artifacts; state changed case/status counts.
- Do not select test examples using labels or model performance. Freeze annotation and split before tuning.
- Prevent annotators, prompt authors, and model developers from accessing test labels where feasible; document unavoidable exposure.
- Report results by repository, source type, explicit/inferred assumption, and evidence availability, alongside pooled metrics.
- Keep explicit assumptions as the primary analysis and inferred assumptions as a separate secondary analysis unless a future protocol explicitly approves pooling.

## Ablations and optional experiments

**Essential if resources permit and gates pass:** compare lexical retrieval with grounded retrieval; remove temporal filtering; remove source-span/provenance context; compare explicit-only against explicit-plus-inferred assumptions; assess abstention/uncertainty rules.

**Optional:** additional model families, multilingual ADRs, private repositories with authorization, user studies, workflow/dashboard usability, recommendations, runtime monitoring, or causal claims about architecture outcomes. These are not MVP requirements and need separate research justification and review.

## Statistical analysis

Predefine primary outcomes and comparisons; use paired comparisons on the same cases. Report effect sizes and 95% confidence intervals, with clustering by repository when appropriate (e.g., cluster bootstrap or hierarchical analysis). Avoid treating many artifacts from one repository as independent observations. Address multiple comparisons for secondary/ablation analyses. Report denominators, missingness, exclusions, and all planned outcomes; distinguish exploratory from confirmatory analyses. The pilot's 10 independently annotatable cases across at least 5 repositories (with workable annotation and acceptable access) is only a practical trigger to design a full benchmark. Determine full-benchmark sample size and power separately after the pilot yields plausible case counts, clustering, variance, primary outcomes, and annotation resources; neither the roughly 40-ADR screen nor the practical proceed threshold is a power/performance threshold. Do not invent power or sample-size results now.

## Error analysis and reporting

Manually inspect a stratified sample of errors, blind to system identity where feasible. Use a versioned taxonomy: extraction boundary, assumption inference, temporal cutoff, retrieval miss, irrelevant retrieval, source interpretation, relation label, aggregation, hallucinated citation, access failure, and ambiguous ground truth. Preserve counterexamples and report failure modes, not only best scores.

## Reproducibility requirements

Archive or identify source snapshots and licenses; record code/config/schema/guideline revisions, model and API versions, prompts, random seeds, query/index versions, retrieval logs, timestamps, exclusions, and environment details. Redact secrets and restricted content. Release only data legally and ethically shareable; otherwise document access conditions and provide derived metadata where permitted. Report deviations and reruns.

The RQ mapping is mirrored in [RESEARCH_SPECIFICATION.md](RESEARCH_SPECIFICATION.md); implementation is conditional per [IMPLEMENTATION_PLAN.md](../planning/IMPLEMENTATION_PLAN.md).
