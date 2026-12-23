# DriftWatch | When does grouping missing readings help?

20 December 2026 · Internal software validation · Second application

**Decision. Keep the architecture and the research question.** The grouped method can conserve response bytes. A range from the first missing reading to the last can settle more cases when requests are scarce. The strongest test for the paper is to measure that trade-off against an ordinary range query under budgets specified independently of these observations. No unconditional superiority claim is warranted.

[Open the interactive budget explorer](../../artifacts/recovery-edge-20261220/explorer.html) · [Engineering records and code](../../artifacts/DriftWatch-edge-validation-2026-12-20.zip) · [Earlier Sock Shop check](2026-12-20-archive-check.md) · [Prior art and statistical design](2026-12-20-study-design.md)

## Which observations were new?

The second application used NGINX in front of go-httpbin in a fresh Docker network, with a log exporter, primary Prometheus, a separate archive and a second scraper. A separate Prometheus instance with no matching data served as a negative control. The application, network, workload and metric differ from the earlier Sock Shop recovery check. This cache service had been used previously for a different pilot. Only the recovery observations were new.

The client completed 1,740 successful requests across four one-minute rounds. In each round a cached stream shared the same deployment, clock and planned gaps with a bypass stream. Of 960 cached requests, 375 went to the origin. All 780 bypass requests went to the origin. One readiness probe outside the run is excluded by its ID. The client checked cache status headers. The verifier matched the IDs and timestamps against NGINX upstream responses and checked all 88 grid positions against the archived primary readings. A different scraper used the same exporter. The client-side completion ledger, complete primary and witness agreed on five violations and three compliant windows. The two scrapers share instrumentation, and the ledger sees the same server.

The rule is two origin reads per second or less, measured over ten seconds, with 15 seconds of persistence. The evaluation uses 11 five-second positions, 70% minimum coverage and a seven-second freshness allowance. The plan was saved before traffic. The collector skipped selected reads while the scrapers continued. All eight windows initially required abstention. A confirmed pre-window scrape at offset zero was excluded from targeted searches because the archive held the identical raw sample. All methods used the same evidence. The ordinary range included every slot between the first and last unobserved positions. The verifier checked raw time and enumerated possible signs at unknown positions before crediting a definite answer.

## What worked and failed

Each cell counts correct definite answers out of eight. No method issued a wrong or unsupported definite answer in this check. Unresolved cases still count in the denominator. The final columns total HTTP requests and response body bytes across the eight windows at the larger budget.

| Method | 2 requests, 4 KiB | 6 requests, 16 KiB | 6 requests, 400 bytes | Requests at 16 KiB | Bytes at 16 KiB |
|---|---:|---:|---:|---:|---:|
| No recovery, V3 | 0 | 0 | 0 | 0 | 0 |
| Earliest gap | 1 | 6 | 1 | 34 | 3,856 |
| Nearest breach | 1 | 7 | 1 | 32 | 3,635 |
| Selective, one point at a time | 3 | 8 | 3 | 28 | 3,210 |
| Grouped selective | 6 | 8 | 6 | 20 | 2,514 |
| One range covering the gaps | 8 | 8 | 0 | 16 | 4,416 |
| Full window | 8 | 8 | 0 | 16 | 6,141 |

- **When bytes were plentiful**, grouping used 43.1% fewer response bytes than the gap range but made 25% more requests. The reduction against full-window retrieval was 59.1%.
- **When requests were scarce**, the two scattered cases needed two separate pairs of queries to settle with grouping. A single range covered both problems in one pair. With two requests, grouping answered more cases at 237–600 bytes, tied at 601–616 and answered fewer at 617 bytes or more. At smaller allowances neither resolved anything.
- **With at least four requests**, grouping resolved all eight at 476 bytes per window. One range required 644 bytes and full retrieval required 841. These thresholds depend on timestamp formatting, numeric precision and serialization. The 400-byte cap is a deliberately restrictive engineering stress case. It has no established production significance.
- **When the archive had no matching data**, all six lookup methods abstained in all eight cases. Grouping spent 48 requests versus 16 for the ordinary range. The control checks absence of retained measurements, without modelling every failure mode of a real scraper.

The archive client counts consumed response bodies, including partial reads up to the cap. Server computation, headers, network transfer, request sizes, TLS, initial monitoring and reference checks are outside that count. A body cap can still allow a server to send a larger response. This check does not establish lower bandwidth, latency or operating cost.

## How the explorer was checked

For each method and window with a correct answer in the large-budget run, repeat the queries at the exact number of consumed bytes and again one byte below. All 45 pairs, 90 probes, produced the expected transition. Every policy stops on its first decisive response and never switches to a different range because a reply is too large. This lets the explorer calculate other budgets from the observed prefixes. It checks those predictions against all three measured budgets. The derived four-request setting and the individual threshold probes reuse the same eight windows.

## Reproduction

Run `.\testbed\recovery\run-edge.ps1` from the checkout with the project environment and the images in [cache.yaml](../../testbed/recovery/cache.yaml) available. The script uses a unique disposable Compose project and removes its own containers and volumes. The equivalent commands were exercised on an isolated project. The wrapper was checked for PowerShell syntax. Timing can change byte counts and outcomes.

The local archive includes the plans, raw logs, inputs, separate references, cost checks and code. It is a software verification package. It is excluded from the journal manuscript. The grouped policy remains experimental and the default application path is unchanged. Four rounds on the same stack cannot establish significance or generalize to independent deployments.
