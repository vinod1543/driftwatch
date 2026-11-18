# Audit guide: how to fill in the audit sheet

**Time needed:** about 30–45 minutes for about 50 rows.
**File:** `data/benchmark/audit_sheet.csv`. Open it in Excel or Google Sheets.
**Why this matters:** two AI models chose which assumptions go into the experiment. Your answers check whether they chose well. This is the **human check** in the paper. Answer honestly; you are not being tested, the AIs are.

---

## The rules

1. **Do not look at the AI answers.** The sheet deliberately hides them. Judge each row yourself.
2. **Answer each row on its own.** Don't try to be consistent with earlier rows; just judge the sentence in front of you.
3. **When unsure, answer `no`,** and write a few words in `notes`.
4. Use only `yes` or `no` in Q1–Q4, and one letter in Q5.
5. **Save as CSV** when done. Keep the file name.

Each row has a `quote`, a sentence copied word for word from a real ADR (Architecture Decision Record), written by a real software team about their own project.

---

## The 5 questions

### Q1_own_system: is it about the team's OWN system?
- `yes`: it talks about the software the team builds or runs.
  *Example: "Our API will only get a few requests per minute."*
- `no`: it compares tools or libraries, or it's about people or vendors.
  *Example: "Yarn is only slightly faster than NPM."* (about tools)
  *Example: "The team already knows Python."* (about people)

### Q2_running_system: is it about the system WHILE IT IS RUNNING for users?
- `yes`: it concerns live use: traffic, speed, failures in operation.
  *Example: "Traffic spikes will hit all components at the same time."*
- `no`: it's about building, testing, CI, a one-time migration, or plans only.
  *Example: "Installing Chrome in CI test runners does not take long."* (test time)

### Q3_visible_in_metrics: could you SEE it in monitoring numbers?
Imagine a dashboard showing **requests per second**, **response time** and **error rate**.
- `yes`: those numbers could show whether it's true or false.
  *Example: "Very few users will use this service."* (requests per second shows it)
- `no`: no such number could show it.
  *Example: "This design is easier to maintain."*

### Q4_expected_limit: does it express an expected LIMIT or level?
Does the sentence say, or clearly imply, something like "traffic stays low", "it rarely fails", "it responds quickly", which a monitor could watch for being broken?
- `yes`: *"There are no real users of the service yet"* (implies traffic is near zero).
- `yes`: *"Errors could stop the scheduler"* (implies errors are expected to be rare).
- `no`: *"We get more throughput by using the new service"* (a benefit, not an expected level).

### Q5_type: which kind of number? Write ONE letter:
- `T` = **traffic**: amount of requests or users or load.
- `L` = **latency**: speed or response time or delays.
- `E` = **errors**: failures or availability or crashes.
- `N` = **none** of these.

---

## A fully worked example

| quote | Q1 | Q2 | Q3 | Q4 | Q5 | notes |
|---|---|---|---|---|---|---|
| "as there are no real users of the service there is less risk to migrating the service now" | yes | yes | yes | yes | T | implies near-zero traffic now |
| "Yarn only has a negligible performance advantage over NPM." | no | no | no | no | N | compares tools |

---

## Later: the re-check (about 2 weeks from now)

I'll give you the **same rows in a new order**, with your old answers hidden, and you answer again. This measures how consistent one person is (test-retest), which the paper reports honestly as a single-person check. Please don't keep a copy of your first answers to look at.
