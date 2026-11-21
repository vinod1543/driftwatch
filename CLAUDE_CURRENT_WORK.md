# Claude current work

**Last updated:** 21 November 2026, 11:29 PM (India time)
**Git branch:** `dev`, pushed to your private GitHub repo. The benchmark is frozen and tagged `benchmark-frozen-v1`.

---

## 0. 📍 WHERE WE ARE (read this first; 21 Nov 2026, 10:40 PM)

**One line:** ALL Gemini experiment stages AND the analysis run are finished (21 Nov, 10:35 PM). Nothing is running. Left: read the tables, write the results sections of the paper, blind re-audit (3 Dec), guide questions.

| Question | Answer |
|---|---|
| Is anything running now? | **No.** You can close the laptop. |
| Gemini stages done | **All 6 experiment stages:** main, direct, varied, nobound, repeatability, translate-v4 (plus the local llama run) |
| Gemini stages left | **None.** Only the analysis is left (0 Gemini calls). |
| Gemini days used | Days 1-3 (19, 20, 21 Nov). The plan said 5 days; we finished in 3. |
| Gemini days left | **0.** Tomorrow (22 Nov) is the analysis, with no Gemini calls needed. |
| Calls used today (21 Nov) | About 386 of ~500 (repeatability 240, v4 dev 12, v4 test 134) |
| What I need from you | Ask your guide about the IEEE venue and the sample report book. Nothing else is blocking. |
| Backed up | Everything is committed and pushed to your private GitHub repo (`dev`), including all result folders. |

### Research and paper: about 80% done, about 20% left (estimate, 21 Nov, 8:45 PM)

| Part | Weight | Done | What is left |
|---|---|---|---|
| Idea, literature, novelty gap | 5% | 100% | Nothing |
| Experiment rules (protocol v19) | 5% | 100% | Nothing |
| Benchmark and human audit | 10% | 95% | Blind re-audit from 3 Dec (about 45 min) |
| Test app and 63 recordings | 15% | 100% | Nothing |
| Methods and competitors in code | 15% | 95% | Rerun the Su et al. dev check |
| **Run the experiments** | 25% | **100%** | Nothing (all stages finished 21 Nov) |
| Analysis: scores, tables, graphs | 10% | **90%** | Graphs (optional); read the tables into the paper |
| Write the paper | 10% | **65%** | Results sections 7.1-7.6 drafted 21 Nov, 10:50 PM. Left: abstract and introduction numbers, second-model result, a figure or two, a careful read-through, and your decision on the AI-assistance disclosure |
| Submit (arXiv, IEEE venue) | 5% | 0% | Needs your guide's venue answer |

### Application: about 85% done, about 15% left

| Part | Done | What is left |
|---|---|---|
| Backend (FastAPI, scheduler, jobs, bearer auth, AI call rate limit) | 97% | Nothing important |
| Database (PostgreSQL, migrations 0001-0006) | 100% | Nothing |
| Frontend (all screens) | 85% | Click through every screen once more, especially recommendations, report and private mode |
| Integrations (GitHub, Prometheus, AI fallback chain) | 90% | Email/Slack were cut on purpose |
| Wiring and deployment (Docker Compose, monitor service, CI) | 90% | A full clean-machine run |
| Demo, screenshots, runbook | 60% | Rehearse the demo, take screenshots for the report |

### FYP report: 0%. On hold until your guide shares the sample report book.

---

## 1. What are we building? (the big picture)

**The project:** DriftWatch, your final-year project. It also produces the research paper.

**The idea in one sentence:**

> Software teams write down decisions in documents called ADRs (Architecture Decision Records). Those decisions rest on **assumptions**, for example *"our app will get under 100 requests per second"*. DriftWatch **watches the running system** and tells you whether each assumption still holds.

**DriftWatch's three possible answers:**

- ✅ **SUPPORTED:** the assumption still holds.
- ❌ **CONTRADICTED:** the assumption is broken. Time to review the decision.
- ❓ **UNCERTAIN:** the data is missing, stale or from the wrong place, so DriftWatch honestly says "I can't tell".

**Why the paper is new:** a 2026 paper by Su et al. (ICSA 2026, which won an award) checked ADRs by reading **code only**. Its authors wrote that this fails for decisions about deployment and runtime behaviour. **We check those exact assumptions using live runtime data.** Nobody has done that combination with a properly graded test.

**How we prove it works:**

1. We take **real assumptions** from real ADRs on GitHub (Su et al.'s dataset: 697 openly licensed ADRs screened).
2. We run them on a **test application** (Sock Shop) on your laptop.
3. We create situations on purpose: normal traffic, overload, missing data, wrong environment.
4. We already know the correct answer for each situation, because we caused it.
5. We compare DriftWatch against simpler methods and a reproduction of Su et al., and score everyone the same way.

---

## 1b. 🧭 What the paper now claims (decided 18 Nov, protocol v6)

> Turning ADR assumptions into **executable checks with explicit scope, freshness and duration rules** gives far fewer wrong verdicts than **today's ways of using LLMs** (asking an AI to write an alert rule, or to judge a dashboard). Given a tidy human-written limit, simple code (the template) works too. The LLM's real value is turning **messy human wording** into that tidy form, and **refusing to guess** when no limit is given.

Three test conditions:

1. **Tidy limit given** (main).
2. **Same limit in varied real-world wording** (e.g. "6,000 requests per minute", "error budget of 1 in 100").
3. **No limit given** (the correct answer is always "uncertain").

Why: a dry run on the 5 dev items showed the template is perfect once the limit is written tidily, so "DriftWatch beats the template" cannot be the claim. We found this **before** any real result, and it is logged.

## 2. ✅ DONE

### Research

- [X] Read Codex's earlier work, found its weak points, wrote the new strategy (`docs/planning/RESEARCH_STRATEGY_REVIEW_2026-11-17.md`).
- [X] Literature scan: nobody combines ADR assumptions + executable checks + runtime evidence. Su et al. (ICSA 2026) is the closest, and we reproduce it as a baseline.
- [X] Experiment rules written **before any results**: `docs/research/EVALUATION_PROTOCOL.md`, now at **v17**. Every change is dated and made before any test result.
- [X] Three paper claims fixed (v13): **A** beat a code-only judge on runtime assumptions; **B** trustworthy with missing or stale data; **C** private, repeatable and cheap.

### Data and benchmark (all frozen)

- [X] 840 real ADRs downloaded (pinned versions); **697** openly licensed ones kept.
- [X] **Screening done: 697 of 697.** 1,438 candidate assumptions; 651 ADRs have at least one.
- [X] **Two-model filter done** (OpenAI gpt-oss + Alibaba Qwen): 214 judged, 89 accepted by both.
- [X] **Your human audit done** (all 88 rows, 19 Nov). Agreement with the AI models was low to moderate (kappa 0.16-0.52). I report this honestly. 12 items you rejected were removed.
- [X] **Final benchmark: 73 assumptions = 67 test + 6 development** (test: 41 latency, 20 traffic, 6 errors). The errors family is small, so its results are labelled exploratory.
- [X] **Frozen** (protocol v17) with checksums, and tagged on GitHub.

### Testbed and recordings

- [X] Sock Shop in Docker (production + staging copies), Prometheus, k6 load, a scenario controller.
- [X] **Latency injection** works (tc netem, because Pumba does not work with Docker 29).
- [X] **All 63 official recordings finished 19 Nov 2:46 AM and validated** (3 families x 7 scenarios x 3 repeats). 3 bad runs were thrown out and redone.
- [X] Pilot runs of all 3 families gave their designed answers.

### Code

- [X] DriftWatch engine: check format (ACS), LLM translator, deterministic evaluator (SUPPORTED / CONTRADICTED / UNCERTAIN with reasons).
- [X] Competitors: keyword template, LLM alert rule, LLM direct judge, and Su et al. (2026) reproduced. Plus 3 "remove one part" versions of DriftWatch.
- [X] Correct-answer calculator from k6's own records (DriftWatch never grades itself).
- [X] Scoring, tables, privacy audit, repeatability and detection-latency tools, and a one-command experiment driver (`run_experiment.py`).
- [X] **runner-v2 (19 Nov, protocol v16):** if Gemini runs out of quota, the run **stops without saving** and resumes later, so a quota error is never scored as a method failure. Half-written lines are skipped on resume.
- [X] Dev trial on the 6 dev items (not a test result): the pipeline works on the real recordings. The template baseline is 99% correct with a clear limit. The small llama 8B model fails most translations, which is an honest "weaker model" result.
- [X] 170+ automated tests pass; CI passes on GitHub.

---

## 2b. ✅ DONE TODAY (19 Nov), newest first

- [X] **Private-mode note in the UI** (17:35): says honestly that small local models often fail to draft a check, so DriftWatch says UNCERTAIN instead of guessing.
- [X] **Analysis pipeline dry-run works** (scores, tables, privacy audit; latency analysis running): preliminary tables are in `docs/paper/tables/` and will be regenerated when all stages finish.
- [X] **Local llama 8B result (RQ4):** only 4 of 67 translations were valid (42 invalid, 21 not checkable), so coverage is 7%. Honest finding: a small local model cannot do the translation. This also limits the app's **private mode**, which uses a local model. Written into the paper (Section 7.3b).
- [X] **Privacy audit (preliminary):** DriftWatch, llm-promql and Su et al. sent 0 runtime values to the AI; llm-direct sent 90,518 so far (290 calls). Final after the direct stage ends.
- [X] **RQ1 prevalence computed** (zero calls): 292 of 697 screened ADRs (41.9%, repository-clustered 95% interval 35.4-48.2%) contain a verified runtime assumption. In the paper (Section 7.0 and abstract).
- [X] **Five arXiv references verified** and the related-work wording corrected (Sonnet web agent).
- [X] **Abstract updated** with the primary-stage numbers.
- [X] **Rate limit on AI extract/infer calls** (30 per minute, cache hits free) with a test; the review item is closed (16:40).
- [X] **Paper Discussion and Conclusion drafted** on the primary stage (16:35); other stages marked pending.
- [X] **translate-v4 code written and tested** (16:15, Opus high): `translate_v4`, `driftwatch-v4`, 14 new tests, 189 tests pass. translate-v3 is unchanged (hash-tested), so the frozen results still replay. Still to do: tune on the 6 dev items with Gemini (needs quota, tomorrow), freeze, one run on test items.
- [X] **Su et al. dev check rerun on Groq** (16:00): plumbing works (126 cases, one judge call per assumption). Dev only, not a result.
- [X] **Paper draft updated** (16:00): results of the main stage, audit section, amendments v10-v18 and the failure analysis are now in `docs/paper/DRAFT.md`. Other stages are marked pending.
- [X] **Failure-analysis script** `scripts/research/failure_analysis.py` (zero calls) and the 41-item refusal list `results/main/refusals.csv`.
- [X] **Web frontend builds cleanly** (`npm run build`).
- [X] **Opus (high effort) diagnosed the 62% translation failure** (14:52). Cause: 37 first-reply refusals where the model ignored the operator's reading, plus 4 errors-family items where our repair message misled the model. The metric catalogue was fine. Plan logged as protocol v18.
- [X] **Main experiment finished** (14:39, started 13:36, about 1 hour, no quota errors): 7 methods x 1,407 cases. Scored. See "Results so far" below.
- [X] **Local llama test finished** (all 5,628 results, 4 DriftWatch versions).
- [X] Benchmark frozen (protocol v17), tagged `benchmark-frozen-v1`. Quota-safe runner (protocol v16).
- [X] Human audit scored and applied (protocol v15). Re-audit plan fixed (all 88 rows, from 3 Dec).

### 📈 Results so far (frozen `translate-v3`, 1,266 scorable cases per method; lower error is better)

| Method                              | Wrong decisive answers | Coverage | Accuracy |
| ----------------------------------- | ---------------------- | -------- | -------- |
| Template (no AI, clear limit given) | 1%                     | 69%      | 100%     |
| **DriftWatch**                | **16%**          | 30%      | 52%      |
| LLM alert rule                      | 33%                    | 72%      | 56%      |
| Su et al. (code only)               | 67%                    | 46%      | 32%      |

- DriftWatch beats Su et al. and the LLM alert rule on wrong answers (trade-off: it answers fewer cases).
- Every part matters: removing freshness, scope or persistence raises errors (to 33%, 53%, 22%).
- The template is a ceiling, not a rival to beat. DriftWatch fails to build a check on 41 of 67 items (see diagnosis above).

---

## 2c. ✅ DONE 20-21 NOV, newest first

- [x] **21 Nov, late: Codex review verified by Fable and applied** (commit 8a0539b). All 4 Codex claims right: 7.2b now uses the 201 shared cases (DriftWatch 21 wrong, direct 12, llm-promql 116); latency renamed "time to first CONTRADICTED" and not ranked; 7.5 explains the 7 misses (3,600 s window); 7.6 error sources fixed; 4 short recordings noted in threats. **Open:** runner crash-recovery bug (no saved result affected) waits for your OK (about 20 min). Codex reviewer prompt given in chat.
- [x] **21 Nov, 10:50 PM: results section of `docs/paper/DRAFT.md` drafted** (7.1 adds the direct judge, new 7.2b degraded telemetry, 7.3 privacy/cost/repeatability/latency, 7.5 varied and no-bound, 7.6 translate-v4; discussion and conclusion markers resolved). Honest findings written in: the direct judge is more accurate than DriftWatch; repeatability is not better (7.1% vs 0%); v4 is a trade-off. New number computed: v4 vs v3 paired difference in decisive error -0.06 [-0.10, -0.02].
- [x] **21 Nov, 10:35 PM: analysis run finished** (`run_experiment.py analyze`, exit 0, no errors, 0 Gemini calls). Scored main, varied, nobound, llama; regenerated all tables in `docs/paper/tables/`; privacy audit; detection latency. v4 tables added as `*_v4-main` and `*_v4-nobound` (exploratory).
  - **Main (translate-v3, 1,266 scored cases):** DriftWatch coverage 30%, decisive error 16%, accuracy 52%. No-scope ablation: error 53%. No-fresh: 33%. No-persist: 22%. Template: coverage 69%, error 1%. llm-promql: coverage 72%, error 33%. su2026-static: error 67%. Direct judge (422 cases): coverage 64%, error 10%, accuracy 86%.
  - **Varied wording:** almost identical to main (DriftWatch coverage 31%, error 16%); template coverage drops 69% -> 52%.
  - **No-limit condition:** every method is wrong whenever it gives a decisive answer (error 100%); DriftWatch 3% coverage.
  - **Privacy audit:** DriftWatch, llm-promql and su2026-static sent 0 prompts with telemetry (0 runtime values); the direct judge sent telemetry in all 469 prompts (148,163 runtime values).
  - **Detection latency (median s, 603 cases):** DriftWatch 120, no-persist 60, template 150, llm-promql 150.
  - **v4 (post-hoc):** coverage 55%, decisive error 11%, accuracy 75%; no-limit: still 7% coverage and all decisive answers wrong.
- [x] **21 Nov, about 8:40 PM: translate-v4 test run finished** (`driftwatch-v4` only, 67 test items, 134 calls, no errors). Post-hoc and exploratory; translate-v3 stays the primary result.
  - **Normal condition (`results/v4-main`):** v4 built a check on **49 of 67 items** (v3: 26). Coverage **0.55** (v3 0.30), decisive error **0.11** (v3 0.16), accuracy **0.75** (v3 0.52), unwarranted abstention 0.28. So v4 answers far more cases with no more errors.
  - **No-limit condition (`results/v4-nobound`):** the correct answer is always UNCERTAIN, but v4 invented a limit and built a check on **7 of 67 items** (v3: 3 of 67), so its decisive answers there are all wrong (7 of 603 violations missed). At least 3 of the 7 appear to use a number written in the ADR sentence itself (5000 users per hour, 30 seconds, 5 s timeout); the other 4 look invented ("high demand" -> 100 req/s, 200 ms, 0.5 s, 2 s). **Trade-off to report honestly: v4 raises coverage but makes up a limit more often when none is given.**
  - Full scoring of v4 against the other methods happens in the analysis stage.
- [x] **21 Nov, 7:55 PM: translate-v4 dev trial done and v4 FROZEN (protocol-v20).** Ran translate-v3 and translate-v4 side by side on the 6 dev items only (12 Gemini calls, `results/v4-dev-r1`). v3 built a check on 2 of 6 items; **v4 built a check on 3 of 6** (coverage 0.24 -> 0.37, decisive error 0.11 -> 0.07; only 114 cases, so no inference). The 3 items v4 still declines look like non-runtime sentences (my reading, not human-coded), so **I changed nothing in the prompt** (no tuning on 6 items, which avoids overfitting). Next: one run on the 67 test items (`driftwatch-v4` only, 2 conditions, about 70 calls each), labelled post-hoc and exploratory.
- [x] **21 Nov, 7:39 PM: repeatability stage finished** (3 fresh runs x 140 cases x 2 methods, 240 calls). Result on 10 fixed items (70 cases per method): **DriftWatch changed verdict on 5 of 70 (7.1%); the direct judge on 0 of 70 (0%).** All 5 DriftWatch flips come from ONE item (`A77a24247e2`): in one run the translation failed (UNCERTAIN), in the other two it built a check. So we **cannot claim DriftWatch is more repeatable** than the direct judge; the paper must say so (the benefit is auditability, privacy and wrong-answer rate). Files: `results/repeatability.json`, `results/repeat-k1..k3`.
- [x] **21 Nov: Gemini returned HTTP 503 twice** (6:14 and 6:32 PM): Google-side overload, not our quota. The runner stopped cleanly each time, nothing wrong was saved, and a retry at 7:15 PM worked.
- [x] **20 Nov, 3:40 PM: nobound stage finished** (6 methods x 1,407 cases, 134 calls).
- [x] **20 Nov, 3:10 PM: varied stage finished** (6 methods x 1,407 cases, about 138 calls).
- [x] **20 Nov, 2:45 PM: direct stage finished** (469 of 469 cases).
- [x] **20 Nov: RQ3 refusal coding, round 2 done** (details below under "RQ3 coding"). RQ3 paragraph written into `docs/paper/DRAFT.md` Section 7.4; protocol-v19 logged.
- [x] **20 Nov: all result folders and notes committed and pushed** to the private GitHub repo (`dev`).

---

## 3. 🟢 RUNNING NOW

**Nothing is running (21 Nov, 10:40 PM).** After any reboot, start Docker Desktop and the test stack before any stage: `docker compose -f testbed/sockshop/compose.yaml up -d`.

---

## 4. 📅 GEMINI STAGES: DONE AND LEFT

Gemini gives about 500 calls a day and resets about **1:30 PM India time**. Say "continue" and each stage resumes where it stopped. A 503 or quota error stops a run cleanly; just resume later.

### Stage checklist (7 of 7 done)

| Stage | Status | Detail |
|---|---|---|
| main (7 methods) | ✅ Done 19 Nov | 1,407 cases per method |
| direct (llm-direct judge) | ✅ Done 20 Nov, 2:45 PM | 469 of 469 cases |
| varied wording | ✅ Done 20 Nov, 3:10 PM | 6 methods x 1,407 cases, about 138 calls |
| nobound (no limit given) | ✅ Done 20 Nov, 3:40 PM | 6 methods x 1,407 cases, 134 calls |
| repeatability (3 fresh runs) | ✅ Done 21 Nov, 7:39 PM | 240 calls; DriftWatch flips 7.1%, direct judge 0% |
| translate-v4 (dev trial, then one frozen test run) | ✅ Done 21 Nov, about 8:40 PM | dev 12 calls + test 134 calls; coverage 0.30 -> 0.55; invents a limit on 7 of 67 no-limit items (v3: 3) |
| analysis (scores, tables, graphs) | ✅ Done 21 Nov, 10:35 PM | 0 calls; exit 0; tables in docs/paper/tables |

### Day plan

| Day | Date | Status | What | Calls |
|---|---|---|---|---|
| 1 | 19 Nov | ✅ Complete | main; direct partly | ~400 |
| 2 | 20 Nov | ✅ Complete | direct, varied, nobound | ~450 |
| 3 | 21 Nov | ✅ Complete | repeatability; translate-v4 dev trial, freeze and test run | ~386 |
| 4 | 22 Nov | ✅ Done early (21 Nov, 10:35 PM) | analysis: scores, tables, privacy audit, detection latency | 0 |
| 5 | 23 Nov | ⬜ Spare | spare day for reruns; start the results section of the paper | 0 |
| 6 | 24 Nov | ⬜ Spare | spare | 0 |

**All Gemini runs are done (3 days instead of the planned 5). Left: the analysis (1 day, no Gemini calls). Results can be read about 22 Nov.** Then the paper results section (about 1-2 weeks of writing and review).

### Also pending

- [x] **RQ3 coding (refusals of 37 items): DONE, 20 Nov.** Round 1 (old form): you and Raghini agreed on 14 of 37 (kappa about 0.00); the rule was ambiguous. Round 2 (new rule from protocol-v8 criterion C5, protocol-v19; form `results/main/refusals_form_v2_for_teammates.md`): three teammates (Raghini, Naveen, Harsha) agreed on **88%** (Gwet AC1 0.87, Fleiss kappa 0.30; kappa is low only because 95% of answers are Y). Majority: **35 refusals reasonable, 1 wrong (item 12), 1 undecided (item 37)**. Your own round-2 codes (36 Y, 1 N, item 12) are reported separately because you had seen round 1. Limits: coders are team members; the rule leans toward Y. Data: `r2_*` columns in `results/main/refusals.csv`; script `scripts/research/refusal_agreement_round2.py`.
- [x] translate-v4 dev trial, freeze (protocol-v20) and the test run are all done (21 Nov).
- [ ] **Blind re-audit of all 88 rows** on or after **3 December 2026** (14 days after 19 Nov), about 45 minutes, answered in chat. Command: `python scripts/research/score_audit.py --retest OUT`, then `--compare`.
- [ ] Write the paper's results section, then put a preprint on arXiv (free). Submit to the IEEE venue your guide recommends.
- [ ] **FYP report:** wait until your guide shares the sample report book.
- [ ] **App polish:** click through every screen once more, rehearse the demo (`docs/DEMO.md`), take screenshots.
- [ ] Decide after results whether to expand (second AI model, second test app).

---

## 4b. 🖥️ The APPLICATION (backend + frontend for the FYP demo)

The application **is connected to the engine** and uses the same code as the experiment, so the demo and the paper match.

| Part                                                                                           | Status                                                                              |
| ---------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| Backend: FastAPI, PostgreSQL (migrations 0001-0006), background jobs, scheduler                | ✅ Built, tested                                                                    |
| Frontend "Runtime assumptions" tab: dashboard, alerts, add, AI draft/approve/evaluate, history | ✅ Built; GitHub and runtime screens browser-tested on a real repo                  |
| Prometheus connection; monitor service runs checks automatically                               | ✅ Verified live: the monitor flipped verdicts during overload and outage scenarios |
| **Real GitHub connection:** connect, sync (NEW/CHANGED/DELETED), extract, track          | ✅ Browser-tested end to end on `Abelaa/pcmt`                                     |
| **Implied assumptions**, anchored to ADR passages, with human confirmation               | ✅ Built and browser-tested                                                         |
| **AI fallback chain** (Gemini, then Groq, then local Ollama)                             | ✅ Built and tested (the app only, never the experiment)                            |
| **Recommendations** (rule-based, cite the evidence, include early warning)               | ✅ Built, tested, in UI                                                             |
| **Schedule per check** (minute / hour / day / week)                                      | ✅ Built, tested, in UI                                                             |
| **Private mode** (local AI only) and a "what is sent to AI" card                         | ✅ Built, tested, in UI                                                             |
| **Early warning** ("limit reached in about N days")                                      | ✅ Built (product only, no research claim)                                          |
| **ADR-change watch** (hourly re-sync, "re-confirm" recommendation)                       | ✅ Built and tested                                                                 |
| **Evidence report** (downloadable)                                                       | ✅ Built                                                                            |
| **Private GitHub backup**                                                                | ✅ Done: https://github.com/vinod1543/driftwatch                                    |
| Email/Slack alerts, GitHub App, vector search                                                  | ✂️ Cut on purpose (future work)                                                   |

---

## 4c. 🔍 Code review (18 Nov)

12 findings from an independent review. The serious ones are fixed (wrong error label showing 0%, infinite latency counted as "no data", freshness failing open, transport errors crashing, scoring mismatched cases) with regression tests. **All closed:** the unique constraint on spec versions already exists (`uq_spec_version`), and rate-limiting of AI extract calls was added on 19 Nov.

---

## 5. ⏳ WAITING ON

| What                                                                | Who                  | When                                          |
| ------------------------------------------------------------------- | -------------------- | --------------------------------------------- |
| Which IEEE venue, and whether Scopus or UGC-CARE indexing is needed | **Your guide** | Ask when you can (the message is in the chat) |
| Sample FYP report book                                              | **Your guide** | Before I write the FYP report                 |

---

## 6. Where things live (quick map)

| Folder or file                                           | What it is                                                      |
| -------------------------------------------------------- | --------------------------------------------------------------- |
| `CLAUDE_CURRENT_WORK.md`                               | **This file:** where we are                               |
| `docs/planning/RESEARCH_STRATEGY_REVIEW_2026-11-17.md` | The plan and why                                                |
| `docs/research/EVALUATION_PROTOCOL.md`                 | The experiment rules (v17, frozen)                              |
| `docs/research/AUDIT_GUIDE.md`                         | How the human audit works                                       |
| `docs/paper/DRAFT.md`                                  | The paper draft (results are placeholders)                      |
| `docs/DEMO.md`                                         | Live demo runbook                                               |
| `src/driftwatch/runtime/`                              | DriftWatch's method (check format, translator, evaluator)       |
| `src/driftwatch/experiment/`                           | Correct answers, competitor methods, scoring                    |
| `src/driftwatch/application/`                          | The app's backend services                                      |
| `web/src/`                                             | The app's frontend                                              |
| `testbed/`                                             | The test app, traffic scenarios, controller, recordings         |
| `scripts/research/`                                    | Scripts that download, screen, select, run and score everything |
| `data/benchmark/`                                      | The frozen benchmark, audit sheet and audit report              |
| `results/`                                             | Experiment outputs (created as stages run)                      |

---

## 7. Rules we follow (so the paper is honest)

1. No invented data. Every number comes from a real run.
2. DriftWatch never grades itself. Correct answers come from k6 and the controller's logs.
3. The experiment rules are written down **before** we see results. Any change is logged with a date.
4. AI agreement is never presented as human agreement.
5. Everything is reproducible: pinned versions, recorded AI calls, one command per step.
6. Provider errors (quota, outages) are never scored as method failures.
7. Never print or source secrets from `.env`.
