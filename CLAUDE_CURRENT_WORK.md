# Claude current work

**Last updated:** 19 November 2026, 5:40 PM (India time)
**Git branch:** `dev`, pushed to your private GitHub repo. The benchmark is frozen and tagged `benchmark-frozen-v1`.

---

## 0. 📊 Progress (my estimate, 19 Nov 2026)

These are my honest estimates, weighted by how much work each part is. The biggest remaining piece is the experiment itself.

### Research and paper: about 65% done, about 35% left

| Part | Weight | Done | What is left |
|---|---|---|---|
| Idea, literature, novelty gap | 5% | 100% | Nothing |
| Experiment rules (protocol v17) | 5% | 100% | Nothing |
| Benchmark and human audit | 10% | 95% | Re-audit from 3 Dec (about 45 min) |
| Test app and 63 recordings | 15% | 100% | Nothing |
| Methods and competitors in code | 15% | 95% | Rerun the Su et al. dev check |
| **Run the experiments** (main, direct, varied, no-bound, repeat, llama) | 25% | **40%** | llama and main are done; direct is running; varied, no-bound, repeat and translate-v4 remain (about 4 more days) |
| Analysis: scores, tables, graphs, comparisons | 10% | 25% | Main stage scored and failure-analysed; tables, graphs and the rest need the other stages |
| Write the paper | 10% | 25% | Draft and verified references exist. Results, discussion and limitations need real numbers. |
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

**Overall:** the research is the larger and riskier part, with about 45% left. The application is mostly finished. The next 3-5 days of Gemini runs decide most of what is left.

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
- [x] Read Codex's earlier work, found its weak points, wrote the new strategy (`docs/planning/RESEARCH_STRATEGY_REVIEW_2026-11-17.md`).
- [x] Literature scan: nobody combines ADR assumptions + executable checks + runtime evidence. Su et al. (ICSA 2026) is the closest, and we reproduce it as a baseline.
- [x] Experiment rules written **before any results**: `docs/research/EVALUATION_PROTOCOL.md`, now at **v17**. Every change is dated and made before any test result.
- [x] Three paper claims fixed (v13): **A** beat a code-only judge on runtime assumptions; **B** trustworthy with missing or stale data; **C** private, repeatable and cheap.

### Data and benchmark (all frozen)
- [x] 840 real ADRs downloaded (pinned versions); **697** openly licensed ones kept.
- [x] **Screening done: 697 of 697.** 1,438 candidate assumptions; 651 ADRs have at least one.
- [x] **Two-model filter done** (OpenAI gpt-oss + Alibaba Qwen): 214 judged, 89 accepted by both.
- [x] **Your human audit done** (all 88 rows, 19 Nov). Agreement with the AI models was low to moderate (kappa 0.16-0.52). I report this honestly. 12 items you rejected were removed.
- [x] **Final benchmark: 73 assumptions = 67 test + 6 development** (test: 41 latency, 20 traffic, 6 errors). The errors family is small, so its results are labelled exploratory.
- [x] **Frozen** (protocol v17) with checksums, and tagged on GitHub.

### Testbed and recordings
- [x] Sock Shop in Docker (production + staging copies), Prometheus, k6 load, a scenario controller.
- [x] **Latency injection** works (tc netem, because Pumba does not work with Docker 29).
- [x] **All 63 official recordings finished 19 Nov 2:46 AM and validated** (3 families x 7 scenarios x 3 repeats). 3 bad runs were thrown out and redone.
- [x] Pilot runs of all 3 families gave their designed answers.

### Code
- [x] DriftWatch engine: check format (ACS), LLM translator, deterministic evaluator (SUPPORTED / CONTRADICTED / UNCERTAIN with reasons).
- [x] Competitors: keyword template, LLM alert rule, LLM direct judge, and Su et al. (2026) reproduced. Plus 3 "remove one part" versions of DriftWatch.
- [x] Correct-answer calculator from k6's own records (DriftWatch never grades itself).
- [x] Scoring, tables, privacy audit, repeatability and detection-latency tools, and a one-command experiment driver (`run_experiment.py`).
- [x] **runner-v2 (19 Nov, protocol v16):** if Gemini runs out of quota, the run **stops without saving** and resumes later, so a quota error is never scored as a method failure. Half-written lines are skipped on resume.
- [x] Dev trial on the 6 dev items (not a test result): the pipeline works on the real recordings. The template baseline is 99% correct with a clear limit. The small llama 8B model fails most translations, which is an honest "weaker model" result.
- [x] 170+ automated tests pass; CI passes on GitHub.

---

## 2b. ✅ DONE TODAY (19 Nov), newest first

- [x] **Private-mode note in the UI** (17:35): says honestly that small local models often fail to draft a check, so DriftWatch says UNCERTAIN instead of guessing.
- [x] **Analysis pipeline dry-run works** (scores, tables, privacy audit; latency analysis running): preliminary tables are in `docs/paper/tables/` and will be regenerated when all stages finish.
- [x] **Local llama 8B result (RQ4):** only 4 of 67 translations were valid (42 invalid, 21 not checkable), so coverage is 7%. Honest finding: a small local model cannot do the translation. This also limits the app's **private mode**, which uses a local model. Written into the paper (Section 7.3b).
- [x] **Privacy audit (preliminary):** DriftWatch, llm-promql and Su et al. sent 0 runtime values to the AI; llm-direct sent 90,518 so far (290 calls). Final after the direct stage ends.
- [x] **RQ1 prevalence computed** (zero calls): 292 of 697 screened ADRs (41.9%, repository-clustered 95% interval 35.4-48.2%) contain a verified runtime assumption. In the paper (Section 7.0 and abstract).
- [x] **Five arXiv references verified** and the related-work wording corrected (Sonnet web agent).
- [x] **Abstract updated** with the primary-stage numbers.
- [x] **Rate limit on AI extract/infer calls** (30 per minute, cache hits free) with a test; the review item is closed (16:40).
- [x] **Paper Discussion and Conclusion drafted** on the primary stage (16:35); other stages marked pending.
- [x] **translate-v4 code written and tested** (16:15, Opus high): `translate_v4`, `driftwatch-v4`, 14 new tests, 189 tests pass. translate-v3 is unchanged (hash-tested), so the frozen results still replay. Still to do: tune on the 6 dev items with Gemini (needs quota, tomorrow), freeze, one run on test items.
- [x] **Su et al. dev check rerun on Groq** (16:00): plumbing works (126 cases, one judge call per assumption). Dev only, not a result.
- [x] **Paper draft updated** (16:00): results of the main stage, audit section, amendments v10-v18 and the failure analysis are now in `docs/paper/DRAFT.md`. Other stages are marked pending.
- [x] **Failure-analysis script** `scripts/research/failure_analysis.py` (zero calls) and the 41-item refusal list `results/main/refusals.csv`.
- [x] **Web frontend builds cleanly** (`npm run build`).
- [x] **Opus (high effort) diagnosed the 62% translation failure** (14:52). Cause: 37 first-reply refusals where the model ignored the operator's reading, plus 4 errors-family items where our repair message misled the model. The metric catalogue was fine. Plan logged as protocol v18.
- [x] **Main experiment finished** (14:39, started 13:36, about 1 hour, no quota errors): 7 methods x 1,407 cases. Scored. See "Results so far" below.
- [x] **Local llama test finished** (all 5,628 results, 4 DriftWatch versions).
- [x] Benchmark frozen (protocol v17), tagged `benchmark-frozen-v1`. Quota-safe runner (protocol v16).
- [x] Human audit scored and applied (protocol v15). Re-audit plan fixed (all 88 rows, from 3 Dec).

### 📈 Results so far (frozen `translate-v3`, 1,266 scorable cases per method; lower error is better)

| Method | Wrong decisive answers | Coverage | Accuracy |
|---|---|---|---|
| Template (no AI, clear limit given) | 1% | 69% | 100% |
| **DriftWatch** | **16%** | 30% | 52% |
| LLM alert rule | 33% | 72% | 56% |
| Su et al. (code only) | 67% | 46% | 32% |

- DriftWatch beats Su et al. and the LLM alert rule on wrong answers (trade-off: it answers fewer cases).
- Every part matters: removing freshness, scope or persistence raises errors (to 33%, 53%, 22%).
- The template is a ceiling, not a rival to beat. DriftWatch fails to build a check on 41 of 67 items (see diagnosis above).

---

## 3. 🟡 RUNNING NOW

- [ ] **Nothing is running.** The direct judge stage hit today's Gemini quota and stopped cleanly at 15:25 (exit code 75, nothing wrong saved): **290 of about 470 cases done**. It resumes tomorrow after 1:30 PM with "continue". You can close the laptop.

---

## 4. ⬜ NOT DONE YET (in order, with time estimates)

Gemini gives about 500 calls a day and resets about **1:30 PM India time**. Each day: open the laptop, say "continue". Each stage resumes where it stopped.

| Day | Date | What | Calls | Time on laptop |
|---|---|---|---|---|
| 1 | 19 Nov | main (done) + direct, partly | ~270 + ~130 | about 2 h |
| 2 | 20 Nov | finish direct, start varied | ~340 + ~130 | about 2 h |
| 3 | 21 Nov | finish varied, nobound | ~70 + ~200 | about 1.5 h |
| 4 | 22 Nov | repeatability test (3 fresh runs), start translate-v4 on dev items | ~270 + ~48 | about 2 h |
| 5 | 23 Nov | translate-v4: one frozen run on test items, context and no-bound | ~134-268 | about 1.5 h |
| 6 | 24 Nov | analysis: scores, tables, graphs, privacy audit, detection latency, v4 vs frozen | 0 | about 1 h |

**Results ready to read: about 24 Nov.** Then the paper results section (about 1-2 weeks of writing and review).

### Also pending
- [ ] Your coding of the 37 refused items for the paper (RQ3): `results/main/refusals.csv`, about 25 minutes.
- [ ] Tune `translate-v4` on the 6 dev items only with Gemini (about 48 calls), then freeze it by commit (protocol v18). The code exists.
- [ ] **Blind re-audit of all 88 rows** on or after **3 December 2026** (14 days after 19 Nov), about 45 minutes, answered in chat. Command: `python scripts/research/score_audit.py --retest OUT`, then `--compare`.
- [ ] Write the paper's results section, then put a preprint on arXiv (free). Submit to the IEEE venue your guide recommends.
- [ ] **FYP report:** wait until your guide shares the sample report book.
- [ ] **App polish:** click through every screen once more, rehearse the demo (`docs/DEMO.md`), take screenshots.
- [ ] Decide after results whether to expand (second AI model, second test app).

---

## 4b. 🖥️ The APPLICATION (backend + frontend for the FYP demo)

The application **is connected to the engine** and uses the same code as the experiment, so the demo and the paper match.

| Part | Status |
|---|---|
| Backend: FastAPI, PostgreSQL (migrations 0001-0006), background jobs, scheduler | ✅ Built, tested |
| Frontend "Runtime assumptions" tab: dashboard, alerts, add, AI draft/approve/evaluate, history | ✅ Built; GitHub and runtime screens browser-tested on a real repo |
| Prometheus connection; monitor service runs checks automatically | ✅ Verified live: the monitor flipped verdicts during overload and outage scenarios |
| **Real GitHub connection:** connect, sync (NEW/CHANGED/DELETED), extract, track | ✅ Browser-tested end to end on `Abelaa/pcmt` |
| **Implied assumptions**, anchored to ADR passages, with human confirmation | ✅ Built and browser-tested |
| **AI fallback chain** (Gemini, then Groq, then local Ollama) | ✅ Built and tested (the app only, never the experiment) |
| **Recommendations** (rule-based, cite the evidence, include early warning) | ✅ Built, tested, in UI |
| **Schedule per check** (minute / hour / day / week) | ✅ Built, tested, in UI |
| **Private mode** (local AI only) and a "what is sent to AI" card | ✅ Built, tested, in UI |
| **Early warning** ("limit reached in about N days") | ✅ Built (product only, no research claim) |
| **ADR-change watch** (hourly re-sync, "re-confirm" recommendation) | ✅ Built and tested |
| **Evidence report** (downloadable) | ✅ Built |
| **Private GitHub backup** | ✅ Done: https://github.com/vinod1543/driftwatch |
| Email/Slack alerts, GitHub App, vector search | ✂️ Cut on purpose (future work) |

---

## 4c. 🔍 Code review (18 Nov)

12 findings from an independent review. The serious ones are fixed (wrong error label showing 0%, infinite latency counted as "no data", freshness failing open, transport errors crashing, scoring mismatched cases) with regression tests. **All closed:** the unique constraint on spec versions already exists (`uq_spec_version`), and rate-limiting of AI extract calls was added on 19 Nov.

---

## 5. ⏳ WAITING ON

| What | Who | When |
|---|---|---|
| Gemini daily quota reset | Google | **Today about 1:30 PM India time** |
| Message "start" to begin the main experiment | **You** | After 1:30 PM |
| Which IEEE venue, and whether Scopus or UGC-CARE indexing is needed | **Your guide** | Ask when you can (the message is in the chat) |
| Sample FYP report book | **Your guide** | Before I write the FYP report |

---

## 6. Where things live (quick map)

| Folder or file | What it is |
|---|---|
| `CLAUDE_CURRENT_WORK.md` | **This file:** where we are |
| `docs/planning/RESEARCH_STRATEGY_REVIEW_2026-11-17.md` | The plan and why |
| `docs/research/EVALUATION_PROTOCOL.md` | The experiment rules (v17, frozen) |
| `docs/research/AUDIT_GUIDE.md` | How the human audit works |
| `docs/paper/DRAFT.md` | The paper draft (results are placeholders) |
| `docs/DEMO.md` | Live demo runbook |
| `src/driftwatch/runtime/` | DriftWatch's method (check format, translator, evaluator) |
| `src/driftwatch/experiment/` | Correct answers, competitor methods, scoring |
| `src/driftwatch/application/` | The app's backend services |
| `web/src/` | The app's frontend |
| `testbed/` | The test app, traffic scenarios, controller, recordings |
| `scripts/research/` | Scripts that download, screen, select, run and score everything |
| `data/benchmark/` | The frozen benchmark, audit sheet and audit report |
| `results/` | Experiment outputs (created as stages run) |

---

## 7. Rules we follow (so the paper is honest)

1. No invented data. Every number comes from a real run.
2. DriftWatch never grades itself. Correct answers come from k6 and the controller's logs.
3. The experiment rules are written down **before** we see results. Any change is logged with a date.
4. AI agreement is never presented as human agreement.
5. Everything is reproducible: pinned versions, recorded AI calls, one command per step.
6. Provider errors (quota, outages) are never scored as method failures.
7. Never print or source secrets from `.env`.
