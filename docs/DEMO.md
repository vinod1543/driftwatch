# DriftWatch live demo runbook (viva)

This is a script for the 10-minute live demo. It is not the FYP report. All commands are PowerShell, run from the repository root.

## 1. What you will show in 10 minutes

The story: a team writes an ADR that says "this service stays under 100 requests per second". That is an assumption about the running system. DriftWatch reads the ADR from GitHub (read-only), and an AI proposes the assumption with a quote from the ADR as proof. A human approves one exact check (metric, limit, time window). The monitor then runs that check against live Prometheus numbers. Traffic grows, and DriftWatch flips from SUPPORTED to CONTRADICTED. It gives the reason, the evidence, and a recommendation to review the decision.

Say this early: the AI only drafts. A human approves every check. The runtime numbers (the metrics) never go to the AI. The verdict is computed by plain code.

## 2. Before the demo (30 minutes earlier)

1. Start Docker Desktop and wait until it says "running".
2. Start the Sock Shop testbed (needs about 1.6 GB RAM):
   ```powershell
   docker compose -f testbed/sockshop/compose.yaml up -d
   ```
3. Start DriftWatch:
   ```powershell
   docker compose up -d
   ```
4. Check Prometheus: open http://127.0.0.1:9090/targets. All targets should be UP (green): 5 targets, or 6 once the staging front-end for the latency scenarios is added.
5. Check the app: open http://127.0.0.1:8010. It should load without a key error.
6. Check `.env` has your LLM key (`DRIFTWATCH_LLM_API_KEY`, optional `GROQ_API_KEY`) and optionally `DRIFTWATCH_GITHUB_TOKEN`. Do not open `.env` on screen.
7. Do NOT do this while an official experiment batch (`scripts/research/official_batch.py`) is running. The demo load would spoil the recorded runs, and a sleeping laptop gets those runs rejected.
8. Optional private mode: set `DRIFTWATCH_PRIVATE_MODE=true` in `.env` (and `DRIFTWATCH_PRIVATE_MODEL`, default `llama3.1:8b`), then `docker compose up -d`. AI then runs only on a local Ollama model.
9. Do a dry run of steps in section 3 once, so the ADR extraction results are cached and the screen is warm.

## 3. Demo steps (exact clicks)

1. Open http://127.0.0.1:8010. Click **GitHub sources**.
2. Click **Connect a repository**, enter a repository such as `Abelaa/pcmt`, click **Connect repository**. Click **Sync now** if it has not synced. Point out the **READ-ONLY** label and the commit it is pinned to.
3. Click **View ADRs** for the repository. You see the ADR file list.
4. Open one ADR and click **Extract assumptions**. For each result, show:
   - the verbatim quote and the green "quote found in ADR" tick;
   - the "line N" link, which opens the ADR at that exact line on GitHub (pinned commit).
   Say: if the quote is not in the document, it is flagged and cannot be tracked.
5. Click **Find implied assumptions**. These are marked **INFERRED**. Show the anchor passage ("passage found in ADR"). Say: inferred ones must still be tied to real text in the ADR.
6. Pick one assumption and click **Confirm & track** (fill in service/environment/metric if asked). It now appears under the **Runtime assumptions** panel.
7. Click **Runtime assumptions**, then click the assumption text to open it.
8. Create the check. Either:
   - click **Edit as new version** to edit the spec JSON and **Save as new version** (a new DRAFT), or
   - click **Draft with AI** to let the AI propose the spec.
   Either way the spec shows "HUMAN APPROVAL REQUIRED". Show the fields: metric, service, environment, limit, window, staleness limit, minimum coverage.
9. Click **Approve**, choose **Check every** (Minute for the demo), click **Confirm approval**. You see "Approved. This check is now monitored."
10. Click **Evaluate now**. With normal traffic the verdict is **SUPPORTED**. Open **Verdict history** and **Evidence** to show the numbers and the reason code.

## 4. Trigger a real violation

Open a second PowerShell window and run:

```powershell
.venv\Scripts\python.exe testbed\scenarios\controller.py run testbed\scenarios\specs\tp-s2-sustained.json
```

What it does (from the spec): real k6 load on the Sock Shop front-end. 50 requests/s for 3 minutes, then 200 requests/s for 5 minutes, then 50 requests/s for 2 minutes. The limit in the spec is 100 req/s. The whole run is about 10 minutes, so start it before you begin section 3, or talk through the ADR steps while it runs.

Then:
1. Wait until the 200 req/s phase has been running for a few minutes.
2. Click **Evaluate now** (or wait for the monitor, which runs on the schedule you chose).
3. The verdict becomes **CONTRADICTED**. Show: the reason (for example `VIOLATION_PERSISTED`), the red alert in **Unacknowledged alerts** (use **Acknowledge** to clear it), the **Recommendations** (a fixed rule: "review the decision", not "the decision is wrong"), and the **Download evidence report** button.
4. Mention the outage scenario `tp-s6-stale` (not needed live). It stops Prometheus from seeing the service while the service keeps running. DriftWatch then answers **UNCERTAIN** with reason `STALE` instead of guessing.

Ground truth is independent: k6's own record of what it sent, saved under `testbed/runs/<id>/`.

## 5. Privacy card and early warning

- In the Runtime assumptions panel open **What DriftWatch sends to AI**. It lists what is sent (ADR text; the assumption text and operator context; metric and label names from the Prometheus catalogue) and what is never sent (runtime metric values, application source code, credentials and API keys). It also shows the AI providers in fallback order, or "PRIVATE MODE - local AI only".
- Early warning: DriftWatch can show a "trending" tag with a rough "days to the bound" when the daily peak is moving towards the limit. This needs several days of history, so you cannot trigger it in 10 minutes. Explain it, do not force it.

## 6. If something goes wrong

| Problem | Quick fix |
|---|---|
| Docker not running | Start Docker Desktop, wait for "running", repeat the two `docker compose ... up -d` commands. |
| Prometheus targets DOWN or missing | `docker compose -f testbed/sockshop/compose.yaml up -d`, wait 1 minute, refresh :9090/targets. If still down: `docker compose -f testbed/sockshop/compose.yaml restart`. |
| App page does not load | `docker compose ps`; then `docker compose up -d`. Check http://127.0.0.1:8010/health/ready. |
| "The local API key was not accepted." | Hard-refresh the page; the key must match `DRIFTWATCH_API_KEY` in `.env`. |
| AI quota or error | The fallback chain (Groq, then local Ollama) should take over. If not, turn on private mode, or skip AI drafting: use **Edit as new version** and paste a spec by hand. |
| GitHub rate limit | Add `DRIFTWATCH_GITHUB_TOKEN` (read-only) or reuse an already-synced repository. |
| Port busy (8010, 9090, 8079) | Find it with `netstat -ano | findstr :8010`, stop that program or container, start again. |
| Verdict stays SUPPORTED | The load has not reached 200 req/s long enough. Wait, then click **Evaluate now** again. |
| Total failure | Show the verdict history and the evidence report from your dry run. |

## 7. Likely examiner questions

**Why not just use alerts?** Alerts fire on numbers. They do not know why a limit matters. DriftWatch starts from the ADR: it links the number to the decision and the line of text that depends on it, and says "review this decision".

**Why does AI only draft?** AI can misread text or invent limits. So every quote is checked against the ADR, no raw PromQL is written by the model, and a human approves the check. The verdict is deterministic code.

**What if data is missing?** DriftWatch abstains and says UNCERTAIN with a reason: `STALE`, `NO_DATA`, under-covered window, or `SCOPE_NOT_OBSERVED`. "I cannot tell" is a valid answer.

**Is the traffic real?** Yes. It is real k6 load against the real Sock Shop microservices, scraped by real Prometheus. It is a controlled testbed, not production traffic from a company.

**How is it evaluated?** With scripted scenarios (steady, sustained violation, brief spike, outage, wrong scope, stale, early violation) where the truth comes from k6 and the controller log, not from DriftWatch. No final benchmark numbers exist yet; do not claim any.

**Limitations (be honest).** One testbed and a small set of metric families (throughput, errors, latency-style checks). Single local user, no multi-user login, no GitHub App or webhooks (manual sync). Only assumptions that can be measured in Prometheus are covered. A CONTRADICTED verdict means "review", not "the decision was wrong". Early warning needs days of data.
