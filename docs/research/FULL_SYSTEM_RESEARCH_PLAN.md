# DriftWatch: full-system research and publication plan

**Planning date:** 3 November 2026 (Asia/Calcutta).  
**State:** Prospective study design. No new dataset, experiment, result, novelty claim, or publication acceptance is established by this document.  
**Scope decision:** The user's current instruction requires the complete pitched product, including all six analysis stages, scheduled monitoring, storage, external-model integration, recommendations, and the web application. Runtime telemetry extends that product so operational assumptions can be assessed. Research evaluates a bounded contribution within the complete product.

**Resource assumptions confirmed in this session:** One developer working full-time; approximately one month of coding-assistant subscription remains; the college deadline is months away but has no confirmed calendar date; no deployed application or organic traffic is available. Plan a four-week complete-prototype build followed by further months for expanded evaluation, external review, manuscript preparation, and submission. This is a planning target, not an assurance that all release gates fit four weeks. An assistant subscription does not supply the deployed product's external model API budget; API access/cost is a separate dependency.

## 1. Relationship to the existing work

### Mandatory publication requirement: RP-01

**Research starts now and is a required workstream throughout implementation. The final project requires at least one peer-reviewed DriftWatch paper to be published through a credible open-access route.** A functioning application, a demo, a manuscript, a preprint or a submission alone does not satisfy RP-01. Record submission, acceptance and publication separately; keep RP-01 open until the publication record is available.

This requirement expresses the user's required outcome. Review decisions and dates remain external, so acceptance cannot be guaranteed by this plan. Rejection, an unsupported hypothesis or overlap with prior work requires revising the contribution/study and pursuing an appropriate legitimate venue; it does not make research optional or remove RP-01. Preserve honest results and do not manufacture novelty or choose a venue merely for guaranteed acceptance.

The build month must produce research assets as well as application features. Full confirmatory evaluation follows protocol freeze and sufficient reference data; literature verification, task definition, pilot design, baseline implementation, provenance and manuscript methods begin immediately.

The existing [research specification](../archive/2026-11-03/research/RESEARCH_SPECIFICATION.md), [experiment plan](../archive/2026-11-03/research/EXPERIMENT_PLAN.md), and [repository pilot](PILOT_EXECUTION_PLAN.md) describe a repository-evidence study. Their recorded M0 decisions and any collected metadata remain historical records. This document adds a prospective full-product research track; it does not relabel earlier work as a runtime study, retrospectively change sampling decisions, or count software tests as research results. Current implementation evidence belongs in [PROJECT_STATUS.md](../../PROJECT_STATUS.md).

The earlier repository pilot can answer whether explicit ADR assumptions and later repository evidence are available. Runtime measurement requires a separate deployment, instrumentation, environment mapping, and collection protocol. A publicly accessible repository does not provide access to its production traffic.

Product development and research proceed together. Feasibility findings inform which assumptions, instrumentation, baseline outputs and evidence contracts the product must support. A failed research hypothesis changes the paper's claim or study design; both full-product delivery and RP-01 remain required. A complete dashboard does not establish a scientific contribution.

### Required research deliverables during the first four weeks

1. **Week 1:** verify the closest work, record a bounded candidate contribution and RQs, draft the unit/label definitions and protocol, and begin the paper's problem/related-work sections. Identify data access and independent-review needs. Do not postpone the contribution check until the software is built.
2. **Week 2:** define the controlled pilot, reference interpretations, normal/violation/missing-data scenarios, provenance fields and fair baseline specifications. Start permissible project-owned pilot measurements once the testbed works; keep development/pilot data separate from later test data.
3. **Week 3:** implement the strong deterministic baseline and experiment runner alongside the proposed method. Run exploratory pilot comparisons, record semantic errors/costs and refine the protocol. Preserve reviewer independence where actual external help is available.
4. **Week 4:** produce an honest pilot report, methods/system manuscript draft, reproducibility manifest and concrete full-evaluation plan. Freeze the prospective evaluation protocol if pilot feasibility supports it; otherwise record and resolve the remaining research blockers before confirmatory testing. Product release does not close RP-01.

These tasks consume the existing solo capacity budget. Research is not extra work deferred until the subscription ends. The later 8–10-week estimate covers expansion, frozen experiments, analysis and manuscript completion, building on this first-month work.

## 2. Candidate contribution and its boundaries

**Working paper title:** *DriftWatch: Assessing Architectural Assumptions with Time- and Scope-Aware Repository and Runtime Evidence*.

**Candidate research question:** For explicit, operationalizable ADR assumptions, how does DriftWatch compare with a competent deterministic monitoring/evidence pipeline on justified assessment error, useful coverage, and setup effort, and which components explain any measured difference? The comparison must give the strong baseline the same source identity, temporal metadata, measurement semantics, and missing-data protections. Removing these protections is a separate mechanism ablation, not the only evidence of improvement.

The proposed contribution is a reproducible method and evaluation for binding a frozen ADR assumption to repository evidence and/or an approved runtime measurement specification, retaining the scope and provenance of each observation, and abstaining when the available evidence does not support a decisive assessment. Whether that combination is sufficiently distinct remains to be established by close comparison and experimental results.

Three possible contributions, in priority order:

1. A tested assessment method whose outputs can be reconstructed from the original assumption, measurement interpretation, eligible evidence, and aggregation rule.
2. A shareable benchmark containing independently reviewed assumption interpretations, evidence snapshots, runtime scenarios, ambiguity cases, and missing-data cases.
3. An empirical account of which assumptions are monitorable, where semantic translation fails, and whether assisted setup reduces correction effort relative to manual monitoring.

Do not claim novelty for RAG, vector search, LLM explanations, threshold alerts, provenance links, supported/contradicted/uncertain labels, assumption mining, temporal validity, or architecture monitoring individually. Do not claim that the system is the first of its kind, that it proves architectural correctness, or that an invalidated assumption necessarily makes its associated decision wrong. No design can guarantee the absence of defects or publication acceptance.

## 3. Closest work and the comparison still required

The following records were checked on 3 November 2026. Source depth is explicit; an abstract or repository description is insufficient to establish an algorithmic gap. This is a targeted update, not an exhaustive systematic review.

- **Sokolsky et al., 2016, *Monitoring Assumptions in Assume-Guarantee Contracts*.** The primary abstract and proceedings metadata describe post-deployment assumption monitoring and verification that instrumentation-based alarms correspond to environment-assumption violations. This is direct prior art against claiming that faithful assumption-to-monitor translation is new. DriftWatch must explain how natural-language ADR interpretation, heterogeneous repository evidence, deployment identity, and empirical uncertainty handling differ from formal contract monitoring. Full-method comparison remains required. [Primary record](https://arxiv.org/abs/1606.00505).
- **Marmsoler and Petrovska, 2019, *Detecting Architectural Erosion using Runtime Verification*.** The primary abstract describes translating formal architectural constraints into runtime monitors, with implementation and two case studies. Runtime architecture checking is established. Compare assumption validity versus constraint conformance and the exact monitoring semantics; do not imply existing monitors lack formal rigor. [Primary record](https://arxiv.org/abs/1909.05973).
- **Yang et al., 2023, *Automatic Identification and Extraction of Assumptions on GitHub*.** Assumption Miner already retrieves and identifies assumptions from GitHub development artifacts. Extraction and repository integration are enabling capabilities, not DriftWatch's central novelty. The abstract and publication metadata were inspected; consult the full method for extraction and temporal organization details. [Primary record](https://arxiv.org/abs/2303.06822).
- **Yang et al., *An Exploratory Study on Automatic Identification of Assumptions in the Development of Deep Learning Frameworks*.** AssuEval evaluates assumption identification in TensorFlow/Keras artifacts. Its task is a relevant extraction baseline and dataset precedent, not directly an ADR/runtime assessment benchmark. The current arXiv record reports a 2024 accepted preprint; reconcile the final publisher year before the bibliography is frozen. No performance number from this paper is a DriftWatch result. [Primary record](https://arxiv.org/abs/2401.03653).
- **Su et al., 2026, *Evaluating Large Language Models for Detecting Architectural Decision Violations*.** The primary abstract and HTML methods/results sections were inspected. The work assesses code compliance with ADR decisions and includes an insufficient-code category; DriftWatch cannot claim novelty merely for using an LLM or abstaining. Compare the target claim, available context, interpretation of insufficient evidence, expert reference labels, and deployment evidence. Its reported results are author results, not independently replicated here. [Full text](https://arxiv.org/html/2602.07609v1).
- **Gilda and Gilda, 2026, *AI-Assisted Engineering Should Track the Epistemic Status and Temporal Validity of Architectural Decisions*.** This position paper explicitly covers temporal validity, conservative assurance aggregation, and evidence decay, with an author-reported internal audit. Primary abstract and HTML text were inspected. A novelty argument must distinguish DriftWatch's executable scope/measurement checks and independent comparative evaluation; temporal accountability and conservative aggregation are already proposed. [Full text](https://arxiv.org/html/2601.21116v1).
- **Schellander, 2026, *Architectural Decision Enforcement: From Architectural Decisions to Automated Conformance Checks*.** The university search record identifies a diploma thesis connecting ADRs to automated checks. The direct page redirects to an inaccessible host in this session, so only the indexed university record was verified; the full thesis remains an explicit close-work gap. Do not classify it as a journal article or assert that it excludes runtime evidence without reading it. [University record](https://eprints.ost.ch/id/eprint/1381/).

The existing [primary-source comparison](../archive/2026-11-03/research/DRIFTWATCH_PRIMARY_SOURCE_COMPARISON_2026-10-18.md) also identifies ADRMiner, Sentinel, ARC, PACMI, and architectural-test generation. Those entries remain comparison leads; this update does not independently validate every earlier summary. Include architecture fitness functions, runtime verification under partial observation, natural-language specification translation, temporal claim verification, and monitoring-query generation in the next search round.

**Novelty decision procedure:** Keep exact search strings, dates, inclusion/exclusion reasons, paper versions, and artifact access outcomes. The solo developer performs the initial comparison; recruit a supervisor, peer, or other qualified independent reviewer before claiming independent confirmation. Record each candidate claim alongside the prior work that challenges it. Compare task unit, inputs, source/time policy, semantic binding, abstention, human involvement, released artifacts, and evaluated outcomes. Chase references and citations around the closest papers. A documented search boundary supports a bounded claim; it cannot establish universal uniqueness. If overlap remains substantial, use a replication/extension or empirical benchmark contribution rather than adding decorative features to manufacture novelty.

## 4. Operational definitions before implementation

The primary unit is **one assumption version, one declared scope, and one assessment window**. Repeated windows from the same assumption or application are correlated observations.

An assumption record contains the verbatim ADR passage, ADR revision, decision/record time and its basis, explicit versus inferred status, and any later human-approved interpretation. Do not replace an old assumption with a later ADR edit. Version the interpretation when scope or measurement meaning changes.

A monitoring specification contains: target service and environment; deployment/release mapping where relevant; metric name and semantic definition; unit; route/population filters; aggregation/window; threshold/comparator; persistence rule; minimum observation support; freshness/coverage requirements; and reviewer/version. An assumption that says only "peak traffic" is ambiguous until peak and measurement resolution are defined. Do not silently equate a five-minute average with an instantaneous peak, requests with unique users, or an application-wide total with one replica's counter.

An evidence record contains source identity, immutable revision or query result snapshot, event/observation time, time first available to DriftWatch, collection time, environment/deployment labels, query and instrumentation version, evidence span/result, processing outcome, and content fingerprint. Git commit time is not deployment time; a production observation is not evidence for staging. Preserve uncertainty when the deployment-to-commit mapping is unavailable.

Keep the existing evidence-pair labels `SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, and `INSUFFICIENT`, and assumption statuses `SUPPORTED`, `CONTRADICTED`, and `UNCERTAIN`. Add reason codes and scope metadata instead of redefining prior labels silently. `SUPPORTED` means supported for the specified claim and observed window, not proven forever. `UNCERTAIN` must distinguish unavailable telemetry, stale evidence, insufficient samples, ambiguous mapping, incompatible evidence, retrieval failure, and unresolved interpretation.

Aggregation follows the logical form of the approved claim. A universal bound can be contradicted by a valid counterexample; an estimated quantile or proportion needs its specified measurement and uncertainty policy. A repository statement about intended scale cannot overrule a valid runtime counterexample to the same operational assumption. Conversely, evidence about different versions, environments, or windows must not be merged into a spurious conflict. Freeze and test these semantics before scoring.

## 5. Research questions and planned comparisons

**RQ1 — Feasibility and interpretation:** Which explicit ADR assumptions can independent reviewers operationalize using available repository evidence and telemetry without adding unsupported meaning? Report the screening funnel, rejection/ambiguity reasons, and reviewer agreement.

**RQ2 — Assessment reliability (primary):** On held-out assumption-window cases containing missing, stale, conflicting, and incorrectly scoped evidence, how does the full method compare with a competent deterministic rule/template pipeline on erroneous decisive assessments and useful coverage? Both receive equivalent evidence and enforce appropriate scope/time/missing-data checks. A superiority claim requires error reduction and retained coverage; indiscriminate abstention is not success. Compare the full method with an unchecked-fusion ablation separately to explain mechanism effects, without treating that weaker comparator as state of the art.

**RQ3 — Incremental evidence value:** For assumptions with justified access to both sources, what changes when repository or runtime evidence is removed? Report source eligibility and category-specific results. An improvement on a traffic-only task from adding traffic data is expected information access, not evidence of a novel inference algorithm.

**RQ4 — Setup effort and semantic fidelity:** Does the proposed assistance reduce the active time needed to produce a correct monitoring specification relative to developer-written rules, and what correction burden or semantic errors remain?

**RQ5 — Operational usefulness and cost (secondary):** What are detection delay, false alerts, notification duplication, processing latency, telemetry overhead, and model/API cost? Assess recommendation grounding and usefulness separately from detection accuracy.

RQ2 is the default primary confirmatory question. Pilot findings may require a narrower primary question, but that amendment must be versioned before held-out evaluation. RQ4 is exploratory unless an adequately designed participant study is feasible. No hypothesis is assumed true.

### Illustrative counterexample fixture to implement

This fixture is a proposed test, not a measured result. An ADR assumption is explicitly interpreted as "the production orders service's five-minute mean received request rate remains at most 100 requests/second." The threshold, service, environment, aggregation, and persistence are frozen in the approved specification.

- In window A, production has fresh complete evidence at 80 requests/second while staging has 180. Correct scoped status is supported for production; the staging counterexample does not apply.
- In window B, production telemetry is absent and its last 80 requests/second observation is stale. Correct status is unknown, even though code still shows one database instance and staging remains busy.
- In window C, production has fresh complete observations at 150 requests/second for the declared persistence duration. Correct status is contradicted for that window, even though the repository configuration has not changed.

Naive pooling can mistakenly use staging evidence or stale observations. The proposed method should reject those uses. A correctly configured manual monitor may achieve the same result; measuring whether automated setup preserves this behavior and what review effort it requires is part of the study. Extend the fixture with deployment changes and conflicting sources only after these semantics are independently checked.

## 6. Studies, data sources, and stage gates

### Study A: repository feasibility and reference interpretations

Preserve the existing repository pilot's approximately 40 ADR / approximately 10 repository sampling plan, explicit-assumption policy, independent annotation process, one-expansion condition, and practical proceed criteria if executing that protocol. Record any amendment prospectively. Its thresholds are feasibility checks, not evaluation sample-size or statistical-power justifications.

Screen operationalizability in a separately versioned extension: repository-checkable, runtime-checkable, both, external/organizational evidence needed, or insufficiently specified. Annotators record the source passages and missing context. Do not discard difficult ADRs from the screening denominator because the final prototype cannot handle them.

### Study B: controlled runtime feasibility

Start the four-week build with **one locally deployed testbed and a small set of explicit assumptions**. During the subsequent evaluation period, expand toward a pilot planning target of **12–20 explicit operational assumptions across at least three instrumented applications** where resources permit. These are feasibility targets, not a promised dataset or sufficient final sample. Include assumptions from existing ADRs when available; label researcher-authored testbed ADRs separately and explain their construction. Do not retrofit a convenient ADR onto an application and present it as naturally occurring documentation.

Select candidate assumption families such as request-rate bounds, request/payload-size bounds, and workload composition. Add another family only when measurement semantics are well defined. Do not conflate an SLO or design requirement with an assumption; record the rationale that makes the claim an assumption behind a decision.

Minimum scenario coverage for each applicable family:

1. Valid observations and ordinary fluctuations.
2. A sustained known violation and recovery.
3. A brief excursion below the declared alert-persistence duration.
4. Missing, delayed, stale, or partial telemetry.
5. Wrong service, replica aggregation, environment, deployment, unit, or metric binding.
6. An ADR/specification revision and a deployment transition.
7. Relevant and irrelevant repository changes; a deployment-oriented assumption with insufficient code evidence.
8. Conflicting or temporally incompatible source claims, with correct interpretation specified independently.

Generated traffic produces real measurements of the testbed under a synthetic workload. Call it controlled workload evaluation, not organic production traffic. A metric replay is a historical replay experiment, not live monitoring. Do not load-test unrelated third-party deployments.

**Runtime feasibility exit:** Independent reviewers can define reproducible reference interpretations; telemetry can expose required measurements and failures; scenario changes have a ground truth independent of DriftWatch; and at least three distinct families or a justified narrower research scope are feasible. If those conditions fail, revise the operational scope while keeping unsupported assumptions visible as unknown in the product.

### Study C: frozen comparative evaluation

Freeze method versions, prompts, schemas, evidence availability, primary metrics, hypotheses, source partitions, and scenario specifications after the pilots. Determine final application/assumption counts and repeats using pilot variance, clustering, the smallest practically relevant effect, annotation effort, and available compute. Record the calculation or simulation and its assumptions. If the available sample cannot support inferential claims, present a bounded case study with intervals and descriptive results.

Use application/repository-level holdout where possible. Keep assumption versions, forks, copied ADRs, scenario descendants, and closely related deployments in the same partition. Do not tune prompts, confidence thresholds, metric bindings, persistence settings, or retrieval rules using test outcomes. Repeated workload seeds improve reproducibility but do not create independent applications.

### Study D: consenting deployment and developer review

An optional real-user pilot strengthens external validity. It requires an owner-authorized deployed application, minimal aggregated telemetry, recorded instrumentation coverage, and a fixed observation period chosen before analysis. Organic traffic is not necessary to run Studies A–C. If no real deployment exists, narrow the paper's external-validity claim instead of inventing production evidence.

For setup-effort comparison, use a counterbalanced crossover design with matched tasks, training, and separation of equivalent tasks to reduce learning effects. Measure active task time, completion correctness, reviewer corrections, and failures. Record participant experience and recruitment limitations. Follow applicable institutional human-participant requirements before recruitment; internal developer dogfooding alone is not a representative user study.

## 7. Baselines and ablations

Implement the smallest defensible baseline set first:

1. **Manual monitoring reference:** A developer-approved interpretation implemented with conventional metric queries and alert rules. It is a strong baseline for detection and setup effort. The reference interpretation must be independently reviewed, not assumed perfect because a human wrote it.
2. **Strong template/rule pipeline (primary comparator):** Explicit assumption parser, metric catalog matching, competent deterministic evidence rules, time/scope/availability validation, missing/stale-data handling, and the same provenance export. Give it the same reviewed bindings and metadata in the fixed-interpretation track; report unsupported cases honestly in the end-to-end track. This tests whether the additional complexity of LLM-assisted interpretation/retrieval is justified. Specify its supported semantics and implement/review it before test evaluation rather than deliberately weakening it.
3. **Direct LLM interpretation/assessment:** Same allowed inputs, model, token/context limits, and output schema, without retrieval/validation stages under test. Provider processing is configured under the project's data policy.
4. **Unchecked-fusion ablation:** Same frozen retrieved repository and telemetry evidence as DriftWatch, but without explicit eligibility/sufficiency checks. This diagnoses the contribution of those checks. It is deliberately weaker and cannot alone support a claim of superiority over competent conventional monitoring.
5. **Full DriftWatch:** Retrieval, approved semantic binding, scope/time validation, evidence assessment, deterministic aggregation, and explicit abstention.

Use two evaluation tracks. **Fixed interpretation track:** Every eligible method receives the same independently approved assumption interpretation and metric binding, isolating evidence assessment. **End-to-end track:** Each method proposes its own interpretation; report before-review and after-review accuracy and the human effort spent. Calling the fixed interpretation track fully automatic would be misleading.

Planned ablations remove runtime evidence, repository evidence, time filtering, deployment/scope checks, or sufficiency handling one at a time. Use a fixed eligible evidence pool for mechanism ablations and separately measure end-to-end retrieval. An oracle evidence or interpretation condition is a diagnostic upper bound, not a deployable competitor. If a prior system cannot be run, state the reproducibility limitation and compare methods conceptually; do not invent a reproduced baseline.

The production LLM interface remains part of the pitched system even if the simpler baseline performs best. In that outcome, position model assistance where measured useful and report the negative result honestly.

## 8. Independent reference labels and leakage prevention

The solo developer may create provisional labels while implementing, clearly marked as developer labels. Before claiming independent human reference labels or agreement, recruit at least one qualified reviewer so two people independently label source assumption meaning, measurement fidelity, evidence eligibility/relation, and assumption-window status before seeing system predictions. Preserve initial labels, rationale, disagreement, and adjudication. An adjudicator can resolve disagreements; unresolved cases remain labeled ambiguous and their frequency is reported. Report raw agreement and a justified chance-corrected statistic with class prevalence and intervals. An LLM labeling the outputs of the same pipeline is not independent human ground truth. If no reviewer can be recruited, report a controlled case study using reproducible developer-authored executable specifications and explicit unreviewed-label limitations; do not claim an independent audit, inter-annotator reliability or a validated human benchmark. Arrange external review later where feasible and record whether it occurred.

Keep two reference fields separate: `scenario_truth`, derived from independent experiment observations, and `warranted_status`, the conclusion justified by the evidence a method was permitted to observe at assessment time T. For example, an actual traffic violation with unavailable telemetry can have `scenario_truth=VIOLATION` and `warranted_status=UNCERTAIN`. Primary assessment-error/coverage metrics use warranted status; missed-episode/detection metrics use scenario truth. Reviewers deriving warranted status see the declared evidence package, not hidden future scenario outcomes. Source-removal ablations may change warranted status; recalculate their reference from their allowed evidence and also report lost detection coverage against scenario truth. A weaker information set must not be scored as if it had access to withheld observations.

For controlled experiments, archive scenario controller commands, actual received request counts/events, deployment manifests, metric exporter health, and independent audit measurements. The generated load rate is not automatically the received service rate. Derive reference onset from observed events under the approved semantics, not merely from the generator command or DriftWatch's own query output. Independently audit a sample of reference queries to avoid circular evaluation.

At assessment time T, expose only the assumption/specification version and evidence available by T. Preserve observation time and first-available time so delayed logs cannot leak future knowledge into a historical assessment. Repository evidence can postdate the decision but must not postdate the assessment cutoff. Current ADR text, postmortems, future deployments, and human labels are excluded unless genuinely available then.

Synthetic scenario ground truth answers controlled questions. It does not establish the prevalence of real invalidated assumptions. Public repository text may have appeared in model training; acknowledge that exposure cannot generally be excluded, and use prospective/private authorized or freshly authored testbed cases as a separately reported sensitivity set rather than claiming contamination-free public data.

## 9. Measurements and analysis

**Primary comparison:** Decisive error rate against `warranted_status`, with a coverage constraint at the frozen assumption-scope-window unit, comparing full DriftWatch with the strong deterministic rule/template pipeline. Both have equivalent evidence access and competent scope/time/missing-data handling. Before held-out evaluation, fix each method's operating policy, a minimum useful coverage floor, a maximum practically acceptable coverage loss relative to the baseline, and the smallest relevant error reduction. Choose these from pilot feasibility and intended developer use, not by optimizing test outcomes. Claim improvement only when error reduction is supported and the predeclared coverage requirement is also met. Otherwise report an error/coverage tradeoff or an inconclusive/negative result. Equal accuracy may motivate an effort or broader-coverage study, but does not establish those benefits without measurement. Define matching tolerance, evaluation cadence, and unresolved-reference handling before scoring. Include an always-uncertain and a majority-class reference to expose trivial solutions. The unchecked-fusion comparison is a secondary mechanism ablation.

**Required companion outcomes:** Three-class macro-F1; per-class precision/recall; confusion matrix; decisive coverage (decisive outputs divided by eligible cases); decisive error rate (incorrect decisive outputs divided by decisive outputs); and error-versus-coverage curves where a legitimate configurable score exists. A decisive answer on a reference-uncertain case is an error. Report zero decisive outputs as undefined decisive error, never 0% error. Do not convert raw LLM self-confidence into calibrated probability. Any calibration uses a separate validation partition and is evaluated on held-out data.

**Other outcomes:** Semantic fidelity of proposed checks; unsupported added assumptions; correction time; retrieval recall/precision at the chosen budget; source-citation validity; false alerts per monitored application-hour; episode-level missed violations; detection delay; duplicate notifications; recovery behavior; CPU/memory and application latency overhead; total model tokens/API cost; and researcher/developer effort. For unobserved violations, delay is censored/missed, not a convenient finite value.

Predeclare episode boundaries and deduplication so repeated polling does not inflate true positives. Report alert delay as collection/ingestion, scheduled evaluation, processing, and notification components. Separate freshness failures from semantic classification errors.

Use paired comparisons on the same cases and confidence intervals that respect application/repository and assumption clustering, for example cluster bootstrap or a justified hierarchical analysis. With too few clusters for reliable intervals, report per-application effects and descriptive limitations. Do not treat thousands of correlated metric windows as thousands of independent experiments. Predeclare the primary comparison; mark other analyses secondary/exploratory and account for multiple testing where inferential claims are made.

A successful result need not mean the full system wins every metric. Equal detection performance with less setup effort, improved unknown-state handling at a measured coverage cost, or a carefully characterized failure mode can be useful findings. The reported contribution must match the result actually observed.

## 10. Recommendations and full-product evaluation

The product's recommendation engine should suggest review, missing instrumentation, additional evidence collection, or a draft ADR update with explicit supporting evidence. Evaluate unsupported factual claims, evidence-link validity, consistency with the status reason, and reviewer-rated actionability on a blinded sample. Keep suggestions separate from verified diagnoses; an alert does not prove a causal bottleneck or justify an automatic redesign.

The research paper need not experimentally compare every UI widget. The complete product still needs acceptance evidence for GitHub authorization, webhook/API ingestion, all promised input classes, incremental filtering, lexical/vector retrieval, LLM analysis and explanations, versioned aggregation, recommendations, scheduled scans, relational/vector storage, dashboard views, history, alerts, and runtime integration. Maintain a feature-to-acceptance-test matrix in the product plan and publish a reproducible demonstration of the complete path.

Operational failure tests, access control, retry/idempotency, connector revocation, deletion, retention, and tenant isolation are product release conditions. They are not proof of the research hypothesis and must not be reported as research accuracy.

## 11. Reproducibility package and manuscript

The release package should contain the frozen source commit; dependency lockfiles/container configuration; instrumented test applications; workload scripts and seeds; assumption/specification schemas and versions; source/telemetry snapshots or permitted derived records; annotation guidelines and initial/adjudicated labels; baseline implementations; prompts/model identifiers; runtime settings; analysis scripts; and an explicit mapping from paper figures to input files and commands. Record API/model availability and nondeterminism limitations. The developer first checks a clean-environment run; request an independent supervisor/peer reproduction during the evaluation period and record whether it actually occurred. Provide deterministic fixtures/replay for offline reproducibility, while clearly separating mocked-provider tests from live-model evaluation. External API charges must be recorded separately from coding-assistant subscription costs.

Use aggregate telemetry by default. Exclude credentials, request bodies, personal identifiers, and restricted repository content from published artifacts. Record source licenses and redistribution conditions. If some data cannot be shared, state why and provide permitted metadata and an independently runnable controlled dataset. A public URL alone is not evidence of redistribution rights.

Draft the problem, related work, formal task, system design, and protocol while implementing. Write results only after the frozen evaluation. The manuscript should distinguish natural ADRs, researcher-authored assumptions, synthetic workloads, telemetry replay, and any organic deployment observations. Include negative results, excluded cases, uncertain labels, model errors, and known validity threats.

Before submission, each claimed contribution must point to a comparison with prior work and a measured artifact/result. Include a claims ledger: claim, supporting experiment/file, statistical uncertainty, applicable scope, and limitation. No unsupported percentage, invented participant, fabricated traffic history, or acceptance guarantee belongs in the manuscript.

## 12. Submission strategy and dates checked

Submission is an intermediate milestone toward the required publication outcome RP-01. Continue through peer review, revisions, acceptance and publication; an initial rejection requires a documented revision and suitable subsequent venue. Review decisions and publication timing are external and cannot be promised. Budget for revision cycles and registration/publication costs after checking the selected venue's current policy and college requirements. A preprint can disseminate results but does not satisfy the peer-reviewed-publication requirement.

Preserve the project's earlier commitment to pursue a credible open-access route and investigate options without mandatory publication fees first. Venue-specific charges, institutional eligibility, deposit permissions and any waiver remain unverified. The [original gate report](../../data/pilot/metadata_discovery/2026-10-18/rights-data-handling-gate.md) remains a historical source/data record, not current proof that a particular publication arrangement is cleared.

**As of 3 November 2026:**

- ICSE 2027 Tool Demonstration and Data Showcase listed **23 October 2026** as its submission deadline; that call is already closed. Its requirements illustrate a future tool-paper route, but it is not a current deadline for this project. [Official call](https://conf.researchr.org/track/icse-2027/icse-2027-demonstrations).
- ICSA 2027 Research Papers listed **30 October 2026** for abstracts and **4 November 2026** for papers. It is not a realistic target for this unbuilt full-system study. [Official call](https://conf.researchr.org/track/icsa-2027/icsa-2027-papers).
- ICSA 2027 New and Emerging Ideas lists **16 December 2026** for abstracts and **20 December 2026** for papers, with a five-page limit including references. Consider it only as an optional separate early-results route if a defensible contribution and genuine feasibility evidence are ready. It cannot serve as a promise to complete and validate the full product by December. [Official call](https://conf.researchr.org/track/icsa-2027/icsa-2027-new-and-emerging-ideas).

Choose the main venue after the feasibility review and recheck its official call then. A later architecture/software-engineering research track fits a substantial comparative study; a tool track fits a complete useful system with a credible evaluation; an empirical journal may fit a broader completed study if its scope, cost, and review timing fit. Do not invent dates for unannounced cycles or confuse the software architecture conference with another conference sharing the ICSA acronym. Do not submit the same work simultaneously to venues that prohibit it.

## 13. Research checkpoints for the phased product plan

Use the [detailed phase guide](../planning/FULL_SYSTEM_DELIVERY_PLAN.md) and [gate log](../planning/PHASE_GATE_LOG.md) for execution: every implementation phase has a required research output. Formal research consolidation P7a can run after the P3b testbed/baseline gate; protocol freeze P7b also requires P4c's implemented-and-tested method gate; P7c then runs frozen comparisons. Final full-system submission P7d requires both evaluation P7c and product release P6b. This preserves parallel research without bypassing prerequisites. RP-01 closes only on actual P7e publication evidence.

**Implementation checkpoint — 3 November 2026:** the first local application wraps the existing `conservative-unanimous-v1` baseline with a versioned HTTP input, declared evidence availability and an upper knowledge-time bound. SQL records preserve submitted input, policy/result and failure state. Adversarial application tests reject future events/availability and broken references. These are engineering checks on synthetic fixtures, not independent reference labels, pilot observations, evidence of novelty or a comparative research result. The next research work is to verify the close-work gap and define pilot assumptions/reference interpretations/baseline outputs; first-party runtime measurement and formal experiments remain pending.

1. **Before large-scale collection:** Complete the close-work comparison, record the candidate claim, establish data access, assign independent reviewers, and freeze the small pilot protocol.
2. **After the first complete vertical slice:** Demonstrate an ADR, approved monitoring specification, actual testbed observations, sustained violation, missing-data state, and reproducible evidence export. This establishes engineering feasibility only.
3. **Before full experiments:** Finish pilots, resolve label semantics, choose sample size and primary comparison, freeze partitions/configuration, and record the prospective analysis plan.
4. **Once the relevant method/testbed and frozen protocol are ready:** Run the comparative study without waiting for unrelated UI polish; run the complete product acceptance matrix before product release. Do not alter the scientific test set to make a polished demo look successful.
5. **Before submission:** Reproduce key results independently, audit claims and source provenance, check current venue rules and college expectations, prepare the artifact, and complete manuscript review.
6. **After reviews:** Correct defects, answer criticisms, and extend analysis where justified; report new exploratory work transparently. Preserve the originally frozen results alongside amendments.
7. **Publication closure:** retain the accepted version, address publication requirements, and record the published paper's bibliographic identifier/URL before marking RP-01 complete. Product completion or submission alone never closes this requirement.

The next concrete research deliverable is a reviewed set of pilot assumptions with source spans, proposed measurement meanings, evidence requirements, and independent feasibility labels, accompanied by a close-work comparison that can survive a skeptical review.
