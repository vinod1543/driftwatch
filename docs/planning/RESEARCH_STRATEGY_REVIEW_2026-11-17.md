# DriftWatch: plan review and revised research strategy

**Date:** 17 November 2026. **Revision 2**, after the project lead answered the constraint questions.
**Status:** Proposed. Once accepted, it replaces the research-scope and sequencing parts of MASTER_PLAN.md and FULL_SYSTEM_RESEARCH_PLAN.md.

**Basis:**
- A full read of the existing plans, status, gate log and code.
- A fresh novelty search of about 34 queries.
- Venue deadlines, checked on 17 November 2026.

Items marked **[S]** come from search snippets only. Read the full text before citing them.

## 0. Constraints, as confirmed by the project lead

| Constraint | Consequence |
|---|---|
| **No second human annotator** | Ground truth **cannot** depend on human labels or inter-rater agreement. The primary evaluation must be **execution-grounded**: the truth comes from controlled fault/load scenarios. |
| **Months until college completion, but the coding assistant has about one month left** | Build everything in the next 4 weeks: the method, the testbed, the scenario runner and the analysis scripts. After that the student runs experiments and writes, with one-command scripts and no new engineering. |
| **Free tools only** | LLMs come from free API tiers (e.g. Gemini, Groq, OpenRouter free models), with a small local model in Ollama as fallback. Prometheus, k6, Docker and the testbed are all open source. |
| **Laptop: 16 GB RAM, i5-12450H, no GPU, 156 GB free** | A lightweight testbed (TeaStore or similar) runs alongside Prometheus. Local LLMs are limited to about 7–8B quantised models on CPU, which is slow, so use them as a fallback or reproducibility check, not the main runs. |
| **Must be publishable and novel; can build on the limitations of existing papers** | Anchor the paper on a limitation that published prior work *explicitly states*. |
| **Publication budget about ₹10,000** | Target legitimate peer-reviewed venues within budget (Section 5). Avoid pay-to-publish outlets. |

## 1. Where the project actually is

- **Infrastructure:** solid. FastAPI, durable Postgres jobs, scheduler, React shell; 110 tests pass.
- **Research method:** essentially none. There is a 67-line aggregation rule and a regex extractor that reads a format real ADRs do not use.
- **LLM, vector, telemetry, GitHub:** no code exists for any of them.
- **Research data:** zero. There are 5,531 ADR *paths* but no collected text and no labels.
- **Version control:** about a month of work is uncommitted.

## 2. Loopholes in the old plan

1. **Too big.** 32 requirements and 16 gates for one developer in about 60 feature hours.
2. **The research waited on product gates.** P7a required P3b, and protocol freeze required P4c.
3. **The primary RQ cancelled itself out.** The method and the "strong baseline" got the same reviewed bindings, so the expected difference was about zero.
4. **Circular ground truth.** The researcher would author the ADRs, the scenarios, the labels and the method.
5. **The plan depended on a second annotator who does not exist.**
6. **The default "no external LLM" policy blocked an LLM method.**
7. **Novelty claims already taken by prior work:**
   - ADR-validity tracking: Gilda & Gilda 2026.
   - LLM ADR-violation detection with an "insufficient" label: Su et al., ICSA 2026.
   - ADRs turned into checks: Schellander 2026 **[S]**.
   - Natural language to PromQL: PromCopilot.
   - Natural language to runtime monitors: Cohen & Peled; nl2spec; Sokolsky 2016.
   - Scoring translations by running them on traces: VLTL-Bench **[S]**.
   - Verification against time series with abstention: TSVer; FEVER NEI.
8. **Hundreds of KB of hedged process documents** that slowed progress.
9. **Unbudgeted publication costs.**

## 3. The paper: built on a stated limitation of prior work

### Anchor

Su et al. (arXiv:2602.07609 v1; ICSA 2026 Distinguished Paper) evaluate LLMs that check *code* against ADRs. This summary was verified against the full text on 17 November 2026.

**Their study:**
- The corpus is 980 ADRs from 109 repositories, yielding 1,317 decisions.
- One primary model (Marco-o1 7.6B) makes the judgements and three open models validate them.
- Evidence is the top-5 retrieved code snippets, and the labels are Compliant / Not Compliant / Cannot Infer from Code (CIA).
- Ground truth is three authors checking 305 sampled cases. They report no human inter-rater statistic.

**Their stated limitations, quoted verbatim:**
- "Accuracy falls short for implicit or deployment-oriented decisions that depend on deployment configuration or organizational knowledge" (Abstract).
- Some ADRs "involve architectural concepts, runtime behaviour, resource consumption, or interactions with external services" (§IV-C2).
- Such reasoning "cannot be inferred from code snippets alone" (§V).
- Models have "difficulty distinguishing between 'no violation' and 'insufficient information'" (§V).

**Their numbers on this gap:**
- *Infrastructure and Deployment-Specific* is the largest error category: 39 of 92 disagreement cases (42%).
- CIA is 24.7% of all labels.

**Where their design leaves room:**
- Their study is entirely static: nothing is executed or observed.
- Their Not Compliant label merges "contradicted" with "no evidence".
- They cite no runtime-verification or monitoring work.

**Our gap statement:** whether the runtime assumptions behind ADRs actually hold under operating conditions has not been examined, and neither has whether such checks can be graded against execution-based ground truth. Our UNCERTAIN is different from their CIA. UNCERTAIN means observation was attempted and was inconclusive (stale, missing or wrongly scoped data). CIA means "out of scope for code".

**Their data:** the replication data is CC BY 4.0. It is stored with provenance in `data/external/su2026/` and serves as our sampling frame.

Gilda & Gilda (2026) argue that architectural decisions need temporal-validity tracking. They do not evaluate this against runtime evidence.

### Working title

*Beyond the Code: Checking Runtime-Dependent Assumptions of Architectural Decisions with Executable, Abstaining Monitors.*

### What is new

None of these parts is claimed as new on its own. The combination and its evaluation are.

- **C1. Task formulation.** Validate *assumptions* behind ADRs, as opposed to Su et al.'s *code compliance with decisions*.
  - The evaluation unit is one assumption × one scope × one time window.
  - Each case carries two separate references:
    - `scenario_truth`: what actually happened in the controlled run.
    - `warranted_status`: what the available evidence justifies, including UNCERTAIN when telemetry is stale, missing or wrongly scoped.
- **C2. Method (DriftWatch).**
  - An LLM translates an assumption written in ADR prose into a typed **Assumption Check Specification (ACS)**. The ACS records the metric, scope labels (service and environment), aggregation window, comparator and threshold, persistence, minimum sample support and maximum staleness.
  - A static validator checks the ACS against the live metric catalogue.
  - A deterministic evaluator returns SUPPORTED / CONTRADICTED / UNCERTAIN, each with a reason code.
- **C3. Execution-grounded benchmark, needing no human annotators.**
  - Runtime-checkable assumptions come from **real ADRs** in public corpora (Su et al.'s replication set, ADRMiner, or the *Context Matters* corpus).
  - Each assumption runs on an open-source research testbed against a battery of scenarios:
    - normal operation;
    - sustained violation;
    - brief excursion;
    - missing telemetry;
    - stale telemetry;
    - wrong service/environment scope;
    - deployment change.
  - Ground truth comes from the **scenario controller and independent request logs**, not from the author's judgement.
- **C4. Empirical comparison.** Detailed in the next subsection.

### Methods compared in C4

All methods get the same evidence:

1. **Template/rule baseline:** regex for quantities and units plus a metric-name lookup.
2. **Direct LLM judgement:** the LLM receives the assumption and a telemetry summary and gives a verdict, as in TSVer.
3. **LLM → raw PromQL:** as in PromCopilot, with no scope or freshness checks.
4. **DriftWatch:** the full method from C2.

There are also two ablations of DriftWatch:
- without the scope check;
- without the freshness/minimum-support check.

### How the circularity is removed without a second annotator

1. **Assumptions are not invented.** They are drawn from real ADRs by a documented, predeclared filter, with a seed, the funnel and every exclusion reported.
2. **Interpretation-robust scenarios.** The magnitude of each scenario is chosen so that *every reasonable reading* of the assumption gives the same truth.
   - Example: the ADR says "under 1,000 req/s", and the scenario injects 3,000 req/s for 10 minutes. A 1-minute peak, a 5-minute mean and a p99 reading all agree.
   - Scenarios near the threshold are reported separately as *ambiguity cases*. They are not scored as right or wrong.
3. **The adaptation from ADR to testbed is published per assumption**, so reviewers can audit it. For example, "message broker throughput" maps to a named TeaStore metric.
4. **Single-coder steps are labelled as such and reported with mitigations:**
   - intra-rater test-retest, re-coding blind after two or more weeks, with κ reported;
   - agreement with an LLM coder, reported but *not* presented as independent validation.

### Research questions

- **RQ1. Prevalence.** In a random sample of N ADRs (150–300) from a public corpus, what share carries assumptions that need runtime or deployment evidence rather than code?
  - This quantifies Su et al.'s limitation.
  - It is single-coder plus test-retest, and stated as such.
- **RQ2. Correctness.** On the execution-grounded benchmark, how do the four methods compare?
  - The primary metric is **decisive error rate against `warranted_status`, at a predeclared minimum coverage**.
  - Also report macro-F1, per-class precision and recall, and missed violations against `scenario_truth`.
- **RQ3. Failure modes.** Where does LLM translation go wrong: metric choice, scope, window, units or threshold? Do the validator and abstention catch it?
- **RQ4. Model sensitivity.** How do the results vary across 2–3 free models (for example one large hosted model and one 7–8B open-weights model)?

### Freeze rule

Before any benchmark run, freeze and commit three things:
- the ACS schema;
- the prompts;
- the scenario parameters.

Tune only on a separate development set of about 5 assumptions.

## 4. Product scope for the FYP

| Component | Decision |
|---|---|
| ADR import from a local or public Git repository | **Keep.** It already exists. |
| LLM assumption extraction and ACS generation, through a provider adapter (free API plus Ollama) | **Build** this week. |
| ACS validator and Prometheus evaluator with abstention and reason codes | **Build.** This is the core of the paper. |
| Testbed (TeaStore or similar) with Prometheus, a k6 load generator and a scenario controller | **Build.** |
| Experiment runner, with one command per RQ, plus analysis scripts that produce the tables and figures | **Build.** This is essential for after Claude access ends. |
| Review UI (human confirm/edit of ACS) and dashboard (status, evidence, history) | **Extend** what exists, kept small. |
| Scheduler and durable jobs | **Freeze.** No more infrastructure work. |
| GitHub App, webhooks, PR/issue ingestion, pgvector, notifications, recommendations | **Defer** to future work in the FYP report. |

## 5. Venues and budget (about ₹10,000)

**Warning:** "pay a fee and get published" outlets are usually predatory. Signs include guaranteed or very fast acceptance, a fake "Scopus/UGC" claim, or no real reviews. A paper there can count *against* you.

Before paying, verify the journal or conference on all three of these:
- the **Scopus source list**;
- the **UGC-CARE list**, if the college requires it;
- for conferences, the **IEEE conference listing or Springer proceedings series page**.

Recommended sequence:

1. **Free, peer-reviewed, open access: JOSS** (Journal of Open Source Software).
   - It is a short paper about the DriftWatch software, with real peer review and no fee.
   - Its eligibility rules changed in 2026; check them before planning on it.
2. **Within budget: a Springer- or IEEE-published conference in India.**
   - Examples are proceedings in Springer LNNS/CCIS or IEEE-sponsored conferences.
   - Student registration is often around ₹6,000–12,000. Verify the series and the indexing.
   - Your guide is probably thinking of this kind of venue. It is the most realistic peer-reviewed route on this budget.
3. **Stretch, only if the college sponsors it: ICSA 2027 New and Emerging Ideas** (paper due 20 December 2026) **or ECSA 2027** (paper due 19 March 2027). These are the top architecture venues, with strong prestige.
   - The cost is several times the budget once registration and travel are included.
   - Submitting is free. Decide whether to attend only after acceptance, and ask the organisers about student volunteer or virtual options.
4. **Always: an arXiv preprint.** It is free and timestamps the novelty, but it does not count as peer review.

Write the paper once, to the 10–12 page standard of a strong venue. Shortening it for any venue is then easy.

## 6. Timeline

| Week | Engineering (Claude-assisted) | Research |
|---|---|---|
| 17–23 Nov | Commit all work. LLM adapter with a free API plus an Ollama fallback. ACS schema v0. Testbed and Prometheus running in Docker. | Download the Su et al. replication package and corpus. Write the sampling filter and seed. Start the RQ1 coding sheet. |
| 24–30 Nov | ACS generator, validator and evaluator with abstention. k6 scenario controller with independent request logging. | Select runtime-checkable assumptions (target 30–40) and write the adaptation table. Pick about 5 for the development set. |
| 1–7 Dec | Baselines 1–3, ablations, and an experiment runner that writes per-run manifests. | Tune on the development set only, then **freeze** the schema, prompts and scenarios. |
| 8–16 Dec | Analysis scripts for tables and figures. Small review and dashboard additions. Write "how to run everything" documentation. | Run the first full benchmark. Draft the method section. |
| After Claude access ends: Dec–Feb | No new engineering, only scripts. | Re-code the RQ1 sample for test-retest, run the RQ4 model sweep, write the paper, preprint it, and submit to the chosen venue. |
| Mar–May | Prepare the FYP demo. | Respond to reviews. Submit a JOSS paper for the software. |

## 7. Still to confirm

- ~~Read the full Su et al. paper~~ Done on 17 November 2026; see Section 3.
- Testbed choice: Sock Shop (its services natively expose Prometheus `request_duration_seconds`) or TeaStore. Verify which one runs within 16 GB with Prometheus and k6 before freezing.
- Check JOSS's 2026 scope rules.
- Ask your guide which venue lists the college accepts (Scopus? UGC-CARE?).
