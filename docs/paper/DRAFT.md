# Beyond the Code: Checking Runtime-Dependent Assumptions of Architectural Decisions with Executable, Abstaining Monitors

*Working draft, updated 2026-11-19. Target: IEEE conference format. Section 7 holds the results of the primary (main) stage, which are final under protocol v17; the other stages (llm-direct, varied wording, no-bound, repeatability, llama) are marked as pending. Sections 8-9 are placeholders.*

## Abstract

Architecture Decision Records (ADRs) rest on assumptions about how a system behaves in operation, such as expected request rates, error budgets and latency. These assumptions decay silently as load and deployment change. Recent work on LLM-based ADR checking compares decisions with code and reports that such checking falls short for deployment-oriented decisions, because the relevant facts "cannot be inferred from code snippets alone". We study the complementary task of checking whether a runtime assumption in an ADR held in a given scope and time window, using telemetry rather than code. Our method, DriftWatch, has an LLM translate an assumption into a typed Assumption Check Specification (ACS), which is validated against a live metric catalogue and executed by a deterministic evaluator that returns SUPPORTED, CONTRADICTED or UNCERTAIN with a reason code. The evaluator abstains when evidence is stale, missing, under-covered or about the wrong scope. To evaluate without human annotators we build an execution-grounded benchmark. Runtime assumptions are screened from real ADRs in a public corpus, adapted verbatim to a Sock Shop testbed, and run against controlled load and fault scenarios. Each case has two references: `scenario_truth` from independent request logs, and `warranted_status`, which is what the available evidence justified, including UNCERTAIN. We compare DriftWatch with a template baseline, an LLM alert-rule baseline and a direct LLM judge, plus three ablations, over [RESULT: number of items and cases] and [RESULT: number of models] models. Estimated prevalence of runtime-dependent assumptions among screened ADRs is [RESULT: share, interval]. DriftWatch's decisive error rate against `warranted_status` is [RESULT: value, interval] at coverage [RESULT: value], against [RESULT: baseline values]. Failure analysis shows [RESULT: dominant translation error types], and [RESULT: share of errors caught by validation or abstention]. The protocol, corpus manifest, scenarios, prompts and recordings are released as open artifacts.

**Keywords:** architecture decision records, architectural assumptions, runtime verification, LLM, abstention, benchmark.

## 1. Introduction

Architecture Decision Records document why a system is built the way it is. Many of the reasons are assumptions about operating conditions: "the catalogue service will see fewer than a thousand requests per second", "failures stay below one percent". Nobody re-reads an ADR when traffic grows or a service is moved. The assumption stays in the repository while the system drifts away from it.

Checking assumptions against code does not solve this. A request rate, an error ratio or a saturation level is a property of a running deployment under load, not of a source file. Su et al. recently evaluated LLMs on detecting violations of architectural decisions in code [REF:su2026] (arXiv:2602.07609, ICSA 2026). Their data show how large the gap is. *Infrastructure and Deployment-Specific* is their largest error category, with 39 of 92 disagreement cases (42%). Their abstract states that accuracy "falls short for implicit or deployment-oriented decisions that depend on deployment configuration or organizational knowledge". They also write that some ADRs "involve architectural concepts, runtime behaviour, resource consumption, or interactions with external services", and that such reasoning "cannot be inferred from code snippets alone". The study is entirely static: nothing is executed or observed. Its ground truth is three authors checking 305 sampled cases, and no inter-rater statistic is reported. Its *Not Compliant* label merges "contradicted" with "no evidence", and the authors report models having "difficulty distinguishing between 'no violation' and 'insufficient information'".

This leaves two open questions. Do the runtime assumptions behind ADRs hold under operating conditions, and can a tool check them from telemetry? And how should such a checker be graded when no second human annotator is available and any single author's labels would be circular?

We address both. We frame the task as checking one assumption in one scope over one time window, with three outcomes: SUPPORTED, CONTRADICTED and UNCERTAIN. UNCERTAIN means that observation was attempted and was inconclusive, for instance because data were stale, missing or from the wrong scope. It is not the same as Su et al.'s "Cannot Infer from Code", which means the question is out of scope for code. Our method translates the assumption with an LLM into an executable specification and evaluates it with a deterministic, abstaining procedure. Our evaluation replaces human labels with execution: real ADR assumptions are run on a testbed under scripted load and faults, and the references are computed from the load generator's own records.

We do not claim that any single component is new. Assumption management, temporal validity, natural-language-to-monitor translation and abstaining claim verification all have prior work (Section 3). Our contribution is their combination for ADR assumptions, and an evaluation that exposes where the combination helps and where it does not.

**Contributions.**

- **Claim A (runtime-dependent assumptions).** DriftWatch assesses ADR assumptions that depend on runtime or deployment behaviour, which a code-only LLM judge cannot. We evaluate this head-to-head against a reproduction of the pipeline of Su et al. [REF:su2026] (their prompts, chunking and retrieval, with declared deviations) on shared cases, with per-scenario and family slices. [RESULT: Claim A comparison]
- **Claim B (trustworthiness under degraded telemetry).** On stale, missing and wrong-environment evidence, the method abstains with UNCERTAIN and a reason code instead of fabricating a verdict, and does not confuse environments. We report false-decisive rates and UNCERTAIN precision against a direct LLM judge and an LLM-generated alert-rule baseline. [RESULT: Claim B comparison]
- **Claim C (privacy, reproducibility and cost).** No runtime metric values reach the LLM (prompt-content audit); given an approved check, verdicts are deterministic (verdict flip rate over k = 3 repeats); interpretation is a one-off cost (call and token accounting); and we measure detection latency after fault onset. [RESULT: Claim C measurements]
- **Method and benchmark.** The Assumption Check Specification (ACS), an LLM translation step with catalogue validation and at most one repair, and a deterministic evaluator with explicit reason codes. The execution-grounded benchmark has two references per case, `scenario_truth` and `warranted_status`, and needs no human annotators. The decision rule is predeclared and allows a negative result.
- **Open artifact.** The frozen protocol with its amendment log, the corpus manifest, scenario specifications, prompts, LLM recordings and one-command reproduction scripts.

## 2. Terminology

An *assumption* is a statement in an ADR about the system's operating environment that the decision relies on. A *case* is one assumption evaluated in one scope (service and environment) over one window ending at an assessment time. *Scenario truth* is what happened in a controlled run. *Warranted status* is the status that the evidence available at assessment time justified under a stated monitoring policy.

## 3. Background and Related Work

**ADRs and architectural assumptions.** Architectural assumptions are a long-standing research topic. Roeller et al. [REF:roeller2006] recover implicit assumptions from existing products, and Lago and van Vliet [REF:lago2005] argue for modelling them explicitly. Yang et al. study how practitioners understand, document and manage assumptions [REF:yang2016survey; REF:yang2017aadf; REF:yang2018aam; REF:yang2018mapping], including an evolution viewpoint and a process for evaluating and maintaining invalid assumptions. Automated work covers self-claimed assumptions in code comments [REF:yang2021sca], extraction from GitHub with a temporal knowledge graph [REF:yang2023miner], and sentence-level identification in AssuEval [REF:assueval]. These works record, classify and track assumptions. None of them, to the extent we inspected, executes a check of an assumption against operational telemetry, which is our task. Assumption identification itself is not our contribution: we rely on an LLM screen only to select candidates.

**LLMs for architecture and ADR checking.** Su et al. [REF:su2026] evaluate whether code conforms to ADR decisions, using retrieved code snippets and a Compliant / Not Compliant / Cannot-Infer label set. We differ in the object (assumptions, not decisions), the evidence (runtime telemetry, not code), the evaluation (execution-grounded, not manual labels) and the meaning of the abstention label. Gilda and Gilda [REF:gilda2026] argue that architectural decisions need epistemic status and temporal-validity tracking, and report a retrospective audit of two internal projects. They do not check assumptions against runtime evidence. Related ADR work on mining [REF:adrminer], generation [REF:draft2025] and enforcement [REF:schellander2026] [VERIFY: thesis only, not read in full] addresses documents and conformance rules rather than the truth of runtime claims.

**Runtime verification and assumption monitoring.** Runtime verification checks executions against formal properties [REF:sokolsky2016]. Sokolsky et al. [REF:sokolsky2016] monitor environment assumptions of components, and REAssuRE [REF:reassure] checks design-time assumptions at run time. Marmsoler and Petrovska [REF:marmsoler2019] use runtime verification to detect violations of architectural design decisions and constraints through monitors generated from formal constraints. DriftWatch differs from the latter in object: it checks whether the assumptions behind a decision still hold, not whether the system violates the decision. These approaches take formal or engineer-written specifications. Our input is ADR prose, and the difficulty we study is the translation of that prose into a correct, scoped specification, together with the decision of when not to answer.

**Natural language to monitors and queries.** nl2spec [REF:nl2spec] translates natural language to temporal logic. Cohen and Peled [REF:cohenpeled] (AISoLA proceedings, LNCS 14129, DOI 10.1007/978-3-031-73741-1_23) translate natural language to runtime monitors. PromCopilot [REF:promcopilot] (arXiv:2503.03114) generates PromQL from natural language. VLTL-Bench [REF:vltlbench] provides sample traces for validating natural-language-to-LTL translations. We take from it the idea of judging a translation by its behaviour on traces. We differ by (i) grading against what the evidence justified, not only against what happened, (ii) enforcing scope, freshness, persistence and sample support, which raw query generation omits, and (iii) using real ADR assumptions.

**Claim verification with abstention.** FEVER [REF:fever] introduced Supported / Refuted / NotEnoughInfo labels, and TSVer [REF:tsver] verifies claims against time series. The three-way label set is not new. What we add is a reason-coded abstention grounded in measurable properties of the evidence (staleness, coverage, scope), and a reference that penalises abstention when the evidence was in fact sufficient.

**Runtime traces versus design-time models.** De Angelis et al. [REF:deangelis2026] compare runtime traces with design-time sequence diagrams, using deterministic diffing and an LLM only to write reports [VERIFY: details from a secondary description]. Their object is structural drift between behaviour and model, not the assumptions behind a decision.

**LLMs for alerting and SLOs.** AlertGuardian [REF:alertguardian] uses LLM multi-agent refinement of Prometheus alert rules, evaluates by SRE acceptance, and avoids generating new rules because of LLM randomness [VERIFY]. It has no execution ground truth. SRE-Llama [REF:srellama] generates SLOs and alerts without a correctness evaluation [VERIFY]. Our `llm-promql` baseline is of this kind, and our benchmark supplies the missing ground truth.

**Reliability of LLM judges over telemetry.** Gopal and Krishnan [REF:gopal2026] report that root-cause-analysis agents fail to follow grounded reasoning chains and that offline rules help [VERIFY]. Dussert [REF:dussert2026] reports 51.5 to 69.1 percent agreement between LLM judges and position bias [VERIFY: setting and exact figures]. These results motivate deterministic evaluation and abstention in our design.

## 4. Approach

### 4.1 Task formulation

The unit of evaluation is an assumption, a scope and a window. Given the assumption text, an operator context, a metric catalogue and an assessment time, a method returns one of three statuses. SUPPORTED means the assumption held over the window and the evidence was adequate. CONTRADICTED means a violation persisted. UNCERTAIN means observation was inconclusive, and it carries a reason code. A monitoring policy (`policy-v1`) is stated in plain text to every method. A violation counts only if it lasts continuously for at least 120 s, evidence is stale if the newest raw measurement is more than 60 s old at assessment time, and at least 80% of the window must be covered by measurements to conclude that the assumption held.

### 4.2 Assumption Check Specification

An ACS (`acs-v1`) binds one assumption to an executable, scoped claim. Every field that changes the meaning of the check is explicit. The fields are: the verbatim source text; the metric; the aggregation (rate sum, gauge sum, gauge max, histogram quantile or error ratio); comparator, threshold and unit; scope labels (service and environment), with an empty scope allowed only when explicitly declared global; rate window, lookback window and step; persistence seconds; minimum coverage; maximum staleness; and interpretation notes recording how ambiguous wording was resolved. A verdict can therefore be reconstructed from the spec, the samples and the evaluation time.

### 4.3 Translation and validation

An LLM (`translate-v2`) returns one JSON ACS, or `checkable=false` if the assumption cannot be expressed against the catalogue. A static validator checks structure and the live catalogue: the metric exists, the scope labels exist, and the aggregation suits the metric type. On failure the model gets one repair attempt. PromQL is then built deterministically from validated fields, so the model never writes the executed query. Temperature is 0, and every exchange is recorded under a request hash for replay.

### 4.4 Abstaining evaluator

The evaluator (`acs-eval-v1`) applies this order: (1) query failure gives UNCERTAIN/QUERY_FAILED; (2) no series ever observed for the declared scope gives UNCERTAIN/SCOPE_NOT_OBSERVED; (3) scope exists but no usable samples in the window gives UNCERTAIN/NO_DATA; (4) a violation that persists for at least the persistence duration gives CONTRADICTED/VIOLATION_PERSISTED; (5) stale newest raw scrape gives UNCERTAIN/STALE; (6) coverage below the minimum gives UNCERTAIN/INSUFFICIENT_COVERAGE; (7) otherwise SUPPORTED, with reason WITHIN_BOUND or TRANSIENT_EXCURSIONS_ONLY.

The ordering is deliberate. A persistent violation inside the window is a valid counterexample even when coverage is partial or the newest sample is stale, so contradiction precedes the staleness and coverage checks. The verdict records the flags. Support requires adequate evidence, so it comes last.

Freshness uses raw scrape timestamps (`max(timestamp(<scope selector>))`), not the derived series. Functions such as `rate()` keep emitting values for one range window after the last real scrape, which would hide an outage and make stale data look fresh.

**Product features outside the evaluation.** The DriftWatch application also provides GitHub ADR discovery at pinned commits, AI-inferred assumptions anchored to verified ADR passages with mandatory human confirmation, grounded rule-based recommendations, and a provider fallback chain. These are engineering features. None is evaluated here, and we make no research claim about them.

### 4.5 Human approval

In the product, the ACS is presented to a person who confirms or edits it before it is scheduled. In the experiments the human step is omitted, and each method interprets once per assumption. This isolates interpretation quality and is a deliberate simplification (Section 8).

## 5. Evaluation Design

The design is fixed in a protocol (`protocol-v1`, amended to v9), described here in condensed form.

### 5.1 Research questions

- **RQ1 (prevalence).** What share of screened ADRs contain an assumption whose evidence source is runtime? The estimate is LLM-based and labelled as such.
- **RQ2 (correctness, primary).** On the execution-grounded benchmark, how do the methods compare on decisive error against `warranted_status`, at reported coverage?
- **RQ3 (failure modes).** Where does interpretation go wrong (metric, scope, window, unit, threshold), and do validation and abstention catch it?
- **RQ4 (model sensitivity).** Do the results change across models?

### 5.2 Corpus pipeline

The sampling frame is the replication package of Su et al. [REF:su2026] (CC BY 4.0, with provenance recorded); their labels are not used as ground truth. Their paper reports 980 ADRs from 109 repositories; the replication package (`judge_marco_statuscorrection.csv`) lists 1,317 individual decisions extracted from those ADRs after status correction. Each ADR file behind the 1,317 decisions is pinned to its repository's last commit on or before 2025-09-02, which yields 866 files, of which 840 were fetched (20 pin failures, 6 fetch failures). A licence filter keeps 697 openly licensed files and excludes files with no licence (56) or no asserted licence (87).

An LLM screen (`screen-v1`) extracts assumptions with a verbatim quote, an evidence source (code, configuration/deployment, runtime, organisational, external) and, for runtime, a runtime family. Each quote is verified by normalised substring match (at least 12 characters). Unverified quotes are retained but flagged and excluded from sampling. Benchmark items must have a verified quote, a runtime evidence source and one of three families: THROUGHPUT, ERRORS or LATENCY (the last two added in v4 and v9). Selection (`select-v2`) uses two models from different vendors, both different from the screening model. An item is included only if both accept the screening criteria C1-C3, agree on the family, and accept C5 (`generic_service_metric`): the quantity must be request volume, response time or request failures of a web service, not a domain-specific event or ratio and not a design choice or benefit. C5 was added after a development check found that most selected items were domain-specific or design statements that could not be mapped to generic HTTP load without misrepresenting them. Identical quotes are merged. A seeded, family-stratified selection yields a development split of 5 items, used only for plumbing checks, and a test split of the rest. The funnel is: 840 fetched ADR files, 697 openly licensed, 697 screened (1,438 candidate assumptions; 651 files contain at least one); 214 quote-verified runtime candidates in the three families were judged by both selection models, of which 89 were accepted by both, 53 produced a model disagreement, 5 a family disagreement and 67 were rejected by both. After the author audit (Section 5.8) removed 12 more, 77 candidates remain, which are 73 unique quotes: 6 development items and 67 test items (41 latency, 20 throughput, 6 errors). The small errors family is labelled exploratory.

### 5.3 Adaptation to the testbed

Wording is kept as in the quote. The quote is used verbatim, and the testbed bound is given only in the operator context: at most 100 requests/s (THROUGHPUT), at most 1% HTTP 5xx (ERRORS), or a 95th-percentile response time of at most 1 s (LATENCY). Items with numeric originals are told that the bound is rescaled. ERRORS items map to `catalogue`, LATENCY items to `front-end` (whose response time includes the delayed catalogue call), and THROUGHPUT items to `catalogue` for backend components and otherwise `front-end`; the environment is `prod`. Every method receives identical text and catalogue. Each item has a published row with the original quote and every rule applied, so the adaptation can be audited. The benchmark therefore tests interpretation of the form of real assumptions, not validity of the original systems.

### 5.4 Testbed and scenarios

The testbed is Weaveworks Sock Shop with Prometheus (5 s scrape; `env` and `service` labels added), k6 open-model arrival-rate load, and a controller that runs a scenario spec. The controller can withdraw telemetry targets while the service keeps serving, and can stop and start the catalogue database. It records a manifest (spec hash, git commit, image and script hashes) for every run. Production and staging environments are present. Achieved request counts come from k6's own per-request records and telemetry availability from the controller's action log. Neither uses Prometheus or any DriftWatch code.

Three scenario families, with seven scenarios each, are used. The *traffic* family (`tp-s1..s7`) covers normal load, sustained violation, brief excursion, violation during a telemetry outage, load in the wrong scope (staging), stale telemetry, and early violation. The *error* family (`er-s1..s7`) uses the catalogue database stopped and started, with a 1% failure bound. The *latency* family (`lt-s1..s7`) mirrors the others: Pumba (netem) adds 2000 ms to catalogue egress for a bounded duration while load goes to front-end `/catalogue`, against a 95th-percentile bound of 1 s. Its staging scenario (`lt-s5`) was a testbed addition made after the first official batch. Magnitudes are placed far from the policy tolerances, so no reading of the assumption is a close call.

*Design observation.* The Sock Shop front-end returns HTTP 200 with an error body when the catalogue returns HTTP 500. Front-end metrics therefore mask catalogue failures. The error scenarios send load directly to the catalogue for this reason. This shows that metric choice and scope matter for correctness, and not only threshold parsing.

### 5.5 Reference outcomes

`truth-v3` derives `scenario_truth` from per-request ledger records, counted by request start time. Rates are read as 10 s, 60 s and 300 s rolling means, each applying the persistence rule, and error ratios are read similarly under two failure definitions. Latency uses the per-request durations by start second, with p95 and p99 readings over the same three windows and persistence applied. If all readings agree the truth is HOLDS or VIOLATED, otherwise AMBIGUOUS, and AMBIGUOUS cases are counted but not scored.

`warranted_status` applies the policy tolerances to the truth and to the controller's availability log. A violation that was observable for at least the persistence duration is CONTRADICTED. Otherwise, a stale tail, coverage below the minimum, or a violation that was barely observable gives UNCERTAIN. Otherwise the status is SUPPORTED. The two references can differ by design: a violation hidden by an outage has truth VIOLATED and warranted status UNCERTAIN, and a method that answers SUPPORTED there makes a missed violation. Sensitivity re-derivations use strict and lenient policies.

### 5.6 Methods and ablations

- **`driftwatch`**: the full method of Section 4.
- **Ablations**: `driftwatch-no-scope` (system-wide sum), `driftwatch-no-fresh` (staleness and coverage checks off) and `driftwatch-no-persist` (any violating step contradicts).
- **`template`** (`template-v2`, extended to `template-v3` for latency): a deterministic reference, not a competitor to beat. It parses comparator, number, unit and, in v3, quantile wording (p95, 95th percentile) from the operator statement only, with a metric-type and name lookup, sharing the same evaluator. Parity with it is reported as a finding.
- **`llm-promql`**: the model writes a Prometheus alert rule with a `for:` duration; a firing alert means CONTRADICTED, with no scope or freshness checks.
- **`llm-direct`**: the model reads a per-service, per-environment evidence table and returns a status.
- **`su2026-static`** (protocol v12): a reproduction of Su et al. [REF:su2026] from their replication package, keeping their judge prompts, chunking (800/200), top-5 retrieval, temperature 0.1 and three labels (mapped to SUPPORTED, CONTRADICTED, UNCERTAIN), with declared deviations (the primary experiment model, local embeddings, the assumption as the rule, the Sock Shop source at the deployed tags). It is a secondary comparison with one call per assumption.

All methods receive the same assumption text, operator context, policy text and catalogue. The ACS methods and `template` share one evaluator, interpretation happens once per assumption, and the harness fixes window and assessment time.

Three input conditions are used. In `context` (primary) the operator context states the canonical bound. In `context_varied` (secondary, interpretation robustness) the same bound is phrased in one of five predeclared phrasings per family (units, fractions, error budgets), seeded per item. In `context_no_bound` (secondary, abstention) only the scope sentence is given, the warranted status is UNCERTAIN for every case, and any decisive output is an error. The first condition showed on a development check that interpretation is trivial when the bound is canonical, which is why the other two exist.

For Claim C (protocol v13) we add three measurements: (i) a prompt-content audit counting runtime metric values present in recorded LLM prompts per method; (ii) repeatability, the verdict-flip rate when the LLM step is repeated k = 3 times on a seeded random subset of 10 test items in the canonical condition; and (iii) detection latency, evaluating every 30 s after the known fault onset until the first CONTRADICTED, censored when never reached. Call and token counts give the interpretation cost.

### 5.7 Metrics and analysis

The primary metric is **decisive error rate**: among scored cases, the share of decisive outputs (SUPPORTED or CONTRADICTED) that differ from `warranted_status`, reported with coverage (decisive outputs over scored cases). It is undefined when a method makes no decisive output. Secondary metrics are accuracy, macro-F1, confusion matrices, **unwarranted abstention** (UNCERTAIN when the reference was decisive), abstention precision and recall, missed violations against `scenario_truth`, a separate failure rate for provider errors, per-scenario breakdowns, and reason-code counts for RQ3.

Uncertainty uses a paired, assumption-clustered bootstrap of the difference (whole assumptions resampled with all cases, 2000 resamples, fixed seed, 95% percentile interval). The primary comparison is DriftWatch against the practitioner-style LLM methods `llm-promql` and `llm-direct`, on the test split, per model and condition. `template` is a deterministic reference and not a method to beat. An improvement is reported only if the difference in decisive error favours DriftWatch with an interval excluding zero and coverage is not lower by more than 0.10. Otherwise the result is reported as a trade-off or negative result. Ablations are descriptive. We also report model-call cost: the one-off interpretation calls made once per assumption (DriftWatch, `llm-promql`) are separated from the per-assessment calls that `llm-direct` needs at every assessment, whereas the deterministic evaluator and `template` need none after interpretation.

### 5.8 Human audit of the selection

The author answered five blind yes/no/type questions for 88 candidate quotes (all 58 disagreement cases plus a seeded random 30), without seeing the model answers: is it about the team's own system, is it about operation, can request rate, response time or error rate show it, does it state an expected limit, and which family. Agreement between the author and the two selection models was low to moderate: raw agreement 65 to 92 percent and Cohen's kappa 0.16 to 0.52 per criterion (family kappa 0.52 for the first model), and the two models agreed with each other with kappa 0.11 to 0.33. Against the author's strict inclusion rule, the models' joint selection had precision 0.33 and recall 0.21 on the audited rows. As declared in advance, the 12 audited items that both models accepted but the author rejected were excluded. The audit is a single non-expert rater, so it bounds the selection quality but cannot establish it. A blind re-audit of all 88 rows after at least 14 days will report test-retest agreement. [RESULT: re-audit kappa]

### 5.9 Protocol freeze and amendments

The ACS schema, prompts, evaluator, methods, reference rules and scenarios are frozen and hashed before benchmark runs. Changes require a dated amendment and a new version string. Amendments v2 to v17 were made on 2026-11-17 to 2026-11-19 before any method was run on a test item; they are disclosed here for transparency. Amendment v18 was made after the primary test results were seen and is disclosed separately. They followed an independent design review (v2) and testbed quality checks (v3, v4).

- **v2.** The reference tolerances moved into a shared policy given to every method. Reviewers had found that the grader's tolerances equalled DriftWatch's defaults, that strategic abstention was unpenalised and that the baselines were under-equipped. The baselines were strengthened, unwarranted-abstention metrics added, and the decision rule moved to a paired bootstrap.
- **v3.** Counting by request start time rather than completion time, the 1 s reading dropped, and a withdrawal not restored lasting to the window end. Completion-time counting and load-generator starvation had produced spurious one-second peaks, making normal runs ambiguous. The first seven throughput runs became pilot runs, used only for pipeline checks.
- **v4.** The persistence rule is applied to every reading, and the error family was added. The reference had ignored a rule that the policy text states to every method. Consequently the 30 s brief excursion scenario became HOLDS/SUPPORTED and is scored.

- **v5.** Item construction and selection (`select-v1`, two vendors) were fixed, and the ERRORS family entered the benchmark.
- **v6.** The primary claim was re-specified: DriftWatch against `llm-promql` and `llm-direct`, with `template-v2` as a deterministic reference, and the three input conditions were defined. A development dry run showed that `template-v2` matched every reference under the canonical bound.
- **v7.** `translate-v3` implements the operator's measurable reading and notes mismatches with the ADR text. This followed a development check in which `translate-v2` declared 4 of 5 items not checkable and `template-v2` parsed policy tolerances as claims.
- **v8.** `select-v2` added the generic-service-metric criterion (C5), after 4 of 5 development items proved domain-specific or design statements.
- **v9.** The LATENCY family was added (Pumba netem, `truth` for latency, `lt-s1..s7`, `template-v3`).

- **v10 to v14.** Model plan (one primary model for every LLM method; a local open-weights model as a sensitivity check; the selection models never evaluated), the Su et al. reproduction, the claims A, B and C, tc-netem latency injection (Pumba failed on the current container runtime), and the final ledger-based truth derivation.
- **v15.** The author audit was applied and the benchmark rebuilt (73 unique quotes; 6 development, 67 test).
- **v16.** A provider outage (quota or server error) is never scored as a method result: the stage stops without writing a record and resumes later.
- **v17.** The benchmark and the 63 recordings were frozen with checksums (tag `benchmark-frozen-v1`).
- **v18 (post-hoc).** After the primary results were seen, a failure analysis was added and one exploratory `translate-v4` stage was declared (Section 7.4). It does not replace the primary result.

The v4 and v6 changes alter references or claims, so we state plainly that they were driven by internal consistency and development checks, not by any scored method result.

## 6. Threats to Validity

**Construct validity.** The benchmark checks two claim families (throughput, error ratio) against bounds that replace the original numbers, so it tests interpretation of the assumption's form and not the original system. `warranted_status` encodes the author's reference tolerances (120 s, 60 s, 80%). Scenarios sit far from them, and sensitivity re-scoring is reported, but the choice is still the author's. The one-to-one mapping of front-end to catalogue requests is a design assumption, checked per run. Scoring against `warranted_status` rewards the abstention rules the policy states, so results measure agreement with that policy, not with an operator's preferences.

**Internal validity.** One author built the pipeline, adaptation rules, scenarios and reference rules, and there is no independent annotator. Ground truth comes from load-generator records and not from labels, but the rules that turn records into references are the author's. Screening is single-pass by an LLM, so prevalence and selection inherit its errors, and the author's audit of 88 candidate quotes covers only part of the sample and showed low to moderate agreement with the selection models. Template and prompt authors know the testbed; the development split limits this but does not remove it. Protocol amendments v2 to v4 occurred after the design was first written, though before any method was scored. Repeated runs share one testbed and one laptop. Error types for RQ3 are coded by the author.

**External validity.** There is one benchmark application (Sock Shop), synthetic constant-rate load, and few runtime families. Real workloads, noisy baselines, other metrics and other observability stacks are untested. The corpus is limited to ADRs with open licences in Su et al.'s frame, which is subject to survivorship and documentation-quality bias. The human review step of the product is not evaluated, so we make no claim about end-to-end user benefit, and no user study is reported.

**Conclusion validity.** A small number of distinct assumptions yields wide intervals; clustering by assumption makes them honest but possibly uninformative. The models may have seen these public ADRs (contamination). Free-tier models can change or be retired, so we record response model IDs and replayable recordings, but a later rerun on the same ID may differ. Rate limits can interrupt runs; provider failures are not scored as outputs and runs are resumable. Sleep or interruption of the host could disturb timing, which the runner guards against by rejecting runs with load gaps.

## 7. Results

All numbers in this section come from the frozen primary stage (`results/main`, `translate-v3`, primary model `gemini-3.1-flash-lite`, canonical-bound condition) on the 67 test items and 63 recorded runs (3 repetitions of 21 scenarios). 1,266 cases per method are scorable. Intervals are 95 percent clustered bootstrap intervals. [RESULT: the llm-direct, varied-wording, no-bound, repeatability and llama stages are pending and will be added here.]

### 7.1 Primary comparison (RQ2, Claim A)

| Method | Decisive error | 95% CI | Coverage | Accuracy | Macro-F1 | Unwarranted abstention |
|---|---|---|---|---|---|---|
| `template` (reference) | 0.01 | [0.00, 0.01] | 0.69 | 1.00 | 1.00 | 0.00 |
| `driftwatch` | 0.16 | [0.13, 0.19] | 0.30 | 0.52 | 0.52 | 0.63 |
| `llm-promql` | 0.33 | [0.33, 0.34] | 0.72 | 0.56 | 0.54 | 0.30 |
| `su2026-static` | 0.67 | [0.66, 0.68] | 0.46 | 0.32 | 0.28 | 0.55 |

Against the reproduction of Su et al., DriftWatch makes far fewer wrong decisive statements (paired difference in decisive error -0.51, interval [-0.54, -0.48]) and is more accurate (+0.20, [+0.14, +0.27]). Against the alert-rule baseline `llm-promql`, DriftWatch's decisive error is lower by 0.17 ([-0.20, -0.14]), but its coverage is 0.42 lower. The decision rule of Section 5.7 allows a coverage loss of at most 0.10, so we report this as a **trade-off, not an improvement**: DriftWatch answers less often and is wrong much less often when it answers, and its overall accuracy is not distinguishable from `llm-promql` (-0.04, [-0.10, +0.03]). The deterministic `template` is nearly perfect when the bound is stated canonically, as the protocol predicted, so it is a ceiling for the evaluation step and not a method DriftWatch is expected to beat.

### 7.2 Where the evaluator helps (ablations)

| Variant | Decisive error | Missed violations (of 603) |
|---|---|---|
| `driftwatch` | 0.16 | 0 |
| `-no-persist` (any violating step contradicts) | 0.22 | 0 |
| `-no-fresh` (no staleness or coverage checks) | 0.33 | 15 |
| `-no-scope` (system-wide sum) | 0.53 | 0 |

Each ablation increases decisive error, with paired differences of -0.05 [-0.10, -0.01] (persistence), -0.16 [-0.19, -0.14] (freshness and coverage) and -0.36 [-0.42, -0.32] (scope) in favour of the full method. The ablations share DriftWatch's interpretations, so they isolate the evaluation step. Removing the scope check hurts most, because wrong-environment load is then read as if it were production load.

### 7.3 Provider cost and privacy bookkeeping (Claim C, partial)

Interpretation is a one-off cost: DriftWatch used 72 model calls (about 82,000 tokens) for 67 assumptions, `llm-promql` 67 calls (about 35,000 tokens) and the Su et al. reproduction 67 calls (about 139,000 tokens); the evaluation of every case afterwards is local and free. [RESULT: prompt-content audit, verdict flip rate, detection latency]

### 7.4 Failure analysis (RQ3) and an exploratory fix

DriftWatch's translation step declined (`checkable=false`) on 41 of the 67 test items and produced no invalid specification. Those 41 items account for 789 of the 1,266 scorable cases and explain the low coverage and the high unwarranted abstention. The breakdown is in the table below.

| Cause | Items | Notes |
|---|---|---|
| First-reply refusal despite an operator reading | 37 | The model called the ADR wording qualitative. A single-reader look suggests that 13 to 16 of these are design or internal-component statements for which refusing is understandable, which is a weakness of item selection (Section 5.8). [RESULT: author coding of all 37] |
| Misleading repair message (errors family) | 4 | The model first used the histogram base name with an error-ratio aggregation, the validator rejected it, and the repair message listed only the quantile aggregation, after which the model concluded that no error metric exists. The metric catalogue itself was correct. |

All 63 wrong decisive answers by DriftWatch come from the 21 specifications that chose a 300 s rate window and from a single scenario, `lt-s4` (a latency violation during a telemetry outage): the long window stretches a short visible violation until it looks persistent, whereas the 60 s windows returned the correct UNCERTAIN. On the 26 items that were translated, DriftWatch has decisive error 0.16 at coverage 0.81, `llm-promql` 0.33 at 0.90 and `template` 0.00 at 0.67 (post-hoc, and dependent on which items were translated).

Because these failures were found after the test results were seen, we declared one exploratory `translate-v4` stage (protocol v18): the operator's reading takes precedence over vague ADR wording, the repair message lists metrics that suit the requested aggregation, and the request counter is named explicitly. It is tuned on the 6 development items only, frozen by commit, and run once on the test items, and it is always reported as post-hoc and never in place of the primary result. [RESULT: translate-v4 on the test items]

## 8. Discussion

*Written on the primary stage only. Statements about the other stages are marked pending.*

**A trade-off, not a win.** On the primary condition DriftWatch is wrong far less often than the alert-rule baseline when it gives a decisive answer (decisive error 0.16 against 0.33), but it gives a decisive answer on only 30 percent of the cases against 72 percent. By the decision rule we fixed in advance, this is a trade-off. The reader should not take the low error as an improvement over `llm-promql` without the coverage loss next to it. What the data do support is narrower: on the cases that DriftWatch translated, it kept a coverage of 0.81 with an error of 0.16, and the baseline's errors are concentrated in exactly the degraded-telemetry scenarios: `llm-promql` is wrong on all 152 decisive answers in the outage-with-violation scenario (s4) and on all 152 in the stale-telemetry scenario (s6), and right everywhere else, whereas DriftWatch never answers decisively in s6 and its only wrong answers are in s4 (Section 7.4).

**What abstention bought.** The ablations show where the evaluation step earns its keep. Without the scope check the decisive error rises from 0.16 to 0.53, because load in the staging environment is read as production load. Without the freshness and coverage checks it rises to 0.33 and 15 violations are missed because a withdrawn telemetry feed looks like a healthy system. Without the persistence rule it rises to 0.22. None of these checks needs a model: they are deterministic, they are visible in the reason code, and they hold regardless of which model produced the specification. This supports Claim B for the evaluation step. [RESULT: Claim B comparison with `llm-direct`, pending]

**The code-only judge.** The reproduction of Su et al. gives decisive answers on 46 percent of the cases and is wrong on 67 percent of those, so it is not a useful monitor for these assumptions. This is the expected consequence of the task and not a criticism of their study: their judge sees code snippets, and the facts that decide a runtime assumption are not in the code. Our comparison also has declared deviations (the model, local embeddings, and the Sock Shop source at the deployed tags), so we present it as supporting Claim A for this task and not as a re-evaluation of their results.

**A deterministic template is enough when the bound is stated cleanly.** As the protocol predicted, the template reads a canonical bound correctly and, sharing the same evaluator, is nearly perfect. Practitioners should therefore not pay for an LLM when operators can state the limit in a fixed form. The remaining value of the model lies in messy wording and in refusing to guess when no limit is given. [RESULT: `context_varied` and `context_no_bound`, pending]

**The bottleneck is the translation step.** DriftWatch declined 41 of 67 items, and no invalid specification was produced. In 37 of them the model refused on its first reply although the operator context supplied a measurable reading, and in 4 the repair message steered the model away from the metric it needed. Part of the first group is a weakness of the benchmark and not of the method: a single-reader look suggests that about 13 to 16 of these ADR sentences are design or internal-component statements that cannot be read as a request rate, response time or error ratio, and the low agreement of the author's audit with the selection models (precision 0.33) points the same way. We kept these items in the primary result because the selection rules were fixed before any run. The exploratory `translate-v4` stage tests whether the translation failures can be reduced by generic prompt changes, and it is reported separately for that reason.

**Window choice is a finding.** All wrong decisive answers by DriftWatch arise from specifications that chose a 300 s rate window in a single scenario (a latency violation during a telemetry outage). A long window smooths a short visible violation into a sustained one, so the persistence rule is satisfied by the smoothing and not by the system. A shorter window gave the correct UNCERTAIN. The lesson for tools of this kind is that the window is part of the claim and should be validated or fixed by policy, not left to the model.

**Metric choice and scope matter for correctness.** The Sock Shop front-end returns HTTP 200 with an error body when the catalogue fails, so an error-ratio check on the front-end would have missed the outage. Correct monitoring needed the right service, not only the right threshold.

**Implications for ADR tooling.** An ADR assumption is not checkable until someone says which metric, scope and limit it means. The tool should therefore propose a specification that a human approves (as the product does), run it deterministically, and say UNCERTAIN with a reason when the evidence is stale, missing or about the wrong scope. We did not evaluate the human step.

## 9. Conclusion

We studied whether the runtime assumptions behind architectural decisions can be checked against telemetry, and we built an execution-grounded benchmark that needs no human labels for the outcome. On the primary stage, an abstaining, scope-aware evaluator reduces wrong decisive verdicts compared with an LLM-generated alert rule and a code-only judge, at a clear cost in coverage that arises mostly from the translation step. The evaluation steps (scope, freshness and persistence) each contribute measurably. A deterministic template matches the reference when the bound is stated cleanly, so the contribution of the language model lies in interpretation of messy wording and in abstention. [RESULT: the remaining stages and the exploratory `translate-v4` result] We release the protocol with its amendment log, the corpus manifest, scenarios, recordings and scripts so that the comparison can be repeated and extended to more systems and more kinds of assumptions.

## References to verify

All in-text keys are placeholders. Bibliographic details below were checked against arXiv/publisher/proceedings pages on 2026-11-18 (abstract level only). Remaining [VERIFY] tags concern claims in the text, see Review notes.

- [REF:su2026] VERIFIED (title variant). R. Su, A. Bakhtin, N. Ahmad, M. Esposito, V. Lenarduzzi, D. Taibi, "Evaluating Large Language Models for Detecting Architectural Decision Violations," arXiv:2602.07609 (https://arxiv.org/abs/2602.07609). The ICSA 2026 program lists it as "...Architectural Design Rules Violations" (Distinguished Paper Award); the DOI 10.1109/ICSA66085.2026.00007 was not re-checked. The figures quoted in Section 1 are from the strategy doc, verified against the full text on 2026-11-17.
- [REF:gilda2026] VERIFIED. S. Gilda, S. Gilda, "AI-Assisted Engineering Should Track the Epistemic Status and Temporal Validity of Architectural Decisions," arXiv:2601.21116 (preprint, Jan 2026), https://arxiv.org/abs/2601.21116. Position paper on separating unverified assumptions from validated claims and flagging stale evidence.
- [REF:roeller2006] Roeller, Lago, van Vliet, JSS 79(4), 2006. DOI 10.1016/j.jss.2005.10.017.
- [REF:lago2005] Lago and van Vliet, ICSE 2005. DOI 10.1109/ICSE.2005.1553563.
- [REF:yang2016survey] Yang, Liang, Avgeriou, JSS 113, 2016. DOI 10.1016/j.jss.2015.12.016.
- [REF:yang2017aadf] Yang et al., JSS 134, 2017. DOI 10.1016/j.jss.2017.09.007.
- [REF:yang2018aam] Yang, Liang, Avgeriou, Sci. Comput. Program. 168, 2018. DOI 10.1016/j.scico.2018.08.002.
- [REF:yang2018mapping] Yang, Liang, Avgeriou, IST 94, 2018. DOI 10.1016/j.infsof.2017.10.003.
- [REF:yang2021sca] Yang, Liang, Fu, Li, EASE 2021. DOI 10.1145/3463274.3463333.
- [REF:yang2023miner] VERIFIED. C. Yang, Z. Ma, P. Liang, X. Liu, "Automatic Identification and Extraction of Assumptions on GitHub" (Assumption Miner), DMSVIVA 2023. DOI 10.18293/DMSVIVA2023-071; arXiv:2303.06822. NOTE: the draft lists authors as "Yang, Ma, Liang, Li"; arXiv gives Xiaohua Liu as fourth author.
- [REF:assueval] PARTLY VERIFIED. C. Yang, P. Liang, Z. Ma, "An Exploratory Study on Automatic Identification of Assumptions in the Development of Deep Learning Frameworks" (introduces AssuEval), Sci. Comput. Program., 2024/2025; arXiv:2401.03653. Volume/DOI 10.1016/j.scico.2024.103218 not re-checked. The task brief says "Yang et al. assumption works, AssuEval": confirm the intended set.
- [REF:adrminer] Miccio, Tommasel, Diaz-Pace, ECSA 2026, LNCS 16828. DOI 10.1007/978-3-032-39236-7_13. Counts and record versions are unreconciled in the matrix.
- [REF:draft2025] Dhar et al., DRAFT-ing, arXiv:2504.08207 (check publication status).
- [REF:schellander2026] VERIFIED. R. Schellander, "Architectural Decision Enforcement: From Architectural Decisions to Automated Conformance Checks," MSE master/diploma thesis, OST (Eastern Switzerland University of Applied Sciences), 2026. https://eprints.ost.ch/id/eprint/1381/ (the record redirects to orix.ost.ch, which returned 404 on 2026-11-18; the eprints URL itself resolved via search). Introduces a tool-agnostic DSL for rule files kept alongside ADRs, plus a plugin-based execution model for automated conformance checks.
- [REF:fever] VERIFIED. J. Thorne, A. Vlachos, C. Christodoulopoulos, A. Mittal, "FEVER: a Large-scale Dataset for Fact Extraction and VERification," NAACL-HLT 2018, pp. 809-819. DOI 10.18653/v1/N18-1074. https://aclanthology.org/N18-1074/.
- [REF:sokolsky2016] VERIFIED. O. Sokolsky, T. Zhang, I. Lee, M. McDougall, "Monitoring Assumptions in Assume-Guarantee Contracts," PrePost 2016, EPTCS 208, pp. 46-53. DOI 10.4204/EPTCS.208.4; arXiv:1606.00505, https://arxiv.org/abs/1606.00505. Builds runtime monitors that check whether a component's environment assumptions hold after deployment.
- [REF:marmsoler2019] VERIFIED (relevance flagged). D. Marmsoler, A. Petrovska, "Detecting Architectural Erosion using Runtime Verification," ICE 2019, EPTCS 304, pp. 97-114. DOI 10.4204/EPTCS.304.7; arXiv:1909.05973, https://arxiv.org/abs/1909.05973. Uses runtime verification to detect violations of architectural design decisions, via monitors generated from formal constraints (Eclipse/EMF).
- [REF:reassure] VERIFIED. K. Welsh, P. Sawyer, N. Bencomo, "Towards Requirements Aware Systems: Run-time Resolution of Design-time Assumptions," ASE 2011, pp. 560-563. DOI 10.1109/ASE.2011.6100125. https://www.cs.kent.ac.uk/pubs/2011/3228. REAssuRE makes design-time assumptions explicit so they can be checked at run time, with adaptation when one fails.
- [REF:nl2spec] VERIFIED. M. Cosler, C. Hahn, D. Mendoza, F. Schmitt, C. Trippel, "nl2spec: Interactively Translating Unstructured Natural Language to Temporal Logics with Large Language Models," CAV 2023, LNCS 13965, pp. 383-396. https://finkbeiner.groups.cispa.de/publications/CHMST23.html. LLM-based framework mapping subformulas to NL fragments so users can repair ambiguous translations to LTL. (DOI not retrieved.)
- [REF:cohenpeled] CORRECTED / partly verified. I. Cohen, D. Peled, "End-to-End AI Generated Runtime Verification from Natural Language Specification," AISoLA, Springer LNCS. Bar-Ilan record gives DOI 10.1007/978-3-031-73741-1_23, LNCS 14129 pp. 362-384; sources conflict on year (AISoLA 2023 event vs 2024/2025 publication), so confirm on the Springer page before final. https://cris.iucc.ac.il/en/publications/end-to-end-ai-generated-runtime-verification-from-natural-languag/. Two-stage LLM pipeline: NL to past-time LTL, then staged prompts to generate a monitor.
- [REF:promcopilot] VERIFIED. C. Zhang, B. Zhang, D. Yang, X. Peng, M. Chen, S. Xie, G. Chen, W. Bi, W. Li, "PromCopilot: Simplifying Prometheus Metric Querying in Cloud Native Online Service Systems via Large Language Models," arXiv:2503.03114 (v3, Mar 2026; related DOI 10.1145/3797910; no venue named on arXiv). https://arxiv.org/abs/2503.03114. Knowledge-graph-assisted LLM turning plain-language questions into PromQL (69.1% accuracy with GPT-4 on a 280-question benchmark).
- [REF:vltlbench] VERIFIED (preprint). W. H. English, C. Walker, D. Simon, S. K. Jha, R. Ewetz, "Verifiable Natural Language to Linear Temporal Logic Translation: A Benchmark Dataset and Evaluation Suite," arXiv:2507.00877 (v2, Dec 2025), https://arxiv.org/abs/2507.00877. Benchmark of NL specs paired with LTL across four state spaces, with sample traces to validate formulas.
- [REF:tsver] VERIFIED. M. Strong, A. Vlachos, "TSVer: A Benchmark for Fact Verification Against Time-Series Evidence," EMNLP 2025 (main), pp. 29906-29926. DOI 10.18653/v1/2025.emnlp-main.1519; arXiv:2511.01101, https://arxiv.org/abs/2511.01101. Dataset of ~300 real-world claims linked to time series with verdicts and justifications.
- [REF:deangelis2026] De Angelis et al., ICSME 2026, arXiv:2607.03135, https://arxiv.org/abs/2607.03135 [VERIFY: authors, title, venue].
- [REF:alertguardian] Yu et al., AlertGuardian, arXiv:2601.14912, https://arxiv.org/abs/2601.14912 [VERIFY: full author list, title, venue].
- [REF:gopal2026] Gopal and Krishnan, arXiv:2607.13548, https://arxiv.org/abs/2607.13548 [VERIFY: title, claims].
- [REF:dussert2026] Dussert, arXiv:2605.24737, https://arxiv.org/abs/2605.24737 [VERIFY: title, figures].
- [REF:srellama] SRE-Llama, arXiv:2511.08282, https://arxiv.org/abs/2511.08282 [VERIFY: authors, title, claims].

### Review notes

- Resolved 2026-11-18: Marmsoler and Petrovska, VLTL-Bench, Su et al. counts and Cohen and Peled wording in the main text. Su et al.: arXiv shows no venue; ICSA 2026 attribution rests on the conference program (title differs).
- Yang et al. DMSVIVA 2023: fourth author is Xiaohua Liu, not "Li".
