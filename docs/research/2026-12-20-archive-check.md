# DriftWatch archive recovery | Docker validation

20 December 2026 · Internal engineering record · Separate from the manuscript

**Decision.** Keep the approved-check workflow and the historical review feature. Retain ordinary range retrieval as a serious competitor. The implementation can resolve some monitoring gaps cheaply. Its strongest alternative depends on which cost is scarce. A response byte, an HTTP request and a raw sample processed by the store have different costs.

## What was actually checked

The 63 frozen windows span 18 November 2026 UTC. The earliest retained block on the running testbed started on 19 November at 12:00 UTC. A query for the Sock Shop target health series over the older period returned an empty vector. The 19 eligible historical windows therefore remain unverified against a separate archive.

I ran a separate Docker project with a new Sock Shop catalogue, database and two Prometheus 3.5.0 servers. The primary scraped the service once per second and sent the same samples to the archive via remote write. The archive also independently scraped the service under a different job label. Each recovery policy could see only the original partial window and its own paid lookups of the primary series. The verifier compared the primary and archived values and raw timestamps at all 11 grid points. The second scraper and the client log provided two separate checks on the answer.

- The rule limits successful catalogue reads to 5 requests/s over a rolling 10-second rate window. Persistence is 15 seconds. Each 50-second assessment has 11 slots spaced 5 seconds apart, a 70% minimum coverage and a 7-second freshness limit.
- Each minute starts with 10 seconds of warm-up. The client logs actual successful HTTP response times. The verifier independently counts completions in each 10-second interval. Low and high traffic targets are 2 and 9 requests/s.
- The collector deliberately skips specified **reads**. The service and both scrapers keep running. These cases exercise gaps in a reader with a functioning archive. They cannot show that a failed scrape can be reconstructed.
- The independent checker enumerates missing signs for a possible hidden breach and separately tests elapsed time on the raw scrape clock. A conventional Prometheus baseline uses a duration alert, value and raw timestamp counts, and freshness. Its expected alerts were tested with the actual promtool binary.
- Cost counts all attempted lookups and response body bytes consumed across the windows. Headers, storage work, reference verification and initial monitoring are excluded. All decisions apply to sampled readings. Two scrapers can still share defects in the same service instrumentation.

## Initial four windows

The initial check included 1,131 client completions. Both the independent scraper and client log identified two sustained breaches and two compliant windows. No policy was given these labels. For each cell in the first two columns, the denominator includes all four windows. An abstention contributes no correct resolution.

| Method | Correct at 2 requests and 4 KiB per window | Correct at 6 requests and 16 KiB per window | Total requests at larger budget | Body bytes at larger budget |
|---|---:|---:|---:|---:|
| V2 without archive | 0/4 | 0/4 | 0 | 0 |
| V3 without archive | 0/4 | 0/4 | 0 | 0 |
| Guarded Prometheus without archive | 0/4 | 0/4 | 0 | 0 |
| Earliest gap first | 0/4 | 4/4 | 22 | 2,531 |
| Nearest breach first | 1/4 | 4/4 | 18 | 2,072 |
| Selective | 3/4 | 4/4 | 10 | 1,137 |
| Full window | 4/4 | 4/4 | 8 | 3,272 |

V2 and V3 abstained throughout. The conventional alerts gave two false assurances and two abstentions. The archive methods made no false definite decisions. With the larger allowance, selective lookup reduced the body size by 65.3% against full retrieval while using 25% more requests. With only two requests, full retrieval answered one additional case. These totals describe four deliberately chosen checks on one service.

### Checks added after inspecting the first run

1. **Start-of-window bias.** At the first grid point the latest scrape was just before the window, so reading it again could never help in this mirrored store. Removing those wasted initial pairs from the recorded sequences reduces chronological to 14 requests and 1,613 bytes, and nearest to 12 requests and 1,375 bytes. Selective stays at 10 and 1,137. At one useful pair, the counts become 1, 2 and 3 correct respectively. This calculation uses observed prefixes and the exact measured cost of each skipped pair.
2. **One range across the gaps.** Querying from the first missed read through the last used 8 requests and 1,847 bytes. All four answers were correct. This is a stronger cost comparator than reading the entire window.
3. **Grouped selective lookup.** If it is impossible for one additional observation to justify either answer, fetch neighboring gaps in the same range. The minimum number needed to support an assumption is at least the larger of the coverage deficit and the minimum compliant set. A contradiction needs at least the minimum breach set. Use the smaller feasible bound, restrict the range to adjacent missing slots and recheck raw timing. On the same four windows the experimental variant used 8 requests and 963 bytes, answering all four correctly. These cases informed its design. The application default remains the original selective method.

## Follow-up on fresh traffic

The variant and the three new gap schedules were fixed before collecting another 584 client completions. These windows use the same catalogue and Docker deployment. The second scraper and client ledger agreed on one violation and two compliant windows. The schedules were chosen to stress the policy. They do not estimate how common these patterns are in production.

| Method | Correct at 2 requests per window | Correct at 6 requests per window | Total requests at larger budget | Body bytes at larger budget |
|---|---:|---:|---:|---:|
| V2, V3 and guarded Prometheus, each | 0/3 | 0/3 | 0 | 0 |
| Earliest gap first | 0/3 | 1/3 | 18 | 2,039 |
| Nearest breach first | 0/3 | 2/3 | 16 | 1,834 |
| Selective | 0/3 | 3/3 | 14 | 1,596 |
| Grouped selective | 2/3 | 3/3 | 8 | 1,074 |
| One range across the gaps | 3/3 | 3/3 | 6 | 1,591 |
| Full window | 3/3 | 3/3 | 6 | 2,337 |

The same byte caps applied as before. Each range method completes in a single pair and fits both budgets, so its two-request result applies at either limit. Every failure to resolve in this follow-up was an abstention. The conventional alerts, V2 and V3 abstained throughout.

**Where grouping helped.** During the rising load, the group at 35 and 40 seconds confirmed the breach in two requests. During a long quiet gap it collected three adjacent points in one pair and established support. With four scattered gaps, it could only fetch one of the two required points in the first pair. It abstained until it could query again.

**Practical choice.** With exactly two HTTP requests and enough room for a range, one range across the missing readings was the most reliable low-cost option in these checks. With a more flexible request allowance, grouping used 32.5% fewer body bytes than that range and 54.0% fewer than full retrieval. It needed two more requests in total. This is a testable trade-off, with no evidence yet of lower latency, lower total network traffic, reduced backend work or a general advantage.

The next evaluation should hold out whole deployments and include naturally missing archive points, permanent scrape loss, varying network delays, multiple replicas, and enough independent repeats to quantify uncertainty. Freeze the policy, strong range comparator and endpoints before recording. The original 63 windows and the two short checks must remain separate.

## Reproduction

Use the project Python environment and locally available images named in [the isolated Compose file](../../testbed/recovery/compose.yaml). These commands start disposable projects on loopback ports and save separate local records under `artifacts/`. They leave the application database and ordinary Sock Shop stacks alone.

```powershell
.\testbed\recovery\run.ps1
.\testbed\recovery\run.ps1 -Fresh
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_recovery*.py'
```

The plan, original windows, completion ledger, audit logs and separate variant outputs are included in the [local validation package](../../artifacts/DriftWatch-recovery-check-2026-12-20.zip). Timing, exact byte counts and outcomes may vary across runs. The collector checks the original live readings against the mirror before comparisons. Neither a human adjudication nor a production evaluation took place.

Keep these AI-assisted engineering checks outside the JETIA study. The human authors and guide need to review the protocol and evidence, establish what work the journal permits and document assistance under [JETIA's policy](https://itegam-jetia.org/journal/index.php/jetia/en/generative-ai-usage-policy/index). No independent publication claim follows from this test.
