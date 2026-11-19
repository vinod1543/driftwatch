# Claude current work

**Last updated:** 19 November 2026, about 7:30 AM (India time)
**Git branch:** `dev`, pushed to your private GitHub repo. The benchmark is frozen and tagged `benchmark-frozen-v1`.

---

## 0. 📊 Progress (my estimate, 19 Nov 2026)

These are my honest estimates, weighted by how much work each part is. The biggest remaining piece is the experiment itself.

### Research and paper: about 55% done, about 45% left

| Part | Weight | Done | What is left |
|---|---|---|---|
| Idea, literature, novelty gap | 5% | 100% | Nothing |
| Experiment rules (protocol v17) | 5% | 100% | Nothing |
| Benchmark and human audit | 10% | 95% | Re-audit from 3 Dec (about 45 min) |
| Test app and 63 recordings | 15% | 100% | Nothing |
| Methods and competitors in code | 15% | 95% | Rerun the Su et al. dev check |
| **Run the experiments** (main, direct, varied, no-bound, repeat, llama) | 25% | **5%** | Everything except a part of llama: about 1,300 Gemini calls over 3-5 days |
| Analysis: scores, tables, graphs, comparisons | 10% | 10% | Tools exist, but there are no real results yet |
| Write the paper | 10% | 25% | Draft and verified references exist. Results, discussion and limitations need real numbers. |
| Submit (arXiv, IEEE venue) | 5% | 0% | Needs your guide's venue answer |

### Application: about 85% done, about 15% left

| Part | Done | What is left |
|---|---|---|
| Backend (FastAPI, scheduler, jobs, bearer auth) | 95% | Rate-limit AI extract calls |
| Database (PostgreSQL, migrations 0001-0006) | 100% | A unique constraint on spec versions (low priority) |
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

## 3. 🟡 RUNNING NOW

- [ ] **Local llama test** on all 67 test items (the "does it work with a small open model" check). Started 19 Nov 7:12 AM, about 2 hours (llama takes about 1 minute per call on your laptop). It needs no Gemini quota. **Keep the laptop awake and plugged in until about 9:15 AM.** Output: `results/llama/`.

---

## 4. ⬜ NOT DONE YET (in order)

### Next: the main Gemini experiment (3-5 days, about 1,200-1,400 calls)
Gemini gives 500 calls a day, and the quota resets about **1:30 PM India time**. Send me "start" after that. Stages (each resumes where it stopped):
- [ ] Day 1: **main** (DriftWatch, rivals, Su et al.), then start **direct**
- [ ] Day 2: finish **direct**
- [ ] Day 3: **varied** wording + **no-bound** conditions
- [ ] Day 4: **repeat** (3 fresh runs to measure flip rate)
- [ ] Day 5: spare time for reruns, then **analyze** (scores, tables, graphs, privacy audit, detection latency)

### Also pending
- [ ] Rerun the Su et al. baseline dev check (the plumbing check; uses Groq).
- [ ] **Blind re-audit of all 88 rows** on or after **3 December 2026** (14 days after 19 Nov), about 45 minutes, answered in chat. Command: `python scripts/research/score_audit.py --retest OUT` makes the reshuffled blind sheet; then `--compare` scores agreement with your first answers.
- [ ] Write the paper's results section after the experiment (Sonnet writes, you review). Put a preprint on arXiv (free). Submit to the IEEE venue your guide recommends.
- [ ] **FYP report:** wait until your guide shares the sample report book. I will not write it before that.
- [ ] **App polish:** click through every screen once more in a browser, a demo script (`docs/DEMO.md` exists), screenshots for the report.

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

12 findings from an independent review. The serious ones are fixed (wrong error label showing 0%, infinite latency counted as "no data", freshness failing open, transport errors crashing, scoring mismatched cases) with regression tests. **Deferred (low):** rate-limiting AI extract calls, and a unique constraint on spec versions.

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
