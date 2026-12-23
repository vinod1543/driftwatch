# DriftWatch experimental recovery

20 December 2026 · Local engineering evaluation · Separate from the locked independent study

**Decision.** Keep the experimental version separate. The freshness-aware policy deserves an unseen evaluation when paired calls are scarce. The existing grouped method remains a strong choice when the body budget is tight. None of these replays establishes general superiority.

## Comparison on saved telemetry

The trial used 7 historical Sock Shop and 8 NGINX engineering windows with controlled read gaps. Each window contains 11 positions with a 5-second step. The independent-run kit, study assignments and frozen evaluator were unchanged. Each policy started with the same uncertain snapshot and an unused budget. A loopback HTTP server reconstructed Prometheus matrix responses from saved archive values and scrape times. Calls and response-body bytes are measured for that serialization. They exclude headers, retention cost and backend work. The original network and data stores were not contacted.

Each table cell gives **correct decisions out of 15**. Remaining windows were uncertain. The last two columns are totals for the 2-call, 4,096-byte cap per window. All 585 combinations of 15 windows, 13 policies and three budgets ran. Every definite decision matched both saved reference labels and passed a separate evidence checker using the observed and purchased readings. This is a small, reused set with shared instrumentation, no new independent labels and no statistical inference.

| Policy | 2 calls, 4,096 B | 6 calls, 16,384 B | 6 calls, 400 B | Calls at first cap | Body B at first cap |
|---|---:|---:|---:|---:|---:|
| Freshness-aware range | 15 | 15 | 9 | 30 | 6,097 |
| Robust range | 14 | 15 | 8 | 30 | 6,097 |
| Both uniform outcomes | 14 | 15 | 9 | 30 | 5,925 |
| Grouped selective | 12 | 15 | 12 | 30 | 3,972 |
| First-to-last gap span | 15 | 15 | 2 | 30 | 8,340 |
| Full window | 15 | 15 | 0 | 30 | 12,570 |
| Coalesced ranges | 11 | 15 | 5 | 30 | 5,886 |
| Minimum-length partition | 15 | 15 | 7 | 30 | 8,340 |
| Greedy cover | 3 | 14 | 3 | 30 | 3,521 |
| Small-grid minimax | 14 | 14 | 3 | 30 | 6,097 |
| Selective single point | 6 | 15 | 6 | 30 | 3,506 |
| Nearest violation | 3 | 14 | 3 | 30 | 3,536 |
| Chronological | 2 | 12 | 2 | 30 | 3,521 |

**Why one case changed.** The first pass is preserved in `artifacts/range-engineering-v1.json`. In `quiet-tail`, the original range planner filled index 8. That satisfied the sampled coverage rule, yet the last scrape was too old. After seeing that failure, I added `range_fresh`. For a stale window where clearing is possible, it reverses the grid to prefer the latest tied optimum, then includes the newest eligible gap. Here it requested only index 10 and V3 confirmed freshness. This follow-up uses the same windows. The other twelve policies reproduced their first-pass summary counts and body bytes. The freshness change is a heuristic and can widen a request. Its 26.9% byte saving relative to span at the first cap is exploratory. At the larger cap, grouped selective also resolved all 15 with 4,683 bytes and 36 calls, compared with 6,097 bytes and 30 calls for the follow-up.

### What was implemented

- `scripts/research/recovery_experimental.py` accepts a frozen window and a read-only archive. A lookup requires a values query and a timestamp query. Before accepting a pair it checks overlapping values and timestamps, including unpaired live timestamps. New points must fit between neighboring accepted scrape times. After each insertion V3 rechecks the entire window. Failed requests count toward the budget. A failed pair contributes no points. Previously accepted points remain intact. A missed slot is removed from eligibility. Only a conflict visible in the retrieved overlap can be detected.
- `range_robust` first tries the shortest range sufficient for every returned sign pattern in the sampled model. `range_both` seeks the shortest range that permits either uniform outcome. If needed they fall back to attainable sign-specific plans, and use a newest-gap fallback when the sampled question is settled but time checks still fail. The planner assumes successful valid returns. It does not predict JSON byte size. Stale or incomplete evidence can still leave a verdict uncertain.
- `coalesce` adapts [object_store range merging](https://docs.rs/object_store/latest/src/object_store/util.rs.html) to join gaps separated by up to one known slot, earliest group first. `greedy_cover` adapts [greedy set cover](https://www.cs.jhu.edu/~mdinitz/classes/ApproxAlgorithms/Spring2024/Lectures/Lecture3/lecture3.pdf) by fetching the slot hitting the most currently unblocked persistence windows. Only a compliant observation actually blocks those windows. These are local adaptations of existing algorithms. No external library or competing product was benchmarked directly.
- `split` covers all eligible points with the minimum total grid length for the remaining request pairs, taking the first interval and replanning. Each cut saves exactly the number of intervening known slots, so choosing the largest holes is optimal for that objective. With one pair it is equivalent to span.
- `minimax` searches every contiguous action and every returned sign pattern. Its cost is action length plus the maximum future cost over those patterns, minimized over actions. It uses zero for sampled decisions and infinity for unresolved terminal states. If no finite action exists the runner uses the conditional range fallback. This exact search is limited to 6 eligible gaps and 64 slots. It optimizes ideal sampled grid length, excluding byte size, raw timing and failed reads.
- The six existing methods call the original recovery module directly. All use the same known exact-mirror assumption in the replay. Method order rotates between windows and budgets. References enter the check after selection. These tests concern retrieval under controlled read gaps. An archive cannot restore a scrape that never existed.

## Faults and network delays

The second pass ran 18 cases on each of the three new range policies. In 51 invalid or unavailable cases the runner accepted zero new readings and retained uncertainty. The three delayed but valid pairs resolved correctly. Each pair had 50 ms of artificial delay on each request and completed in 110–120 ms rounded. Delaying the second response by 3.5 seconds caused the archive client to stop after about 3.01–3.04 seconds with no partial acceptance. The client timeout applies to socket operations. There is no overall wall-clock deadline.

The checks cover HTTP 503 on either request, connection loss, a partial-data warning, malformed JSON, truncated output, duplicate or off-grid readings, empty results, missing timestamps, future, stale or repeated scrapes, a byte cutoff, conflicting values, conflicting timestamps, modest latency and timeout. Separate tests cover an unpaired stamp conflict, a partial response, mixed-sign replanning and an apparent breach that is too short on the raw clock.

## Scale and limits

Three constructed patterns use alternating missing readings, a central missing block covering 75% of the grid, and a four-point breach amid scattered gaps. Coverage is 80%, the grid step is 5 seconds and persistence is 15 seconds. The test ran five repetitions per cell. Planner medians exclude network calls. Peak Python allocations were measured in a separate tracing pass. End-to-end timing includes planning, paired loopback reads and V3 replay from an existing snapshot. Machine load was uncontrolled, so small timing differences have little meaning.

| Points | Scattered planner ms | Central planner ms | Breach planner ms |
|---:|---:|---:|---:|
| 1,000 | 2.82 | 6.04 | 3.26 |
| 2,000 | 6.97 | 10.87 | 8.07 |
| 4,096 | 13.86 | 23.14 | 16.26 |
| 10,000 | 48.03 | 65.27 | 49.32 |
| 50,000 | 203.05 | 274.19 | 218.20 |
| 100,000 | 356.83 | 545.78 | 409.26 |

At 100,000 points, traced peak allocations were approximately 5.0–10.1 MB. The existing evaluator captures at most 4,096 positions for recovery. Larger rows measure planning alone. A regression test checks both sides of that cutoff. There were 450 end-to-end scale attempts across five policies, three sizes through 4,096, three patterns, two byte budgets and five repetitions.

At 4,096 points and two calls with a 1 MiB cap, the freshness-aware median was 202.2 ms on scattered gaps, 198.4 ms on a central gap and 152.4 ms on a breach. It read 115,653, 144,558 and 115,653 bytes respectively. Ordinary span read 192,639, 144,558 and 192,639 bytes. Span was faster on two of these three patterns. **At a 4 KiB cap all three range policies and span abstained on every large-grid attempt.** Grouped selective detected the breach in all 15 low-cap breach attempts. The remaining low-cap grouped attempts exhausted the call budget. Optimizing requested length for a robust decision does not ensure the request fits a byte cap.

## Reproduce locally

The separate ZIP contains program files, a reduced copy of the engineering inputs, both report versions, CSV exports and a SHA-256 manifest. Unzip into a new directory away from the study. Use PowerShell from its root with Python 3.11 or newer. The first two commands select the included sources and run the focused tests. The last runs only local HTTP fixtures and writes a new report. Choose a new output filename each time.

```powershell
$env:PYTHONPATH = (Resolve-Path .\src).Path
python -S -m unittest discover -s tests
python -S -m scripts.research.range_lab my-replay.json
```

In the full project, run the same module with the configured virtual environment. The saved input hashes cover the original engineering JSON files. The ZIP's smaller inputs retain the exact replay fields and labels, dropping unrelated logs and audit material. Its manifest covers those trimmed files. Expect identical comparison verdicts, calls, ranges and body counts with the same Python serialization. Timings and peak allocations vary. Report v2 is the current reproduction target. The earlier report preserves the initial diagnostic pass.

For an authorized archive, the separate entry point is `python -m scripts.research.recovery_experimental --help`. It requires a windows JSONL file, window ID and archive URL. Mirror mode is opt-in and valid only for the same raw sample stream. Never point the experimental runner at an ongoing independent study. The engineering outputs contain no new human study decisions and should stay separate from the manuscript.
