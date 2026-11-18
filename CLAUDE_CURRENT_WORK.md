# Claude current work

**Last updated:** 18 November 2026, about 11:40 AM (India time)
**Git branch:** `dev`. Everything up to here is committed and safe.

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
1. We take **real assumptions** from real ADRs on GitHub (Su et al.'s 105 projects).
2. We run them on a **test application** (Sock Shop) on your laptop.
3. We create situations on purpose: normal traffic, overload, missing data, wrong environment.
4. We already know the correct answer for each situation, because we caused it.
5. We compare DriftWatch against 3 simpler methods and score everyone the same way.

---

## 1b. 🧭 What the paper now claims (decided 18 Nov, protocol v6)

> Turning ADR assumptions into **executable checks with explicit scope, freshness and duration rules** gives far fewer wrong verdicts than **today's ways of using LLMs** (asking an AI to write an alert rule, or to judge a dashboard). Given a tidy human-written limit, simple code (the template) works too. The LLM's real value is turning **messy human wording** into that tidy form, and **refusing to guess** when no limit is given.

Three test conditions:
1. **Tidy limit given** (main).
2. **Same limit in varied real-world wording** (e.g. "6,000 requests per minute", "error budget of 1 in 100").
3. **No limit given** (the correct answer is always "uncertain").

Why: a dry run on the 5 dev items showed the template is perfect once the limit is written tidily, so "DriftWatch beats the template" cannot be the claim. We found this **before** any real result, and it is logged.

## 2. ✅ Done (complete)

### Planning and research
- [x] Read all of Codex's earlier work and found its weak points (the plan was too big, novelty was unclear, there was no research data).
- [x] Searched the literature (34 searches) and found which ideas are already taken by other papers.
- [x] Read the Su et al. paper in full, which gives us our "gap" with exact quotes.
- [x] Wrote the new strategy: `docs/planning/RESEARCH_STRATEGY_REVIEW_2026-11-17.md`.
- [x] Recorded the decision (free LLMs allowed, scope reduced): `docs/planning/DECISION_LOG.md`.
- [x] Wrote the **experiment rules before seeing any results**, which makes the paper defensible: `docs/research/EVALUATION_PROTOCOL.md`.
- [x] Had Fable (the strongest model) review the design, then fixed every problem it found (protocol version 2).

### Data
- [x] Downloaded Su et al.'s dataset legally (CC BY 4.0 licence): `data/external/su2026/`.
- [x] Downloaded **840 real ADR files** from GitHub, pinned to exact versions.
- [x] Kept only the **697 openly licensed** ADRs for AI processing.

### Code (the DriftWatch method)
- [x] **The check format (ACS):** a precise, machine-checkable form of an assumption (metric, service, environment, limit, time window).
- [x] **The LLM translator:** turns an English assumption into a check. It rejects made-up metrics, and it can answer "not checkable".
- [x] **The evaluator:** gives SUPPORTED / CONTRADICTED / UNCERTAIN with a reason ("stale data", "no data", "wrong scope"...).
- [x] **Error-rate checks:** for assumptions like "errors stay under 1%".
- [x] **Connections to free AI models:** Gemini, Groq (OpenAI's gpt-oss and Alibaba's Qwen), Ollama. Every AI call is recorded, so experiments can be replayed without the internet.

### Testbed (the test app on your laptop)
- [x] Sock Shop (a well-known research app) running in Docker, as a production copy plus a staging copy.
- [x] Prometheus collecting the metrics.
- [x] k6 generating exact amounts of traffic.
- [x] A scenario controller that can cut off monitoring data while the app keeps running, which simulates real outages.
- [x] Found and fixed 3 real bugs using live data (missing service names, a hidden request counter, rate smoothing that hid outages).

### Experiment machinery
- [x] **Correct-answer calculator:** works out the right answer from k6's own records, never from DriftWatch, so we never mark our own homework.
- [x] **3 competitor methods:** a keyword template, an LLM writing Prometheus alert rules, and an LLM judging the data directly.
- [x] **3 "remove one part" versions of DriftWatch (ablations)**, to show which parts matter.
- [x] **Scoring:** error rate, coverage, a penalty for lazy "uncertain" answers, and statistical confidence intervals.
- [x] **About 40 automated tests**, all passing.

---

## 3. 🟡 Partially done (in progress)

- [ ] **Screening ADRs for assumptions:** 477 of 697 done. *Paused:* Gemini's free daily limit (500) is used up. It continues **tomorrow after about 1:30 PM**.
  - So far: 261 runtime assumptions from 189 ADRs (about 40%). Only about 15 contain an actual number.
- [x] **Traffic scenarios S1–S7 recorded** as *pilot runs*. Quality check: all 7 give exactly the designed correct answer, after fixing 2 measurement problems (protocol v3). The 3 official repetitions will be re-recorded with the fixed load script.
- [ ] **Two-model filter (OpenAI gpt-oss + Alibaba Qwen):** 135 of 136 judged so far. **74 accepted** (traffic 27, latency 30, errors 17); 36 disagreements go to your audit. Continues after screening finishes.
- [x] **Error pilot runs verified (18 Nov):** all 7 give their designed answers; S5 really had 90% errors in staging and 0 in prod.
- [x] Dev dry run of the whole pipeline on real pilot data. It caught and fixed 4 bugs: family mismatch, one bad run crashing everything, the template reading policy numbers as limits, and the translator ignoring the operator's reading.
- [ ] **OFFICIAL repetitions recording now:** 3 x 7 traffic + 3 x 7 error = 42 runs, about 8 h, finishing around 1:30 PM on 18 Nov. Output goes to `testbed/runs/official/`; progress log is `testbed/runs/official-batch.log`.
  - The overnight attempt produced 21 empty runs (a path bug, plus Docker stopping when the laptop slept). Both are fixed, and the batch now stops immediately on any failure.
- [x] **Error family (option B):** error injection verified (stop the database: 100% errors immediately, recovery about 8 s after restart). 7 error scenarios written (`er-s1..s7`). **Pilot recording running** (about 80 min).
  - Finding for the paper: Sock Shop's front-end hides the catalogue's HTTP 500 errors as HTTP 200, so a monitor watching only the front-end would miss the outage.

---

## 4. ⬜ Not done yet (future work, in order)

### Next 1–2 days
- [ ] Finish screening (tomorrow after 1:30 PM).
- [ ] Finish the two-model filter on all assumptions.
- [ ] **You:** fill in the audit sheet (about 30–50 yes/no rows; I'll give you a simple guide).
- [ ] Test error injection and record the 7 error scenarios.
- [ ] Create the benchmark list: each chosen assumption, adapted to the test app, in a published table.

### After that (about 1 week)
- [ ] Latency family: only if slowdown injection works within about 3 days.
- [ ] Repeat every scenario 3 times, for reliable statistics.
- [ ] **Run the full experiment:** every method on every assumption in every scenario.
- [ ] Run the extra tests: stricter and looser rules, and a version with no threshold given.
- [ ] Score everything and make the tables and graphs.

### Then (about 2–4 weeks)
- [ ] Write the paper (Sonnet writes, you review).
- [ ] Put a preprint on arXiv (free).
- [ ] Submit to the IEEE venue your guide recommends.
- [ ] FYP report and demo (dashboard showing assumptions and their status).

---

## 4b. 🖥️ The APPLICATION (backend + frontend for the FYP demo): core done, polish left

There are two separate things:
- **The research engine** (`src/driftwatch/runtime`, `experiment`): the brain. It is mostly done and is what the paper needs.
- **The application** (website plus server): what you demo for the FYP. Only partly built, and **not yet connected to the engine**.

| Part | Status |
|---|---|
| Backend: FastAPI server, PostgreSQL, background jobs, scheduler | ✅ Built earlier by Codex, works |
| Frontend: "Runtime assumptions" tab: dashboard, alerts, add form, AI-draft/approve/evaluate, history | ✅ Built (17 Nov); build passes. Not yet clicked through in a browser |
| Backend API and database tables for ADRs, assumptions, checks, verdicts | ✅ Done (17 Nov): `/api/v1/runtime/*`, migration 0004, tested |
| Screen: add an assumption (from an ADR) | ✅ Done |
| Screen: review, edit, approve the check | ✅ Done |
| Connect Prometheus; monitor runs checks automatically | ✅ Monitor service in Docker Compose; verified live: it evaluated a check against the testbed by itself |
| Dashboard: each assumption ✅/❌/❓ with reason and history | ✅ Done |
| In-app alerts when an assumption breaks | ✅ Done (backend and UI) |
| GitHub App, vector search, email/Slack, recommendations | ✂️ Cut on purpose (future work in the FYP report) |

**Still to do for the app:** click through in a browser; show the AI draft live (needs Gemini quota); a demo script; screenshots for the report.

**Original plan:** about 3–4 sessions, in parallel with the experiment runs:
1. Backend API and tables.
2. Frontend screens.
3. Scheduler wired to Prometheus.
4. Alerts and a full demo on Sock Shop.

The app reuses the same engine code, so the demo and the paper match.

---


## 4c. 🆕 Decided 18 Nov: latency + recommendations + AI fallback + real GitHub

| Feature | Status |
|---|---|
| **AI fallback chain** (Gemini → Groq → local Ollama Llama 3.1 8B), app only | ✅ Built and tested |
| **Recommendations**: rule-based, cite the real evidence, never claim the decision is wrong | ✅ Backend and UI built (UI not yet browser-tested) |
| **GitHub connection**: connect → sync (NEW/CHANGED/DELETED) → extract → Track | ✅ **Browser-tested end to end on the real repo `Abelaa/pcmt`** (7 ADRs, 4 verified assumptions with line links) |
| Shared assumption extractor (research and app use the identical prompt) | ✅ Proven byte-identical |
| **Implied (inferred) assumptions**, anchored to verified ADR passages, with human confirmation | ✅ Browser-tested on a real ADR (found "2 CPU cores suffice for the traffic") |
| Model plan for the experiment (protocol v10): Gemini Flash-Lite main, local Llama 3.1 8B check, Groq excluded | ✅ Decided |
| **Latency family**: slowdown injection on the testbed | 🟡 Answer key, controller delay action, 7 scenario files and template support are done (protocol v9). ⬜ After 1:25 PM: add the staging front-end, test the delay, record the pilot runs |
| Optional: a GitHub token makes it faster (`DRIFTWATCH_GITHUB_TOKEN`, read-only) | You create it later (2 min) |

## 4d. 🔍 Code review (18 Nov)

12 findings from an independent review. **The serious ones are fixed** (a wrong error label silently showing 0% errors, infinite latency counted as "no data", freshness failing open, transport errors crashing instead of falling back, scoring comparing mismatched cases), with regression tests. **Deferred (low):** caching or rate-limiting of AI extract calls, and a unique constraint on spec versions.


## 4e. 🆕 Product features added 18 Nov (late morning)

| Feature | Status |
|---|---|
| ⏱️ Schedule per check: every minute / hour / day / week (migration 0006) | ✅ Built, tested, in UI |
| 🔒 Private mode (local AI only) and a "what DriftWatch sends to AI" card | ✅ Built, tested, in UI |
| 📈 Early warning: "limit reached in ~N days" from the daily-peak trend, shown as a badge plus a sparkline (product only, no research claim) | ✅ Built, tested, in UI |
| 🔄 Hourly GitHub re-sync: if a tracked assumption's source ADR changes or is deleted, a "re-confirm" recommendation appears | ✅ Built and tested |
| Live proof: the monitor flipped ✅/❌/❓ correctly while the testbed ran overload and outage scenarios | ✅ Observed in the browser |
| Research claims fixed (protocol v13): A (beat Su et al. on runtime), B (trustworthy with bad data), C (private, repeatable, cheap) | ✅ Tools ready: privacy audit, flip-rate, detection latency, tables |
| Su et al. (2026) method reproduced as a baseline (protocol v12) | ✅ Built; dev check reruns when Groq is free |

## 5. ⏳ Waiting on

| What | Who | When |
|---|---|---|
| Gemini daily limit reset | Google | Tomorrow at about 1:30 PM India time |
| Which IEEE venue, and whether Scopus or UGC-CARE indexing is needed | **Your guide** | Ask when you can (the message is in the chat) |
| Audit sheet | **You** | After I send it (tomorrow) |
| Claude weekly limit | Anthropic | Resets tomorrow at 4:30 PM (40% used, fine) |

---

## 6. Where things live (quick map)

| Folder or file | What it is |
|---|---|
| `CLAUDE_CURRENT_WORK.md` | **This file:** where we are |
| `docs/planning/RESEARCH_STRATEGY_REVIEW_2026-11-17.md` | The plan and why |
| `docs/research/EVALUATION_PROTOCOL.md` | The experiment rules (frozen) |
| `src/driftwatch/runtime/` | DriftWatch's method (check format, translator, evaluator) |
| `src/driftwatch/experiment/` | Correct answers, competitor methods, scoring |
| `testbed/` | The test app, traffic scenarios, controller |
| `scripts/research/` | Scripts that download, screen, select and run everything |
| `data/` | The datasets (the raw ADR text stays on your laptop, not in Git) |

---

## 7. Rules we follow (so the paper is honest)

1. No invented data. Every number comes from a real run.
2. DriftWatch never grades itself. Correct answers come from k6 and the controller's logs.
3. The experiment rules are written down **before** we see results. Any change is logged with a date.
4. AI agreement is never presented as human agreement.
5. Everything is reproducible: pinned versions, recorded AI calls, one command per step.
