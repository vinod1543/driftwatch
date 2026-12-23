# DriftWatch evidence review · 23 December 2026

**Project team** · Togu Vinod, Gampa Raghini, Naveen and Harsha

[Open the interactive comparison](DriftWatch-comparison.html) · [Local plan](protocol.md) · [Public trace plan](public-protocol.md)

## The question for the guide

When a live architecture check cannot decide because readings are missing, can one paired archive lookup recover the same decision as reading from the first gap to the last while reading fewer bytes?

**Yes, in our complete-archive replay with a 16 KiB response limit.** On public AWS CPU measurements, both approaches correctly resolved the same 561 eligible windows. DriftWatch read 597,757 response bytes, compared with 999,080 for the gap span, a 40.17% reduction. Each used 1,122 HTTP calls. It saved bytes on 379 windows and tied on 182. The median paired saving was 947 bytes. The comparison measures HTTP response bodies read by the client. It says nothing about end-to-end latency, billable traffic, CPU consumption or storage I/O.

## What changed

A decision record might assume that a queue never stays above six pending jobs for 20 seconds. A count of samples can mislead when the actual observation times jitter. A missing reading next to the apparent run can determine whether the violation persisted.

The new method splits a window at known compliant readings. It keeps all missing positions in segments long enough to contain a sustained violation, including possible extensions at either end. It then finds the shortest single interval containing those gaps with enough extra positions to reach coverage. A stale check also includes the newest candidate. Ties favor more recent observations. If the forecast exceeds the byte limit, a narrower heuristic prioritizes complete potential breach windows and then overlap. Only the existing evaluator may return a definite verdict. Archive values and timestamps must arrive together and agree with previously observed data. Historical results never rewrite live verdicts or alerts.

For a window of n positions, the planner uses O(n log n) time and O(n) space. Each segment is scanned once and binary searches find the gap indices. For each possible leftmost gap, the earliest feasible rightmost gap minimizes the interval at that left endpoint. Searching every left gap gives the shortest interval for these conservative requirements. This is a restricted result. A smaller interval may suffice once the hidden values are known. Neither a byte-optimality guarantee nor a guarantee of recovery under missing archive readings follows.

A short segment cannot establish a violation because its grid span is below the rule's persistence. This relies on the evaluator requiring both the grid duration and the raw observed duration. A full mirror must also provide accepted, advancing observations, consistent timestamps, adequate coverage and freshness. A sample count alone cannot establish that the duration test passed.

## Complete mirror results

Each row reports matched eligible windows at two calls and 16 KiB. All four timing-aware rows and gap-span controls settled every eligible window with evidence matching the full reference. Do not pool these groups as independent samples.

| Workload | Eligible | Confirmed breaches | Timing-aware bytes | Gap span bytes | Reduction |
|---|---:|---:|---:|---:|---:|
| Public CPU recordings | 561 | 11 | 597,757 | 999,080 | 40.2% |
| Local PostgreSQL queues | 28 | 10 | 19,248 | 30,872 | 37.7% |
| New generated windows | 148 | 65 | 170,595 | 289,490 | 41.1% |
| Known development cases | 96 | 48 | 44,315 | 75,008 | 40.9% |

The five policies share a backend, approved-rule format and evaluator. The full-window and first-to-last gap controls use ordinary [Prometheus range queries](https://prometheus.io/docs/prometheus/latest/querying/api/#range-queries). Grouped selective is the earlier adjacent-gap policy. Adaptive v2 is our earlier budget-aware alternative. The comparison concerns how a client selects the queried interval. No third-party monitoring product or academic implementation was ranked.

**Public CPU data.** All eight EC2 and two RDS CPU files from [NAB realAWSCloudwatch](https://github.com/numenta/NAB/tree/ea702d75cc2258d9d7dd35ca8e5e2539d71f3140/data/realAWSCloudwatch) were included. The [dataset notes](https://github.com/numenta/NAB/blob/ea702d75cc2258d9d7dd35ca8e5e2539d71f3140/data/README.md) describe their provenance. Of 700 evaluation blocks, four had irregular timestamps and 135 were already decided. The remaining 561 include 550 supported assumptions and only 11 breaches. The rule uses a calibrated threshold, artificial gaps and observation times in place of scrape times. This is historical replay, with no live AWS deployment or anomaly-label comparison.

At the primary cap, Adaptive v2 also resolved 561 using 796,825 bytes. Full retrieval resolved 561 using 1,415,186 bytes. The new method therefore reduced body bytes by 25.0% and 57.8% respectively. Grouped selective used only 153,844 bytes but resolved 10. Scattered gaps saved 51.25% against span, periodic gaps saved 40.36% and continuous gaps saved zero. These subgroups include different windows. Across ten file-level totals the reduction ranged from 38.9% to 43.0%, with only five eligible windows in the smallest file group.

**Local workloads.** One disposable PostgreSQL 17.9 instance produced 372 queue observations from 31 polls of 12 queues. Arithmetic checks verified every arrival, service count and measured depth. One warm-up poll was removed. Eight of the 36 masked windows were already decided. Of the 240 generated cases, 84 were already decided and eight lacked a definite reference. The 96 December 20 development fixtures were already known. The former failure qa-091 now resolves at 640 bytes with positions 10–17, using 604 bytes. Adaptive v2 read 550 bytes and stayed uncertain. The 400-byte test still cannot confirm it with this policy.

## Where the improvement stops

- With 1 KiB, the timing-aware lookup resolved 255 public windows versus 180 for span and 254 for Adaptive v2. At 512 bytes Adaptive v2 resolved 167 versus 162 for timing-aware, including 24 wins and 19 losses against it. The new policy also consumed more response bytes in that setting.
- In the offline incomplete-archive stress test, every third hidden pair starting with the first was removed. The timed method resolved 14 of 28 PostgreSQL windows at 16 KiB. Span and Adaptive v2 each resolved 26. Missing evidence can make a narrow range inadequate for coverage. Use the wider lookup when the archive may be incomplete and the available budget permits it.
- A post-hoc coverage-only control used the shortest interval meeting coverage and the same freshness rule. On the public inputs it resolved 365 of 561, including 4 of 11 breaches. The timing constraint added 808 requested grid positions across these windows and settled all 561. This comparison used ideal subsets of complete observations, without measuring network bytes. On the 180 continuous-gap inputs coverage alone never ruled out a possible persistent violation.
- The 10,900 local attempts and 11,220 public attempts include repeated methods, budgets and sparse replays. No definite output disagreed with the full reference or failed the separate software evidence checker. These checks do not substitute for independent human review or establish a population error rate.
- The initial database collection was interrupted before completion and restarted. Two partial Windows public runs failed with unavailable connections during heavy local TCP use. Two subsequent launches failed during container setup. No partial run contributed results. The successful run used the same Docker network namespace as disposable Prometheus. The local replay was repeated and produced byte-identical attempts CSVs.

## Demonstration

1. Open the offline comparison. At 16 KiB, show the same correct results and fewer bytes. Switch to 1 KiB, then 512 bytes. Point out where the older method wins.
2. Select PostgreSQL queues, 16 KiB, then Missing readings. Explain why a wider request works better on a sparse archive. Show the 24.808-second example.
3. In the app, open an uncertain check with saved evidence under Historical evidence. Pick Timing-aware range or First to last gap and the same response limit. Each click makes a separate real lookup. A distinct historical endpoint must be configured with DRIFTWATCH_ARCHIVE_URL. The existing installation has no separate archive configured. The product defaults to Individual readings. The browser acceptance test uses an isolated temporary account, database and test archive.

## Before writing or submitting

The evidence supports a bounded software evaluation. The group should review the procedure, thresholds, raw attempts, masks and class imbalance, reproduce the results and confirm the target venue's data and AI disclosure requirements. The earlier interpretation manuscript and the locked grouped-versus-span study address different questions. Keep them separate. No author sign-off, independent operator run, blind reviewer decisions, IEEE access, external registration or submission is recorded here.

For a stronger field claim, obtain a justified operating budget and independent deployments with genuine archival gaps. Use a new prospective protocol if assessing timing-aware lookup. The existing [independent kit](../independent-run/START-HERE.md) compares the original grouped policy with span. No study participant or reviewer record has been manufactured. A literature review should distinguish the lookup problem from established [runtime verification over incomplete streams](https://arxiv.org/abs/1909.11593). No priority or worldwide novelty claim is made.

## Reproduction

From the project or evidence ZIP root, use Python 3.13 with the application requirements installed, Docker Desktop and local images prom/prometheus:v3.5.0, postgres:17 and driftwatch-local:0.1.0. Use fresh output paths. The public replay downloads ten pinned CSVs to an ignored cache. Compare their hashes with public/files.csv. Source hashes and the exact Prometheus image ID are in the receipts. Preserve the original frozen protocol file bytes.

```powershell
$env:PYTHONPATH="src"
python -m pip install -r requirements-app.lock
docker build -t driftwatch-local:0.1.0 .
python -m unittest discover -s tests -p test_timed_range.py
python -m scripts.research.timed_lab artifacts/local-recheck
python -m scripts.research.timed_public artifacts/public-recheck
python -m scripts.research.timed_ablation artifacts/local-recheck artifacts/public-recheck artifacts/coverage-recheck.csv
python -m scripts.research.timed_report artifacts/local-recheck artifacts/public-recheck artifacts/review.html
```

The interactive report is specific to this experiment. The PostgreSQL recording can be repeated separately with `python -m scripts.research.timed_capture artifacts/new-ledger.json` followed by `python -m scripts.research.timed_lab artifacts/new-local --capture artifacts/new-ledger.json`. Fresh timing may change outcomes. The browser test additionally needs a locally built web/dist, Playwright, Edge and loopback port 5173 free. Run `python -m scripts.research.timed_smoke` from the repository root.
