# Developer study | Facilitator guide

**Ready for a supervised pilot. No human responses have been collected.** Keep this file and the source code with the facilitator. Give participants the [information sheet](PARTICIPANT.md) and the local study screen. For the separate document review, see [reviewer instructions](REVIEWERS.md).

## Before inviting anyone

Confirm the institutional review process with the supervisor, including required permissions, how to record consent and where to store data. Complete the contact, withdrawal and deletion details on a copy of the information sheet. Give people time to read it and ask questions. Use the approved data handling plan. This package does not establish ethics approval.

Suggested invitation

> We are looking for adult developers or software engineering students familiar with basic service metrics for a voluntary 20-minute study of architecture review. You will use two ways of checking a service assumption against simulated measurements. We record completion times, answers and confidence. You may stop at any point. Your decision has no effect on grades or working relationships. Please contact the study facilitator privately if interested.

Recruit people who did not author DriftWatch or see the task keys. Avoid recruiting anyone who may feel obliged to participate. Use 16 slots as a practical pilot target, four per sequence, subject to supervisor review. This is a feasibility target without a power calculation. Decide on target and stopping rules before enrolment. Log aggregate declines, withdrawals and technical failures separately without personal details. Do not stop based on the direction of the results.

## Set up on the study laptop

Use a clean local environment with Python 3.11+, the project app and dev extras, Node and Edge. From the repository root in PowerShell, install dependencies if needed and build the real frontend.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[app,dev]"
npm --prefix web ci
npm --prefix web run build
.\.venv\Scripts\python.exe scripts/research/study_smoke.py
```

The last command runs two automated checks with temporary responses. Run it before study day. It needs port 8010 free. The normal DriftWatch app must be off that port. Docker, a personal login, live telemetry and model access are unnecessary for the participant session. Keep the screen size, browser zoom and input devices consistent. Use a desktop browser with space for two panes.

For each person, start a **new process** and a **new private browser window**. Open [the study](http://127.0.0.1:8010/study) on this laptop. Start at slot 1 and advance to the next unused slot after each allocation, including withdrawals. Do not reuse a participant's browser session.

```powershell
.\.venv\Scripts\python.exe scripts/research/developer_study.py --slot 1
```

| Slot in each group of four | First three tasks | Last three tasks |
| -------------------------- | ----------------- | ---------------- |
| 1                          | Manual A          | DriftWatch B     |
| 2                          | DriftWatch B      | Manual A         |
| 3                          | Manual B          | DriftWatch A     |
| 4                          | DriftWatch A      | Manual B         |

## During and after a session

1. Read the information sheet with the participant. Explain the contact and withdrawal process. If they decline, end the session. Let the participant operate the consent checkbox themselves.
2. Say “Work independently. Use the rules on the screen. Take a break between tasks if you want. I can help with a technical failure but cannot advise on a metric or verdict.” Give no correctness feedback. Do not screen-record or copy participant text.
3. Each timed task starts when the participant opens it. The manual condition supplies a table of the two derived rates at the same timestamps. The assisted condition supplies the same type of data through the real guided setup, approval and check interface. Use the provided generic rationale. Timings include navigation and approval. Participants can stop without completing the tasks.
4. If the participant chooses to share the completed JSON export, give them their slot number for withdrawal. Store the file in an approved, restricted folder outside this repository and cloud sync. Clear any temporary downloaded copies. A user who declines can use **Stop and discard**. This clears in-memory answers and blocks further access. Manually delete downloaded copies if already saved.
5. Close all private windows, stop the server with Ctrl+C and wait for the process to exit. Normal shutdown removes the disposable database, which can include the guided settings and rationale. After an abnormal exit check the temporary workspace for residual files. A withdrawal after transfer requires the facilitator to remove the relevant export before the stated deadline.
6. If a technical interruption prevents completion, stop and document the failure in aggregate. Avoid retrying partial sessions as fresh independent participants. Debrief the participant privately and provide a contact for questions.

## Analysis after collection

Point the command at the approved folder containing only final, consented developer JSON files. Keep the printed per-slot breakdown private.

```powershell
.\.venv\Scripts\python.exe scripts/research/developer_study.py --analyse "D:\StudyPrivate\developer"
```

The primary outcome is the number of tasks with **both a correct check configuration and a correct verdict** per person per condition, from zero to three. Manual tasks fix the comparator, scope and timing, so only counter and limit require input. The assisted score also checks the approved comparator, aggregation, scope and timing. Report individual paired differences privately and the median paired difference publicly, always assisted minus manual. Secondary measures are total elapsed seconds, verdicts, configurations and mean confidence per condition. Lower time is faster. Report time alongside accuracy and include failures, withdrawals and achieved sequence counts. Avoid treating six answers from one developer as six participants.

This pilot compares an interpreted rate table with a guided setup workflow on synthetic capacity tasks. The tasks share a fixed policy and use distinct cases in each condition. Order, familiarity, asymmetric setup work and the absence of real operational pressure limit transfer. It cannot establish broad developer productivity, long-term alert usefulness, superiority over configured monitoring products or the accuracy of automatic ADR extraction.
