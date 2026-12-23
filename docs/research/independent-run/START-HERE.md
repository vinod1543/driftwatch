# DriftWatch Independent Run Kit

**Status — ready for rehearsal. No independent observations or reviewer decisions are included.**

Unzip the package to a private local directory. For a quick look, open `practice/reviewer_a.html` directly in Edge, Chrome or Firefox. It contains two software examples and no answers. The operator needs Python 3.11 or later. No pip installs, cloud accounts or Docker are needed for rehearsal.

## First five minutes

From the unzipped directory in PowerShell, run the following command. It creates a new private practice folder using a temporary loopback archive. The archive closes automatically. Choose a new folder name for each rehearsal.

```powershell
python scripts/research/rehearse_recovery.py practice01
```

Alternatively run `.\Practice.ps1` if local script execution is allowed. Open the two HTML files in `practice01/session` separately. Practice answers should never be submitted as study ratings. To exercise the full process, use the reconciliation commands below with `practice01/session` in place of `run01` and the exported practice JSON files. Rehearsal reports suppress the sign test.

## Who does what

Assign the four roles before collection. The named team is Togu Vinod, Gampa Raghini, Naveen and Harsha. The team and guide should decide the roles based on who has seen the methods and data. Use outside reviewers if team members cannot judge the evidence blind. No assignments or approvals are assumed.

| Role | Keeps or receives | Returns |
|---|---|---|
| Operator | Private source files, approvals, endpoints, immutable archive and execution logs | Receipts and separately distributed review packets |
| Reviewer A | Only the assigned HTML and reviewer card | Their final JSON |
| Reviewer B | Only their own HTML and reviewer card | Their final JSON |
| Adjudicator | A separate packet for disputed windows only | Independent final JSON for those cases |

The guide should retain a dated copy of the plan and receipts outside the operator's writable directory. Keep role identities separately from the coded records. Having distinct codes cannot prove independence. Packet contents can reveal service identity through approved rule text, metric names and labels. Remove sensitive content before locking a study.

## Before a real run

1. Confirm the venue's current [publication requirements](https://itegam-jetia.org/journal/index.php/jetia/en/generative-ai-usage-policy/index), institutional approvals, data permissions, how assistance will be disclosed, and whether these tools are eligible. The kit cannot certify any of these.
2. Select previously unseen services and a deployment operator with access to an independent witness and client ledger. Keep previously inspected Docker cases out of the confirmation set. Define the sampling unit, budget rationale, exclusion and safety rules, meaningful gain and fixed stopping rule with the guide. Use the operator's actual approved specification. The template contains illustrative numbers only.
3. Copy `plan.template.json` to `plan.json` and `endpoints.template.json` to `endpoints.json`. Complete the fields described in [the data contract](DATA-CONTRACT.md). Set mode to `prospective` only for authorized future windows. Use `collector` for live acquisition or `external` for a separate operator's prearranged instrumentation. All timestamps must be in Unix seconds.
4. Use a clean folder for each run. Keep endpoint details, all originals and `private/` restricted. The current package is an operator tool. Do not give the full ZIP to blinded reviewers.

## Lock before observation

```powershell
python scripts/research/independent_recovery.py lock run01 plan.json
```

The command records plan fields, source file hashes, time and a receipt. Preserve that receipt externally before the first measurement. A local hash detects changes relative to a trusted copy. It cannot authenticate the operator or provide registration. Changes require a new lock and a recorded reason.

## Collect and compare

**Live collector path.** Start before the earliest window. The collector reads authorized, operator-provided Prometheus endpoints. It does not create traffic, inject failures, or write to those services. The separate client ledger is supplied by the independent operator in the matching unit and scope. Keep its original source files.

```powershell
python scripts/research/collect_replication.py capture run01 endpoints.json
python scripts/research/collect_replication.py join run01 ledger.jsonl
python scripts/research/independent_recovery.py run run01 run01/observations.jsonl endpoints.json
```

**External instrumentation path.** Use the next command in place of those three when the locked intake is `external`. Supply all planned observations together, using the JSONL contract. The operator is responsible for collection times and provenance.

```powershell
python scripts/research/independent_recovery.py run run01 observations.jsonl endpoints.json
```

The program checks the roster, runs paired policies in the recorded randomized order and records each attempt. It separately checks the purchased readings against the retained window. Record failures and deviations, including incomplete collection. Never silently replace missing cases. If a run is interrupted, keep its partial records and follow the predeclared failure rule. Commands refuse to overwrite a previous run.

## Collect independent judgments

Privately distribute only `run01/reviewer_a.html` to A and `run01/reviewer_b.html` to B, each with [the reviewer card](reviewer-guide.md). Do not share the plans, results, practice answers or mapping. Each packet has separate tokens and a randomized case order. The operator should record who performed each review and when.

Use the actual filenames in place of A.json and B.json. The export button produces a file ending in `-review.json`. Progress files are rejected.

```powershell
python scripts/research/independent_recovery.py reconcile run01 A.json B.json
```

For **zero disputes**, run the next command.

```powershell
python scripts/research/independent_recovery.py score run01
```

For **one or more disputes**, give only `run01/adjudicator.html` and the reviewer card to a separate adjudicator. Once their final file is returned, use the following command instead.

```powershell
python scripts/research/independent_recovery.py score run01 --decision C.json
```

The report is `run01/private/report.json`. Preserve `reviews.json`, the original exports and any adjudication. Review the scored cases and protocol deviations with the guide. The software does not publish, contact anyone, assert authorship or authorize use in a paper.

## Verify the installation

```powershell
python -m unittest discover -s tests -p test_independent_recovery.py
python scripts/research/recovery_power.py
```

The first command uses software fixtures, including a simulated clock for a collector test. The second gives design sensitivities under assumed win and tie probabilities. Neither command collects human evidence.
