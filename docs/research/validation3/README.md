# DriftWatch report study | Facilitator guide

**[Open the practice version](packets/practice.html)** on a laptop. It takes you through the cases without exporting a response. The numbered files work offline and contain their own data. No server, Docker or GitHub account is needed by participants.

## Before recruiting

1. Review the [plan and amendment](PROTOCOL.md) with your guide. Confirm your institution's research process, required approvals, eligibility, number of participants, exclusion rules, secure transfer method and retention dates. The package does not confer approval.
2. Fill in the first section of [the information sheet](INFORMATION.txt) privately. Keep names, contact lists and responses outside this repository and personal cloud sync. Treat the responses as confidential. Email and messaging accounts can identify participants.
3. Use [the invitation](INVITE.txt) for adults with basic service monitoring knowledge who have not seen the cases or results. The proposed 16 slots are a feasibility target, with four slots per sequence. Allow 25–35 minutes as an estimate. Record aggregate technical failures, withdrawals and actual duration before planning a larger study.

## What to send

Download [the 16 individual files](packets/individual-packets.zip) and unpack them **yourself**. Give one person the completed information sheet and [study-001.html](packets/study-001.html). Give the next person the sheet and [study-002.html](packets/study-002.html), continuing in order. Use each slot once even after withdrawal. Keep the full ZIP, practice version, answer keys and [source data](packets/facilitator-data.zip) with the facilitator. No participant needs to install anything.

Send this message with the two files using the approved private channel.

> Thanks for helping! Please read the attached study information first and ask me any questions. If you decide to take part, save the HTML file to your laptop and open it in Edge or another desktop browser. There are 12 cases, with breaks between them. Please work independently and do not reload the page. At the end you can download your response and send just the JSON file back privately using the method on the information sheet. Keep your study number for withdrawal. You can stop at any time.

If the institution blocks HTML attachments, arrange an approved transfer method or a supervised study laptop. A browser preview inside a messaging app may disable scripts. Use a desktop browser. Each packet contains only its assigned reports. Someone inspecting the HTML can see future cases. This is a voluntary study with self-reported, unproctored timing. The packet hash checks consistency with the stored cases and does not authenticate a person or prevent tampering. Request no live credentials.

## Tasks and scoring

Both conditions show the same chart format, full evidence table, decision policy, and answer choices. Each person encounters every workload once. Each workload appears under both conditions across participants. The **Alert history** report uses Prometheus rule outcomes including raw coverage. **Decision review** gives the DriftWatch verdict and reason. Participants interpret preconfigured summaries. This tests the value of the explanation and report format. It does not evaluate setup, general developer productivity, the entire Prometheus UI or automatic assumption extraction.

Each condition has three recorded Sock Shop traces, two simulated controls and one measured cache comparison. A participant answers whether the design claim is supported, contradicted or uncertain, identifies the evidence pattern or reduction, and rates confidence from 1 to 5. Exact task order comes from the offline packet. There is no correctness feedback. The case timer includes reading and interruptions, excluding between-case breaks.

Run the following from the repository root, replacing the example path with the approved private folder containing only completed JSON exports.

~~~powershell
.\.venv\Scripts\python.exe scripts/research/report_study.py --analyse "D:\StudyPrivate\reports"
~~~

Inspect the per-slot output privately. Report participant count and sequence counts, median per condition, and median within-person difference (Decision review minus Alert history). The primary measure is verdicts correct out of five time-series cases per condition. Secondary measures include evidence correct, both correct, time-series seconds, mean confidence and the three recorded verdicts alone. The cache verdict, evidence and time are separate. Higher accuracy and lower time are desirable. Report both together. Do not pool with [the earlier configuration study](../validation2/STUDY.md). Keep the independent [ADR rating study](../validation2/REVIEW_SETUP.md) separate too.

A participant can stop without sharing. The page clears in-memory answers on withdrawal. The participant must delete downloaded copies separately. After a response is transferred, the facilitator handles withdrawals by study number according to the information sheet. Retain only the approved data and publish aggregate results.

## Rebuild and verify

Use Python with the project environment. Use a fresh directory when rebuilding. Keep the original files fixed once distribution begins. A different packet version or duplicate slot is rejected. Complete packets and responses must stay paired with their generator and dataset.

~~~powershell
.\.venv\Scripts\python.exe scripts/research/report_study.py --build artifacts/report-repeat --count 16
.\.venv\Scripts\python.exe scripts/research/report_smoke.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_report_study.py
~~~

The smoke test uses Playwright and Edge with disposable test responses. See [monitoring replay results](RESULTS.md) for machine measurements and limitations. No real participant results are included.
