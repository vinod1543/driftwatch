# Facilitating independent ratings

**No completed reviews are included.** The unit in the new study is a document excerpt. The earlier audit uses a selected passage. Keep the studies separate.

## Before rating

1. Confirm the institutional process with the supervisor before recruitment. Invite two independent adult reviewers familiar with software architecture who have not inspected the predictions, benchmark labels or this project's results. Use a third independent person to resolve disagreements if possible. Anyone who has seen the answers should disclose this and avoid serving as a blind reviewer.
2. Give each reviewer a copy of [the instructions](REVIEWERS.md) with the study details below completed privately. Use an approved consent process. Do not include names or consent records in a rating CSV. Tell reviewers about the time commitment, breaks, confidentiality, publication in aggregate, withdrawal deadlines and storage location. Avoid collecting responses in this synced repository.
3. Give each person only their [first](review/reviewer_1.csv) or [second](review/reviewer_2.csv) blank form. Provide supervised access to the local [excerpt reader](../../../artifacts/heldout/reader.html). No AI predictions appear in these files. The reader contains third-party material. Keep it local and exclude it from public archives. To make a fresh copy on another study laptop, run the command below at the repository root. It uses cached documents or checksums the pinned downloads against the manifest. Use a new output filename.

~~~powershell
.\.venv\Scripts\python.exe scripts/research/heldout_review.py --reader "$env:TEMP\adr-excerpts.html"
~~~

## Private information to give each reviewer

| Item | Complete before recruitment |
|---|---|
| Institution, study lead and contact | ________________________ |
| Independent contact for concerns | ________________________ |
| Assigned reviewer code | ________________________ |
| People with data access and storage location | ________________________ |
| How to withdraw and deadline | ________________________ |
| Planned deletion date | ________________________ |
| Compensation, if any | ________________________ |

Suggested consent wording for supervisor review

> I am at least 18. I have read the information about rating architecture decisions, understand what will be recorded, know how to stop or withdraw, and have had my questions answered. I voluntarily agree to participate and to the use of my coded responses for this study.

## Score after both responses arrive

Point the following commands at private completed copies. Keep originals unchanged. Compare before showing either person the other's responses. The tool checks the document IDs, excerpt lengths, completeness, allowed families and normalized positive quote matches. A quoted match cannot validate the reason given.

~~~powershell
$private = "D:\StudyPrivate\reviews"
.\.venv\Scripts\python.exe scripts/research/heldout_review.py --compare "$private\reviewer_1.csv" "$private\reviewer_2.csv"
~~~

Report raw agreement, positive counts and Cohen's kappa for the yes/no decision. Kappa is undefined when chance agreement is one. Inspect family, quote and reason differences even on agreeing rows. Resolve disagreements without seeing model predictions. Preserve rationales in a separate private log. Save one final row per document in a new consensus CSV with the same columns. If a disagreement is unresolved, report it and postpone scoring.

~~~powershell
.\.venv\Scripts\python.exe scripts/research/heldout_review.py --consensus "$private\consensus.csv"
~~~

This computes document-level precision, recall and confusion counts separately for the original screen and exploratory pass. Positive means at least one traceable candidate assigned to runtime. A parsed document with no such candidate is counted as negative, including invalid category results or abstentions. Parsing failures are shown separately. Report those outcomes alongside invalid category counts. Empty denominators return null. Document-level detection cannot establish that the same quote, family or threshold was selected.

## Earlier 67-passage audit

Separately use the [original passage instructions and sheets](../independent_review/README.md). Tell reviewers the separate workload before seeking their agreement. Allow additional sessions and breaks. Preserve their original forms and resolve differences privately. From the project root, use the paths to the two completed passage forms.

~~~powershell
.\.venv\Scripts\python.exe scripts/research/audit_grounding.py --compare "$private\passage_1.csv" "$private\passage_2.csv"
~~~
