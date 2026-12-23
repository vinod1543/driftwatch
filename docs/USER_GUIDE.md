# DriftWatch: the app explained, page by page

This explains every part of the DriftWatch website in simple words, so you can use it yourself and explain it to others. The app also has a **Help & guide** page with the same explanations.

---

## 1. DriftWatch in one minute

**The problem.** When a software team makes a big technical decision, it writes it down in a short document called an **ADR** (Architecture Decision Record). Every decision is based on **assumptions**, for example *"our website will get fewer than 100 requests per second"*.

Systems change. Traffic grows. An assumption that was true last year quietly becomes false, and nobody notices, because nobody re-reads old decisions.

**What DriftWatch does.**
1. It reads the ADRs from GitHub.
2. AI finds the assumptions inside them.
3. A person turns an assumption into a **check**: what to measure, the limit, and for how long.
4. DriftWatch measures the live system on a schedule (using Prometheus, a monitoring tool) and gives one of three answers:

| Answer | Paper word | Meaning |
|---|---|---|
| ✓ **Still true** | SUPPORTED | The live numbers show the assumption still holds. |
| ✕ **Broken** | CONTRADICTED | The limit was crossed for long enough. Review the decision. |
| ? **Can't tell** | UNCERTAIN | Data is missing, too old or too thin, so DriftWatch refuses to guess. |

**The key idea to say out loud:** *AI only suggests. A person approves every check. The final answer is computed by plain code, not by AI, and the measured numbers are never sent to AI.*

---

## 2. Before signing in

### Landing page (the first screen)
The public front page. It explains the product: the problem, the four steps, the three answers, and why it can be trusted. The **Get started** button (first time) or **Sign in** button takes you inside.

### Create your account (first time only)
The very first person to open DriftWatch creates the **owner account**: name, email and password. After that, this screen never appears again; everyone else signs in.

### Sign in
Email and password. After 5 wrong passwords, that email has to wait 10 minutes (protection against password guessing).

> **Why there is no API key any more:** a client would never have the secret key from the server's `.env` file. Real products use accounts and passwords, so DriftWatch does too. The API key still exists only for scripts and automated tests.

---

## 3. Inside the app: the menu on the left

### Home
The overview, the first thing you see after signing in.
- **Getting started checklist.** Appears only while setup is unfinished: (1) connect a repository, (2) pick an assumption, (3) approve a check. Each step has a button that takes you there.
- **Four tiles.** How many assumptions are *Broken*, *Can't tell*, *Still true*, and *Not checked yet*. Click a tile to see that list.
- **Needs your attention.** The newest alerts (changes of answer). "Mark as seen" hides one.
- **Your assumptions.** Cards for each watched assumption, the most urgent first.

### Decisions
Where assumptions come from. It is a 3-step page:
- **Step 1: Your repositories.** Type a GitHub repository (e.g. `Abelaa/pcmt`) and click **Connect**. DriftWatch finds the ADR files. **Check for updates** fetches the newest version from GitHub. Access is read-only; DriftWatch never changes the repository.
- **Step 2: Decision records.** The list of ADRs found. Tags show *New*, *Changed* or *No changes* since the last check. Click one to open it.
- **Step 3: Assumptions in the ADR.** Two tabs:
  - **Written in the decision.** AI found these sentences. Each one is an **exact quote**, and DriftWatch double-checks it word-for-word against the file (✓ *Found word-for-word*). There is a link to that line on GitHub. AI suggestions that are not in the file are rejected.
  - **Hidden assumptions (AI-spotted).** Assumptions the ADR does not say, but depends on. Each is tied to a real passage. These are only suggestions; a person decides.
  - Tags on each card: **About live system behaviour** (traffic, speed, errors: these can be measured) or e.g. *About people or the organisation* (cannot be measured automatically).
  - **Watch this assumption** asks two things: the **service** (which part of the system, e.g. `front-end`) and the **environment** (`prod` = the live system). Then **Add to my assumptions**.

### Assumptions
The list of everything being watched, with filters (All / Broken / Can't tell / Still true / Not checked yet) and a search box. **+ Add one by hand** is for an assumption that is not in GitHub.

### One assumption's page (click any assumption)
This is the most important page. The bar at the top shows three steps:

**Step 1. Set up how to check it.** Choose one of three paths.
- **Guided setup.** Select a quantity and a measurement seen for this service and environment in the last hour. Enter a limit and explain why it represents your assumption. Enter an error percentage as 1 for 1% and a response time in milliseconds. Review the converted ratio or seconds in the draft. If you need a particular route, use a manual check with the extra label.
- **Let AI suggest a check.** The app checks for a single matching bound in the assumption or operator notes. If it cannot verify the limit or scope, use guided setup. Confirm that the measurement represents the decision before approving.
- **Write it myself.** A short form: what kind of number, the limit, the service, how long the limit must be crossed, and how far back to look. **Advanced** lets an expert edit the raw technical form (JSON).

**Step 2: Review and approve.** The check is shown as one plain sentence, e.g.
*"The number of requests per second of the front-end service in prod must stay at or below 100 requests/s. It only counts as broken if the limit is crossed for 2 minutes in a row."*
You choose how often to check (every minute, hour, day or week), tick *"I have read this check…"*, and click **Approve**. Your name is recorded as the approver.

**Step 3: Watching.** Now you see:
- **The status card.** The big answer, the reason in plain words, the highest value measured against the limit, and **Check now** to run it immediately.
- **What should you do?** Recommendations. E.g. *"Assumption broken: review the decision"*, or *"Too few measurements: check the monitoring"*. Click **Evidence** for the numbers.
- **How it's checked.** The approved check in plain words, who approved it, the schedule, and **Change the check** (makes a new version you approve again). **Show technical details** lists every setting with an explanation.
- **History.** Every check run: when, the answer, what happened, the highest value, and how much data was available.
- **Evidence report** (top right). Downloads a file with everything: the assumption, the check, and the numbers.
- **Version history.** Every version of the check: who wrote it (a person or AI) and who approved it.
- **Record a review.** Save a decision and explanation beside a particular verdict. Replacing the running check preserves earlier reviews. Recording a review leaves the source ADR and the monitor unchanged.

### Alerts
Every time an answer **changed** (e.g. Still true → Broken). The red number in the menu shows unseen alerts. **Mark as seen** only hides the alert; it changes nothing else.

### Help & guide
The in-app version of this document: what DriftWatch is, a step-by-step first check, what each page is for, a glossary of every word, and common questions.

### Settings
- **Your account.** Your name and email; change your password.
- **Team.** Add a teammate (name, email, starting password). Everyone sees the same data.
- **AI and privacy.** Which AI services are used (Gemini → Groq → local Ollama: if one fails, the next is tried), what is sent to AI (ADR text, assumption text, metric *names*), and what is **never** sent (the measured values, source code, passwords and keys).
- **Advanced → Research tools.** The tools used for the paper's evaluation (local Git imports, source review). Normal users never need them.

---

## 4. Words you may be asked about

| Word | Simple meaning |
|---|---|
| ADR | A short document recording a technical decision and why it was made. |
| Assumption | Something a decision takes for granted. |
| Check | The measurable version of an assumption: what, limit, how long. |
| Service | One part of the system (front-end, catalogue, payment…). |
| Environment | Where it runs: `prod` = live system, `staging` = test copy. |
| Prometheus | The monitoring tool that stores the live measurements. |
| Counts as broken after | The limit must be crossed this long in a row; short spikes are ignored. |
| Look-back window | How much recent history each check reads (e.g. last 10 minutes). |
| Data available (coverage) | Share of the window that has measurements. Below 80% → "Can't tell". |
| Stale | The newest measurement is too old to trust. |
| Early warning | If the daily peak keeps rising towards the limit, DriftWatch estimates the days left (needs several days of data). |

---

## 5. Likely questions from your guide, with short answers

- **"Is the AI deciding?"** No. AI only drafts. A person approves every check, and the verdict is fixed code: the same numbers always give the same answer.
- **"Why 'Can't tell'? Isn't that a failure?"** No, it is a feature. Wrong confident answers are worse than an honest "I can't tell". The paper measures exactly this.
- **"What if the AI invents a quote?"** Every quote is checked word-for-word against the ADR file. If it is not there, it is rejected and cannot be tracked.
- **"Is the traffic real?"** Yes: real k6 load against the real Sock Shop microservices, measured by real Prometheus. It is a controlled test system, not a company's production traffic.
- **"Is it secure?"** Accounts with hashed passwords (scrypt), secure sign-in cookies, read-only GitHub access, and measured values never leave the machine.
- **"Limitations?"** One test system; only assumptions measurable in Prometheus (traffic, errors, speed); GitHub sync is manual or hourly, not instant; early warning needs days of data.
