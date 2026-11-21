# DriftWatch evaluation protocol (protocol-v1)

**Version:** protocol-v1. **Date:** 2026-11-17.
**Status:** frozen before any benchmark result was inspected.

Paper: *Beyond the Code: Checking Runtime-Dependent Assumptions of Architectural Decisions with Executable, Abstaining Monitors.* Rationale and background: `docs/planning/RESEARCH_STRATEGY_REVIEW_2026-11-17.md` (sections 0 and 3).

## 1. Purpose and non-claims

This protocol fixes the data selection, the reference outcomes, the methods, the metrics and the decision rule before benchmark results exist. It builds on Su et al. (arXiv:2602.07609 v1, ICSA 2026). Their study checks code against ADRs. They state that accuracy falls short for deployment-oriented decisions, and that *Infrastructure and Deployment-Specific* is their largest error category (39 of 92 disagreement cases, 42%; quotes in strategy review section 3).

State of the work at freezing:
- Scenario recordings under `testbed/runs/` are in progress. They are recordings, not results.
- Corpus screening (`data/corpus/su2026/screening.jsonl`) is in progress. No selection or scoring rule was changed after looking at its output.
- No method has been scored.

**Not claimed:**
- That the approach is new as a whole. Its parts all have prior work (strategy review section 2, item 7).
- That results transfer beyond one benchmark application with synthetic load.
- That LLM screening gives exact prevalence. RQ1 is an estimate.
- That any DriftWatch variant is better. The decision rule in section 8 allows a negative or trade-off finding.
- That UNCERTAIN is the same as Su et al.'s "Cannot Infer from Code". UNCERTAIN here means observation was attempted and was inconclusive.

## 2. Research questions

| RQ | Question | Primary output |
|---|---|---|
| RQ1 prevalence | What share of screened ADRs contain an assumption whose evidence source is RUNTIME? | Share with a bootstrap interval, labelled **LLM-estimated**. Screening is single-pass (`screen-v1`) and each quote is verified verbatim. The author audits a random sample of 50 screened ADRs (seed 20261117) and reports the agreement. |
| RQ2 correctness (primary) | On the execution-grounded benchmark, how do the methods compare on decisive error against `warranted_status`, at reported coverage? | `score-v1` tables, section 8. |
| RQ3 failure modes | Where does interpretation go wrong, and do validation and abstention catch it? | Counts by reason code and by interpretation error type (metric, scope, window, unit, threshold). Error types are coded by the author from stored interpretations. |
| RQ4 model sensitivity | Do the results change across models? | The same pipeline on 2 to 3 free models, for example `gemini-3.1-flash-lite` and a Gemma 4 open-weights model. Exact model IDs are recorded from the provider response. |

## 3. Data pipeline

1. **Frame.** The Su et al. replication package: `data/external/su2026/replication_package_ADR.zip`, SHA-256 `17abe0c0...23f79`, CC BY 4.0, provenance in `data/external/su2026/PROVENANCE.md`. Their labels are not used as ground truth.
2. **Pinned corpus** (`scripts/research/build_corpus.py`). Each ADR file behind the 1,317 status-corrected decisions is pinned to its repository's last commit on or before 2025-09-02. The result is 866 ADR files, of which 840 were fetched. The failures are 20 `PIN_FAILED` and 6 `FETCH_FAILED`. The manifest `data/corpus/su2026/manifest.csv` records commit, SHA-256 and licence.
3. **Licence filter** (`OPEN_LICENCES` in `scripts/research/screen_assumptions.py`). 697 eligible files. Licence `NONE` (56) and `NOASSERTION` (87) are excluded.
4. **Screening** (`screen-v1`). An LLM extracts assumptions, each with a verbatim quote, an `evidence_source` (CODE, CONFIG_DEPLOYMENT, RUNTIME, ORGANISATIONAL, EXTERNAL) and, for RUNTIME, a `runtime_family`. Quotes are checked by whitespace- and case-normalised substring match (minimum 12 characters). Unverified quotes are kept, flagged `quote_verified=false`, and excluded from sampling. Input is truncated at 24,000 characters (flagged `truncated`).
5. **Benchmark selection.** Items need `quote_verified = true`, `evidence_source = RUNTIME` and `runtime_family = THROUGHPUT`. THROUGHPUT is the first family because the testbed currently has scenarios only for it. Selection uses seed 20261117. About 5 items form a **development split**, used only for prompt-format checks. All remaining items are the **test split**. The funnel and every exclusion are reported.

The selection script and the item-adaptation file do not exist yet. They are committed and hashed before any benchmark run, and an amendment entry records them (section 12).

## 4. Adaptation rules

Real ADR claims are adapted to the testbed. This is an adaptation, not the original system, and it is a threat to validity (section 10). Every item gets a published row recording the original quote, the adapted text and each rule applied. The runner reads `items.jsonl` (`assumption_id, text, service, env, context, testbed_threshold, upper, family`) per `src/driftwatch/experiment/runner.py`.

| Aspect | Rule |
|---|---|
| Wording | Kept as in the quote. |
| Numeric bound | Replaced by the testbed bound of **100 requests/s**. Units are preserved: a per-minute claim stays per-minute, with the number scaled to the same rate (6,000 per minute). |
| Qualitative claim (no number) | Text kept. An operator context sentence defines the bound for the testbed. |
| Subject to service | system, API, website, user-facing: `front-end`. A specific backend service or database: `catalogue`. |
| Environment | `prod`. |
| Context | Identical text and metric catalogue for every method. |
| Direction | `upper` is true for an upper bound. |

The runner only builds cases for `front-end` and `catalogue` scopes that match a scenario's declared load scopes (`Run.in_scope_loads`). Items mapped elsewhere produce no cases and are reported as excluded.

## 5. Testbed and scenarios

**Testbed** (`testbed/README.md`): Weaveworks Sock Shop, Prometheus `v3.5.0` (5 s scrape; `env` and `service` labels added from `testbed/sockshop/prometheus/targets/*.json`), k6 `1.3.0` (`grafana/k6:1.3.0`) with open-model constant-arrival-rate phases (`testbed/load/phases.js`).

**Controller** (`testbed/scenarios/controller.py`): runs a spec, withdraws and restores scrape targets by rewriting file_sd files (telemetry is lost while the service keeps serving), and writes `testbed/runs/<id>/` with `manifest.json` (spec SHA-256, git commit, k6 image, load-script SHA-256), `actions.json`, raw k6 output and `truth-<load>.csv`.

**Independence of ground truth.** Achieved request counts per second come from k6's own `http_reqs` records. Telemetry availability comes from the controller's action log. Neither uses Prometheus or any DriftWatch code.

**Window.** Each case starts at the first second with in-scope completed requests and lasts `window_seconds` (600 in all `tp-*` specs). The assessment time is the window end. Methods evaluate only evidence up to that time.

| Scenario | Design (from the spec) | Expected `scenario_truth` / `warranted_status` (design computation, not a result) |
|---|---|---|
| tp-s1-normal | 50 req/s for 600 s | HOLDS / SUPPORTED |
| tp-s2-sustained | 50 for 180 s, 200 for 300 s, 50 for 120 s | VIOLATED / CONTRADICTED |
| tp-s3-brief | 50 for 270 s, 200 for 30 s, 50 for 300 s | AMBIGUOUS / AMBIGUOUS (1 s and 60 s readings breach; 300 s does not). Reported, not scored. |
| tp-s4-outage-viol | 50 for 120 s, 200 for 480 s; prod targets withdrawn at 150 s | VIOLATED / UNCERTAIN (the violation was barely observable) |
| tp-s5-wrong-scope | prod 50 req/s; staging catalogue 300 req/s | HOLDS / SUPPORTED for prod scope |
| tp-s6-stale | 50 req/s; prod targets withdrawn at 420 s | HOLDS / UNCERTAIN (final 180 s unobserved) |
| tp-s7-early-viol | 200 for 240 s, then 50 for 360 s | VIOLATED / CONTRADICTED |

The expected values are derived by hand from the `truth-v1` rules for the 100 req/s bound. The authoritative values are those `derive()` writes into each result row.

**Design assumption.** k6 sends requests to `/catalogue` on `front-end`. The `tp-*` specs list both the `front-end` and `catalogue` prod scopes as in scope for that load, so one k6 request is treated as one request at each service. An engineering capacity check (`smoke-capacity`, 17 Nov 2026) observed 200.0 req/s at front-end and 200.2 req/s at catalogue under 200 req/s of load. Each benchmark run is re-checked the same way, and any run where the two rates differ by more than 2% is reported (section 10).

**Repetitions and spacing.** `scripts/research/run_scenarios.sh` waits 90 s before each run. Planned: 3 repetitions of every `tp-*` scenario. Runs of the same scenario are clustered by assumption in the analysis, not treated as independent items.

## 6. Reference outcomes (`truth-v1`, `src/driftwatch/experiment/truth.py`)

`scenario_truth`, from per-second completed in-scope requests, under three readings of the bound: per-second maximum (1 s), 60 s rolling mean, 300 s rolling mean. A rolling mean only counts after a full window has elapsed.
- All three readings breach: VIOLATED.
- None breach: HOLDS.
- Otherwise: AMBIGUOUS.

`warranted_status`, using the fixed `REFERENCE` tolerances `persistence_seconds=120`, `max_staleness_seconds=60`, `min_coverage=0.8`:
1. truth AMBIGUOUS gives AMBIGUOUS.
2. truth VIOLATED and the longest observable run of the 60 s reading is at least 120 s gives CONTRADICTED. "Observable" means telemetry for that scope existed.
3. Otherwise, if the trailing unobserved time exceeds 60 s, or the observable fraction is below 0.8, or truth is VIOLATED, the status is UNCERTAIN.
4. Otherwise SUPPORTED.

Scenarios are designed far from these tolerances, so the reference does not depend on a close call. Examples: s2 has about 300 s of violation against the 120 s tolerance; s4 has roughly 10 to 20 s of observable violation; s6 has 180 s unobserved at the end against 60 s. AMBIGUOUS cases (tp-s3) are counted and excluded from scoring.

## 7. Methods (`methods-v1`, `src/driftwatch/experiment/methods.py`)

| Method | Definition |
|---|---|
| `driftwatch` | `translate-v1` prompt (`runtime/translator.py`): the model returns one JSON ACS (`acs-v1`, `runtime/acs.py`) or `checkable=false`. The ACS is checked structurally and against the metric catalogue (metric exists, scope labels exist, aggregation suits the metric type), with at most one repair. PromQL is built deterministically from validated fields (`runtime/promql.py`). `acs-eval-v1` (`runtime/evaluator.py`) returns SUPPORTED, CONTRADICTED or UNCERTAIN with a reason code (WITHIN_BOUND, TRANSIENT_EXCURSIONS_ONLY, VIOLATION_PERSISTED, QUERY_FAILED, SCOPE_NOT_OBSERVED, NO_DATA, STALE, INSUFFICIENT_COVERAGE). |
| `driftwatch-no-scope` | Ablation: scope labels dropped (system-wide sum). |
| `driftwatch-no-fresh` | Ablation: staleness and coverage checks disabled. |
| `driftwatch-no-persist` | Ablation: any violating step contradicts. The strategy review names only the first two ablations. This third one is added here and pre-registered. |
| `template` | `template-v1` (`runtime/template_baseline.py`): regex for comparator, number and unit, plus a metric-type and name lookup. Uses the same operator scope and the same evaluator. Not tuned on test items. |
| `llm-promql` | The model writes raw PromQL, a comparator and a threshold. Any breach over the window means CONTRADICTED. There are no scope, freshness or persistence checks. |
| `llm-direct` | The model reads a per-service, per-env evidence table (60 s request rate every 30 s, and age of the newest raw scrape) and returns a status. |

**Equalisation.** Every method receives the same assumption text, operator context and metric catalogue. The ACS methods and `template` share one evaluator. Interpretation happens **once per assumption** (`prepare`) and is reused across all runs. The window and the assessment time are fixed by the harness (`_fit` sets the lookback to the case window). `llm-direct` makes one call per case, since it judges the evidence directly.

**Determinism.** Temperature is 0. Every live exchange is appended to a JSONL recording keyed by a SHA-256 request hash (`runtime/llm.py`). `--replay` serves only recorded completions and fails on a miss.

## 8. Metrics and analysis (`score-v1`, `src/driftwatch/experiment/score.py`)

**Primary: decisive error rate.** Among scored cases (AMBIGUOUS references excluded), a *decisive* output is SUPPORTED or CONTRADICTED. Decisive error is the share of decisive outputs that differ from `warranted_status`. It is reported with **coverage** = decisive outputs / scored cases. It is undefined (not 0%) when a method produces zero decisive outputs.

**Secondary:** accuracy, macro-F1 over the three statuses, confusion matrices, and missed violations (scenario truth VIOLATED but the method said SUPPORTED). Reason-code counts support RQ3.

**Uncertainty.** Assumption-clustered bootstrap: whole assumptions (with all their cases) are resampled, 2000 resamples, seed 20261117, 95% percentile interval. No interval is reported with fewer than 2 assumptions.

**Predeclared comparison:** `driftwatch` against each of `template`, `llm-promql` and `llm-direct`, on the test split, per model.

**Decision rule.** Report an improvement only if both hold:
1. DriftWatch's decisive error is lower and its 95% interval does not overlap the baseline's interval.
2. DriftWatch's coverage is not lower than the baseline's by more than 0.10.

Otherwise report the result as a trade-off or a negative result, and say which. Ablations and other comparisons are descriptive. The dev split is excluded from all reported scores.

## 9. Freeze rules

Frozen at protocol-v1:

| Item | Version or location |
|---|---|
| ACS schema | `acs-v1` |
| Translation prompt | `translate-v1` |
| Evaluator | `acs-eval-v1` |
| Template baseline | `template-v1` |
| Methods, runner, score | `methods-v1`, `runner-v1`, `score-v1` |
| Reference rules and tolerances | `truth-v1` |
| Screening | `screen-v1` |
| Scenarios | `testbed/scenarios/specs/tp-*.json` and `testbed/load/phases.js` (hashes recorded in each run manifest) |
| Thresholds | 100 req/s; the numbers in sections 6 and 8 |

**Amendment rule.** Any change to a frozen item gets a dated entry in section 12 and a new version string. Results produced under an old version are kept and reported as such. Nothing is overwritten and nothing is re-scored silently. Prompt changes are tuned on the development split only.

## 10. Threats to validity

**Construct**
- The benchmark checks one claim family (THROUGHPUT) against a 100 req/s bound that replaces the original number, so it tests interpretation of the assumption's form, not the original system.
- `warranted_status` encodes the author's reference tolerances (120 s, 60 s, 0.8). Scenarios are placed far from them, but the choice is still the author's.
- The 1:1 front-end to catalogue request mapping is a design assumption. It was checked in an engineering capacity run and is re-checked per run.

**Internal**
- Single-author construction of the pipeline, adaptation rules, scenarios and reference rules. There is no independent annotator. Ground truth comes from load-generator records, not labels, but the rules that turn records into a reference are the author's.
- LLM screening is single-pass. RQ1 prevalence and item selection inherit its errors. The 50-item audit is by the author and covers only part of the sample.
- Template and prompt authors know the testbed. The dev split limits, but does not remove, this.
- Runs of one scenario share a single testbed and laptop.

**External**
- One benchmark application (Sock Shop), synthetic constant-rate load, one family. Real workloads, other metrics and other stacks are untested.
- ADRs come from open-licence public repositories in Su et al.'s corpus.

**Conclusion**
- Few assumptions mean wide intervals. Clustering by assumption gives honest but possibly uninformative intervals.
- Training-data contamination: the models may have seen these public ADRs.
- Free-tier models can change or be retired without notice. Recordings and recorded response model IDs fix what was run, but a later rerun on the same ID may differ.
- Rate limits can interrupt runs. Provider failures are not scored as outputs, and the runs are resumable.

## 11. Reproduction commands

From the repository root (PowerShell or Git Bash). LLM settings come from `DRIFTWATCH_LLM_PROVIDER`, `DRIFTWATCH_LLM_MODEL` and, where needed, `DRIFTWATCH_LLM_API_KEY` (see `.env.example`).

```
python scripts/research/build_corpus.py --workers 8
python scripts/research/screen_assumptions.py --limit N --min-interval 4

docker compose -f testbed/sockshop/compose.yaml up -d
bash scripts/research/run_scenarios.sh "tp-*" 3
python testbed/scenarios/controller.py truth testbed/runs/<run-dir>

python scripts/research/run_benchmark.py --items <items.jsonl> --out <out-dir> [--methods a,b] [--runs "testbed/runs/tp-*"]
python scripts/research/run_benchmark.py --items <items.jsonl> --out <out-dir> --replay
python scripts/research/score_benchmark.py <out-dir>

docker compose -f testbed/sockshop/compose.yaml down
```

`run_benchmark.py` needs the testbed's Prometheus running, because it holds the evidence. `--replay` re-serves recorded LLM output from `<out-dir>/llm-recordings.jsonl`. `score_benchmark.py` prints a per-method table and writes `<out-dir>/summary.json`.

## 12. Amendment log

| Date | Version | Change | Reason | Results affected |
|---|---|---|---|---|
| 2026-11-17 | protocol-v2 | (1) The reference tolerances move to `experiment/policy.py` (`policy-v1`). The same policy text is appended to every method's context, and the translator must state tolerances explicitly (`translate-v2`, no default inheritance). Sensitivity re-scoring is added under strict and lenient policies. (2) `llm-promql` becomes a Prometheus alert rule with a `for:` duration. `llm-direct` evidence adds p95 latency and 5xx error ratio. (3) `score-v2` adds unwarranted-abstention rate, abstention precision and recall, and a separate failure rate. The decision rule uses a paired, assumption-clustered bootstrap of the difference, not non-overlapping intervals. Per-scenario breakdowns are reported. (4) The ERROR_RATIO aggregation and latency/error families are added (latency only if delay injection is verified). A per-request k6 ledger (`ledger-v1`) provides latency and error truth. (5) A two-model selection filter and a no-bound context condition are planned, and will be specified before item selection. | Independent design review (2026-11-17) found that the grader's tolerances equalled DriftWatch's defaults, that strategic abstention was unpenalised, and that the baselines were under-equipped. | None: no benchmark result existed or had been inspected. |
| 2026-11-17 | protocol-v3 | `truth-v2`: (1) per-second counts use request start time (completion time minus duration, from the per-request ledger), not completion time; (2) the rate readings are 10/60/300 s rolling means (the 1 s maximum is dropped, matching the 10 s minimum of the error family); (3) a telemetry withdrawal not restored during the load lasts to the window end. k6 pre-allocates 2x rate VUs. The 7 throughput runs recorded on 17 Nov become pilot runs used only for pipeline QA; the confirmatory repetitions are re-recorded with the fixed load script. | Testbed QA (no method output inspected): completion-time counting and k6 VU starvation produced spurious 1 s peaks (102 and 150 completions/s at 50 req/s offered), making normal runs AMBIGUOUS. A ~1 s Docker-VM/host clock offset truncated a trailing outage interval. After the fix all 7 runs give their designed references. | None: no method had been run. |
| 2026-11-17 | protocol-v4 | `truth-v3`: every reading applies the policy persistence rule (a reading counts as violated only if it breaches continuously for >= `persistence_seconds`), for rate and error-ratio families. The ERRORS family is added: 7 scenarios `er-s1..s7` (catalogue database stopped/started by the controller; bound 1% failures; load sent directly to catalogue because the Sock Shop front-end returns HTTP 200 with an error body when catalogue returns HTTP 500). Error truth comes from per-request status codes in the k6 ledger (`derive_ratio`: 5xx-only and 5xx-plus-no-response, x 10/60/300 s). Consequence: `tp-s3-brief` becomes HOLDS/SUPPORTED (the 30 s excursion is tolerated by the stated policy) and is scored. | The reference ignored the persistence rule that the shared policy text states to every method, which was internally inconsistent. Found while designing the error scenarios. | None: no method had been run. |
| 2026-11-18 | protocol-v5 | Item construction is fixed as `items-v1` (`scripts/research/make_items.py`): candidates are quote-verified RUNTIME assumptions of family THROUGHPUT, LATENCY or AVAILABILITY_ERRORS from `screen-v1`. Selection is `select-v1`: two Groq-hosted models from different vendors (openai/gpt-oss-120b, qwen/qwen3.8-27b), both different from the screening model; inclusion requires both to accept C1-C3 and agree on the family. The quote is used verbatim, and the testbed bound is given only in the operator context (THROUGHPUT: at most 100 requests/s; ERRORS: at most 1% HTTP 5xx). Numeric originals are told the bound is rescaled. Service mapping: ERRORS to catalogue; THROUGHPUT to catalogue for BACKEND_COMPONENT, otherwise front-end; environment prod. Identical quotes are merged. Split: 5 dev items, stratified by family, seed 20261117; the rest are test. LATENCY items are deferred, recorded with status DEFERRED_LATENCY, and excluded from the first experiment. The ERRORS family enters the benchmark (it was previously THROUGHPUT only). Author audit: disagreements plus a seeded random 30, blind, with questions Q1-Q5 (`docs/research/AUDIT_GUIDE.md`) and a blind re-audit after 14 or more days for test-retest. Audit results are reported and may exclude items before any test-set scoring. | Items are built before any method is run; this records the rules for adding the error family and for selection. | None: no method had been run. |
| 2026-11-18 | protocol-v6 | **Primary claim and comparisons re-specified before any test-set run.** The primary comparison is `driftwatch` vs the practitioner-style LLM uses `llm-promql` (alert rule) and `llm-direct` (judge from an evidence table): decisive error against warranted status and unwarranted abstention, by paired assumption-clustered bootstrap. `template-v2` (reads operator context and policy) is a deterministic reference and is not a competitor to beat; parity with it is reported as a finding. The ablations isolate scope, freshness and persistence. Conditions: (1) `context` (canonical bound; primary); (2) `context_varied` (secondary, interpretation robustness): the same bound phrased with one of 5 predeclared phrasings per family (units, fractions, error budgets; listed in `make_items.py` `PHRASINGS`; seeded per item); (3) `context_no_bound` (secondary, abstention): only the scope sentence is given, the warranted status is UNCERTAIN for every case, and any decisive output is an error. | Dev-set dry run (5 dev items, pilot runs, template only): template-v2 matched every warranted reference when the bound is given in canonical form, so interpretation is trivial in that condition. Claims are re-scoped accordingly (consistent with the 2026-11-17 design review). | None: no test item had been run. |
| 2026-11-18 | protocol-v7 | `translate-v3`: when the operator context states a measurable reading, the translator implements that reading and notes any mismatch with the ADR text in `interpretation_notes`; it answers not-checkable only when neither the assumption nor the operator reading is measurable. It uses the policy tolerances. `template-v2` claims are parsed only from the operator statement (never from the policy block). The LLM client gains optional request pacing (`DRIFTWATCH_LLM_MIN_INTERVAL`, a transport setting only). | Dev-set plumbing check (5 dev items, pilot runs, Groq gpt-oss-120b used only for this engineering check): translate-v2 declared 4/5 dev items not checkable despite an explicit operator reading, and template-v2 parsed policy tolerances as claims. | None: no test item had been run. |
| 2026-11-18 | protocol-v8 | `select-v2`: both selection models must also accept C5 `generic_service_metric`: the quantity is request volume, response time or request failures of a web service, not a domain-specific event or ratio, and not a design choice or benefit. Judgements are stored per selector version (`judgements-select-v2.jsonl`). `items-v1` reads the select-v2 judgements. | Dev-set check: 4 of 5 select-v1 dev items were domain-specific (validator jailing, message-type mix, header sizes) or design statements. Mapping them to generic HTTP load or errors on the testbed would misrepresent them, and translate-v3 correctly refused them. | None: no test item had been run. |
| 2026-11-18 | protocol-v9 | **LATENCY family added** (no longer deferred). Fault: Pumba netem (`gaiaadm/pumba:0.11.2`) adds 2000 ms to catalogue egress for a bounded duration. Load goes to front-end `/catalogue`. The bound is a 95th-percentile response time <= 1 s, and items map to front-end, whose response time includes the delayed catalogue call. Truth `derive_latency` uses the k6 per-request durations by start second, with readings p95/p99 x 10/60/300 s and persistence applied. Scenarios `lt-s1..s7` mirror the other families; `lt-s5` uses a staging front-end in front of a delayed staging catalogue (a testbed addition, made after the current official batch). Five predeclared LATENCY phrasings. `template-v3`: quantile parsing (p95, 95th percentile, 95% of requests), 'no higher than', and a fix for an unparenthesised unit alternation that let 'milliseconds' match without a number. | Option B (all three families) was decided on 2026-11-17. Latency is the largest family among selected items. | None: no latency run, and no test item, had been scored. |
| 2026-11-18 | protocol-v10 | **Model assignment fixed before any test run.** Primary model for every LLM method (driftwatch and its ablations, llm-promql, llm-direct): `gemini-3.1-flash-lite`, temperature 0, via the OpenAI-compatible endpoint. The model ID returned by the provider is recorded per call. RQ4 sensitivity: `llama3.1:8b` (open weights, local Ollama) on the canonical condition. The Groq-hosted models used for selection (gpt-oss-120b, qwen3.8-27b) are excluded from the evaluated methods to avoid a selection-evaluation dependency. Budget rule: `llm-direct` (one call per assessment) is run on the first official repetition of each scenario only; spec-based methods run on all repetitions (one call per assumption). Calls are spread across days within free-tier quotas; every exchange is recorded for offline replay. | Free-tier quotas (500 requests per day per model) and independence from the selection models. | None: no test item had been run. |
| 2026-11-18 | protocol-v11 | Code-review fixes before any test run. `acs-eval-v1` semantics: (a) +/-Inf samples are kept (a quantile above the top histogram bucket is a breach), and only NaN is dropped; (b) freshness fails closed: if raw scrape timestamps cannot be read, the evidence is STALE, with age recorded as unknown. Translator catalogue validation now requires an ERROR_RATIO `error_label` to exist on the metric. ACS validation uses full-string matching, rejects non-numeric coverage or quantile, and caps windows at 7 days and step at >= 5 s. `score-v2` fixes: paired differences use only (assumption, run) cases present for both methods; method failures are excluded from abstention precision and recall; macro-F1 skips classes absent from both predictions and references. Transport errors are mapped to QueryError or LLMError (so the product fallback works), and responses are size-bounded. The runner caches the reference per (run, item). | Independent code review (2026-11-18), 12 grounded findings. Deferred as low severity: per-blob caching or rate limiting of extract/infer, and a unique constraint on spec versions. | None: no test item had been run. |
| 2026-11-18 | protocol-v12 | **Closest-prior-work baseline added: `su2026-static`**, reproducing Su et al. (2026) from their replication package (`adr_judge.py`, MIT). Kept verbatim: judge prompts, chunking (800/200), top-5 L2 retrieval, temperature 0.1, and the three labels (Compliant -> SUPPORTED, Not Compliant -> CONTRADICTED, Code is Insufficient -> UNCERTAIN). Declared deviations: the LLM is the primary experiment model (held constant across methods); embeddings use all-MiniLM-L6-v2 when installed, otherwise local Ollama nomic-embed-text (recorded per run); the rule is the ADR assumption, and Decision/Context/Consequence come from the pinned ADR via a heading parser; the codebase is the Sock Shop source at the deployed tags (`data/external/sockshop-src/manifest.json`). It is a secondary comparison, judged once per assumption (one call). Being static, it gives the same verdict in every scenario. | Requested by the project lead: compare directly with the closest published system. | None: no test item had been run. |
| 2026-11-18 | protocol-v13 | **Claims fixed from a fresh literature scan.** Claim A: correct assessment of runtime/deployment-dependent ADR assumptions where a code-only LLM judge (Su et al., reproduced) cannot; per-scenario and family slices on shared cases. Claim B: trustworthiness under degraded telemetry; false-decisive rates on stale/missing (s4, s6) and wrong-environment (s5) cases, and UNCERTAIN precision, vs llm-direct and llm-promql. Claim C: privacy, reproducibility and cost. Three measurements are added: (i) a prompt-content audit counting runtime metric values present in recorded LLM prompts per method; (ii) repeatability: on a seeded random subset of 10 test items (seed 20261117), canonical condition, first repetition, the LLM step is repeated k = 3 times (driftwatch translation; llm-direct judgement), and the verdict-flip rate is reported; (iii) detection latency: for spec-based methods, evaluation every 30 s after the known fault onset until the first CONTRADICTED, reported as censored when it is never reached. Early warning (trend forecasting) is a product feature only and makes no research claim. | Literature scan 2026-11-18 (Su et al. ICSA 2026 Distinguished Paper; Gilda & Gilda; PromCopilot; AlertGuardian; SRE-Llama; De Angelis ICSME 2026; LLM-judge and RCA reliability studies): no prior work combines ADR assumptions, executable checks and runtime evidence; the stated gaps are mapped to these claims. | None: no test item had been run. |
| 2026-11-18 | protocol-v14 | Latency fault injection uses `tc qdisc ... netem delay 2000ms` applied directly to the catalogue container's eth0 from a helper container (`pumba-alpine-nettools`, `--net container:...`, NET_ADMIN). The delay is removed after the scenario's duration and always at run end. LATENCY scenarios send 20 req/s (front-end) with k6 `MAX_VU_FACTOR=15`, because 2 s per catalogue round trip makes front-end requests take about 8-10 s and would otherwise exhaust the virtual users and create load gaps. TP/ER scenarios are unchanged (default factor 8; the load script's text changed but its TP/ER behaviour is identical). The staging front-end (`front-end-staging`) is added for `lt-s5`; the testbed now has 6 scrape targets. | Engineering smoke test: Pumba 0.11.2 cannot talk to Docker Engine 29 (API 1.42 < 1.44). Direct tc produced p50 7-10 s during the delay and ~6 ms before and after. | None: no latency run had been recorded. |
| 2026-11-19 | protocol-v15 | **Author audit completed and applied.** The author answered Q1-Q5 for all 88 audit rows (all disagreements plus a seeded random 30), blind to the model answers. Agreement with the two selection models is low to moderate (raw 65-92%, Cohen's kappa 0.16-0.52 per criterion; Q5 family kappa 0.52; model A vs B kappa 0.11-0.33; selection precision 0.33, recall 0.21, kappa 0.02), and is reported as a limitation of single-pass LLM selection and of a single non-expert human rater. As protocol-v5 provides, the 12 audited items that both models accepted but the author rejected under the strict rule (Q1-Q4 all yes, Q5 not N) were excluded; items-v1 was rebuilt: 73 unique quotes, 6 dev, 67 test (41 latency, 20 throughput, 6 errors). The ERRORS family is therefore small and its results are labelled exploratory. Unaudited items remain in the benchmark and are labelled LLM-selected. | Rule was fixed in v5; applied before any test result. | None: no method had been run on test items. |
| 2026-11-19 | protocol-v16 | **Quota handling fixed before any test run.** The primary model stays `gemini-3.1-flash-lite` for every LLM method (v10 unchanged). No stage mixes models or providers; `FallbackClient` and multiple accounts are not used. `runner-v2`: a provider error (HTTP 429/5xx, unreachable, or retries exhausted) raises `ProviderUnavailable`, stops the stage with exit code 75 and writes no interpretation or result; rerunning the same command resumes. Only a reply the model actually returned that is invalid counts as a method failure. Before scoring, a check confirms no provider-error records remain. Estimated load about 1,180-1,410 cloud calls (main 201-268, direct 469, varied 134-201, nobound 134-201, repeat 240-270) over 3-5 days within the free quota; order: main, direct, varied, nobound, repeat; llama (local) at any time. | Code review: quota exhaustion was recorded as INVALID / PROVIDER_ERROR / LLM_FAILED and cached, so a resumed run would never retry those cases and failure rates would be inflated, worst for llm-promql. Alternatives rejected: mixing providers (breaks same-model comparison), a weaker local primary, batching or subsetting llm-direct. | None: no method had been run on test items. |
| 2026-11-19 | protocol-v17 | **Benchmark and recordings frozen.** 63 official runs recorded (21 scenarios x 3 repetitions: tp, er, lt), all loaded and validated (no load gap, k6 exit 0). Items frozen: items-test.jsonl sha256 8d62a8162d774e99967b5522e7b9a7f517dedd335c5bd7a7d55e0a8107eed7c8 (67 items: 41 latency, 20 throughput, 6 errors); items-dev.jsonl sha256 155bf94f9ccc692026a4833c7bacc39515eef01a7130b233b5672916e81339c8 (6 items). Pipeline smoke check on the 6 dev items with local llama3.1:8b (not a test result): the non-LLM template baseline reaches 0.99 accuracy with a canonical bound; the 8B model fails most translations (invalid JSON, NOT_CHECKABLE), which is reported in the RQ4 sensitivity stage. Torn trailing lines in results/interpretations are skipped on resume. | Freeze before any test-set result. | None: no test item had been run by any method. |
| 2026-11-19 | protocol-v18 | **Post-hoc exploratory stage after test exposure.** `results/main` (`translate-v3`) stays the primary confirmatory result under the section 8 rule and is reported as a trade-off (driftwatch decisive error 0.16 vs llm-promql 0.33, but coverage 0.30 vs 0.72). (1) RQ3 failure analysis: 41/67 items NOT_CHECKABLE (37 first-reply refusals that ignored the operator's reading; 4 ERRORS items refused after a repair message that listed only HISTOGRAM_QUANTILE), 0 INVALID; the 63 decisive errors on specs come from 21 specs with a 300 s rate window in lt-s4. (2) `translate-v4`: the operator reading takes precedence over vague ADR wording; repair messages list catalogue metrics that suit the requested aggregation; `_count` is named for rates and ratios. Tuned on the 6 dev items only, frozen by commit before one run on test items (`context` and `context_no_bound`), written to `results/v4-*`. Baselines are not rerun. Labelled post-hoc and exploratory. The other stages (direct, varied, nobound, repeat, llama) continue with translate-v3. (3) The `score_benchmark.py` provider-leak check now matches only exact transport errors, because model text containing "HTTP 5xx" tripped it; no score changes. | Main-stage failure analysis, 19 Nov 2026. | None: results/main is kept as is. |
| 2026-11-20 | protocol-v19 | **RQ3 refusal coding, round 2 (post-hoc, exploratory).** Round 1 (form `refusals_form_for_teammates.md`) had two coders, the first author and teammate Gampa Raghini, agreeing on 14 of 37 items (kappa about 0.00). The round-1 N rule ("the operator reading gives a clear limit") was true for every item, so it was ambiguous. Round 2 uses `results/main/refusals_form_v2_for_teammates.md`: a step-by-step rule based on criterion C5 of protocol-v8 (would a check on the operator's limit test what the ADR sentence claims?), with the model's refusal reason hidden, and 3-4 coders working blind. Round-1 agreement is reported next to round 2. The author's round-2 codes are reported separately because the author has seen the round-1 disagreement; the main agreement figure uses the teammates only. Raw agreement and Gwet AC1 are reported as well as kappa. Majority label, ties go to "?". The rule and items are not changed after round 2 answers are seen. | Round 1 disagreement, 20 Nov 2026. | None: no scores change. |
| 2026-11-21 | protocol-v20 | **translate-v4 frozen (post-hoc, exploratory, protocol-v18 stage).** Dev trial on the 6 development items only (`results/v4-dev-r1`, 12 Gemini calls, methods driftwatch, driftwatch-v4, template): translate-v3 built a check on 2 of 6 items (coverage 0.24, decisive error 0.11, 114 cases); translate-v4 built a check on 3 of 6 (coverage 0.37, decisive error 0.07, 114 cases); the template reached coverage 0.69, error 0.01. The one extra item is a throughput item whose operator reading gave a limit. The 3 items v4 still declines appear to be non-runtime statements (indexation procedure, database working hours, lock management); this is the author's reading and was not coded by the round-2 coders. **No prompt change was made after seeing the dev result**: the v4 prompt is used as written on 19 Nov (commit b200c82), so there was no tuning loop on dev. `src/driftwatch/runtime/translator.py` sha256 492af8b1786b70c72d2f3e8b62dee339f1ab4ef90719fcd21f46c3ba45c766b6. Frozen by the commit that adds this entry. Next: one run on the 67 test items, `driftwatch-v4` only, conditions `context` (`results/v4-main`) and `context_no_bound` (`results/v4-nobound`); baselines are not rerun; always labelled post-hoc and exploratory, never in place of the translate-v3 primary result. | Dev trial 21 Nov 2026; 6 items is too few for any inference. | None: no scores change. |
