# DriftWatch adaptive recovery

20 December 2026 · Engineering evaluation · Opt-in experimental policy `adaptive-v1`

**Decision.** Keep this option available for testing while preserving the existing independent comparison. With a complete archive and a single request pair, adaptive recovery matched the first-to-last span on four new SQLite windows and transferred 1,852 versus 3,113 response-body bytes. With two archive pairs of readings missing per window, the same one-pair budget gave adaptive one correct decision and span three. A shorter lookup can lose the only opportunity to collect substitute evidence.

## What the policy does

The experimental runner accepts an existing uncertain V3 snapshot. No reference labels, future archive values or learned outcome probabilities enter the choice. The original snapshot, operational rule, evaluator and study kit stay unchanged. Each range consumes up to two HTTP calls, one for values and one for raw timestamps. All policy variants still need the ordinary V3 evidence checks to issue a definite answer.

1. Determine the remaining eligible gaps, request pairs and response-body allowance. Compute candidate ranges for arbitrary returned signs, both uniform outcomes, breach confirmation alone and exclusion with coverage. These are conditional sampled-grid plans. An archive miss or insufficient elapsed time can still defeat a plan.
2. On stale evidence, prefer the latest equal-length candidate and include the newest eligible gap for plans that need support. Reject support when no eligible position could be recent enough. Actual timestamps determine freshness.
3. Estimate a paired range as `174 + 60 × inclusive grid length` bytes by default. This planning assumption approximates a compact pair of JSON matrices. The CLI exposes both constants. Each extra range removes a hole but costs another pair. Split at the largest holes whose estimated savings exceed the extra pair overhead, up to the available pair count. For a fixed set of required points and this linear model, cuts save independent amounts. Choosing the largest positive savings minimizes estimated bytes for that set. This result does not establish global optimality over candidate sets.
4. Prefer an affordable arbitrary-sign plan, then a plan for both uniform outcomes. With spare pairs, allow an early conditional probe if it costs at most half the larger plan and both estimates fit together. Otherwise take the cheapest affordable sign-specific plan when a stronger plan cannot fit. Replan after each pair using actual charged bytes and remaining eligible gaps. A missed slot is excluded from future selections.
5. Preserve a sampled verdict that still needs raw-time checks as uncertain until replay justifies a decision. Detect conflicting overlap, missing timestamps, stale or repeated scrapes and incomplete responses. Partial HTTP pairs never add evidence. The actual byte and call caps remain enforced by the archive client independently of forecasts.

`decisions` logs candidate ranges, remaining resources, forecast and actual bytes charged for each attempted action. `ESTIMATED_BYTE_LIMIT` means the forecast rejected the available candidates. A cheaper real response may exist. `NO_FEASIBLE_GRID_OUTCOME` concerns the remaining sampled possibilities with the freshness constraint. `BYTE_LIMIT` is an actual client stop. No absence of evidence counts as proof of compliance.

## Comparison

Each cell gives the **number of correct definite decisions** at three budgets in this order.

1. Two requests and 4,096 bytes per window.
2. Six requests and 16,384 bytes.
3. Six requests and 400 bytes.

All other outcomes were uncertain. Across 2,142 attempts no definite answer disagreed with its reference or failed the separate purchased-evidence checker. The earlier six policies and seven additional strategies form the 13 comparators. Every one of their 585 historical attempts matched the earlier report after ignoring elapsed time and dataset identifiers.

| Method | Prior 15 | SQLite 4 | Missing pairs 4 | Missing timestamps 4 | Generated 24 |
|---|---:|---:|---:|---:|---:|
| Adaptive | 15 / 15 / 14 | 4 / 4 / 1 | 1 / 3 / 0 | 1 / 1 / 1 | 24 / 24 / 5 |
| Freshness-aware range | 15 / 15 / 9 | 4 / 4 / 2 | 1 / 3 / 1 | 1 / 1 / 1 | 24 / 24 / 5 |
| Robust range | 14 / 15 / 8 | 4 / 4 / 2 | 1 / 3 / 1 | 1 / 1 / 1 | 24 / 24 / 5 |
| Both uniform outcomes | 14 / 15 / 9 | 4 / 4 / 2 | 1 / 3 / 1 | 1 / 1 / 1 | 23 / 24 / 5 |
| Grouped selective | 12 / 15 / 12 | 1 / 4 / 1 | 0 / 3 / 0 | 1 / 1 / 1 | 3 / 24 / 3 |
| Span | 15 / 15 / 2 | 4 / 4 / 0 | 3 / 3 / 0 | 1 / 1 / 0 | 24 / 24 / 0 |
| Full window | 15 / 15 / 0 | 4 / 4 / 0 | 3 / 3 / 0 | 1 / 1 / 0 | 24 / 24 / 0 |
| Coalescing | 11 / 15 / 5 | 3 / 4 / 3 | 1 / 3 / 1 | 0 / 1 / 0 | 9 / 23 / 2 |
| Minimum-length split | 15 / 15 / 7 | 4 / 4 / 3 | 3 / 3 / 1 | 1 / 1 / 0 | 24 / 24 / 4 |
| Greedy cover | 3 / 14 / 3 | 0 / 4 / 0 | 0 / 1 / 0 | 0 / 1 / 0 | 1 / 16 / 1 |
| Small-grid minimax | 14 / 14 / 3 | 4 / 4 / 0 | 1 / 1 / 0 | 1 / 1 / 0 | 24 / 24 / 1 |
| Selective | 6 / 15 / 6 | 1 / 4 / 1 | 0 / 1 / 0 | 1 / 1 / 1 | 1 / 17 / 1 |
| Nearest | 3 / 14 / 3 | 0 / 4 / 0 | 0 / 1 / 0 | 0 / 0 / 0 | 1 / 15 / 1 |
| Chronological | 2 / 12 / 2 | 0 / 3 / 0 | 0 / 1 / 0 | 0 / 0 / 0 | 1 / 11 / 1 |

### Interpretation and failures

- **Development recordings.** The 15 previously inspected Sock Shop and NGINX windows informed the design. With six calls and 400 bytes, adaptive resolved 14 versus 12 for grouped selective. The earlier observations cannot independently validate the algorithm.
- **New local workload.** SQLite ran four queues in one temporary database for 13 polls spaced five seconds apart. The policy files were fingerprinted before collection and verified again before comparison. Each queue consumed up to three jobs per step. Recorded depths were checked against insert and completion counts. The rule allowed five pending jobs, with 15-second persistence and 75% minimum coverage. The live reader missed positions 2, 4, 5, 8 and 12. All four complete-archive cases resolved at the first cap with 40.5% fewer response-body bytes than span. Freshness-aware range also resolved all four. At 400 bytes, split and coalescing each resolved three, adaptive one.
- **Archive losses.** The same four queues were replayed twice more, first with missing timestamps at 4, 5 and 12, then with missing values and timestamps at 2 and 8. For the latter, the steady and pulsed cases requested [2,5] at the first cap. Span retrieved [2,12] and found additional usable points. These variants share the four original observations.
- **Generated grids.** Seed 20261220 produced 24 small engineering fixtures with five gaps each. Construction limits uninterrupted observed breach runs. The adaptive strategy and span both resolved all 24 at the first cap, consuming 11,085 and 17,242 bytes respectively. The fixtures test algorithm behavior under known signs and ideal scrape timing.
- **Cost model misses.** Across 153 adaptive window-budget cells, 14 ended before a read. In four of those, another policy resolved the same case within budget. A predicted 414-byte four-slot pair actually fit in 392 and 394 bytes on the steady and pulsed SQLite queues and 362 bytes on two generated grids. Across 162 attempted adaptive pairs, the median absolute forecast error was 26 bytes. The forecast underestimated 28 replies. The tested settings were retained. Calibration should use separate development data from the target endpoint before fresh evaluation.
- **Scope.** Body bytes cover the local HTTP serialization, excluding headers, transport, storage and backend work. Loopback replay isolates strategy behavior. SQLite references come from the same recording with a consistency check against its transaction counts. The four queues share a database and clock. Synthetic cases, repeated budgets and altered archive copies are dependent engineering checks. No human study, significance, acceptance or general superiority is implied.

## Scale and fault checks

Three patterns at 1,000, 2,000 and 4,096 points, four methods, two caps and three repetitions produced 216 end-to-end attempts. With one pair and 4 KiB, the adaptive method behaved the same way at all three sizes.

| Pattern | Adaptive bytes | Outcome |
|---|---:|---|
| Scattered gaps, compliant | 0 | Estimated cost exceeded the allowance. No read. |
| Central block, compliant | 362 | The candidate breach was absent. Insufficient coverage to support. |
| Scattered gaps with a sustained breach | 221 | Confirmed using the one missing breach point. Grouped selective also succeeded. |

At 4,096 points, freshness-aware range and span both exhausted 4 KiB without confirming the constructed breach. With a 1 MiB cap adaptive resolved all three patterns but used 115,653 bytes for that breach. The policy favors robust coverage at a generous single-pair cap. That choice is expensive when a short probe would have worked. The existing 4,096-point recovery snapshot limit remains in place.

Automated checks include a dropped second connection, HTTP failures, malformed and truncated content, partial-data warnings, timestamp and value conflicts, missing, stale, repeated and future scrapes, duplicates, off-grid evidence, delayed valid pairs, socket timeout, optimistic byte estimates and an intentionally tiny budget. Separate tests check the cost of partitioning against exhaustive cuts and verify that actual charged bytes affect replanning.

## Related work and limits on novelty

The targeted follow-up search covered adaptive runtime verification, budgeted monitoring, cost-aware observation acquisition, stochastic Boolean evaluation, batch testing and retroactive temporal queries. Existing work covers most individual ideas.

- [Bartocci et al., Adaptive Runtime Verification](https://www3.cs.stonybrook.edu/~stoller/papers/rv2012.pdf) adapts monitoring and uses probabilistic modeling to deal with missed events. [Software Monitoring with Controllable Overhead](https://www3.cs.stonybrook.edu/~stoller/smco.html) controls monitoring overhead through feedback. Adaptive monitoring and spending limits have precedent.
- [Deshpande et al., Model-Driven Data Acquisition in Sensor Networks](https://dsf.berkeley.edu/papers/vldb04-model.pdf) selects sensor observations under cost and confidence constraints. A claim of first cost-aware evidence selection would be too broad.
- [Adaptivity Gaps for the Stochastic Boolean Function Evaluation Problem](https://arxiv.org/abs/2208.03810) and [A General Framework for Sequential Batch-Testing](https://www.sciencedirect.com/science/article/abs/pii/S0167637725001099) establish cost-aware adaptive tests and groups. Nearby rate estimates can share scrapes. Theoretical guarantees do not automatically apply to these retrievals.
- [Retroactive Parametrized Monitoring](https://arxiv.org/abs/2307.06763) already revisits historical logs after an online trigger. The defensible question is when paired, raw-time-checked historical lookups justify more ADR decisions under matched HTTP limits, including when forecast errors or unavailable archives erase an advantage.

The comparison methods are local implementations and adaptations. No complete competing product was run. This targeted search cannot establish worldwide priority. These internal AI-assisted engineering notes and fixtures remain outside the human-led paper.

## Reproduction

Extract the standalone ZIP into a new directory. Use Python 3.11 or newer in PowerShell from the extracted root. The package uses only the standard library. The local tests and comparison start temporary loopback HTTP servers. Use a fresh output path for each run.

```powershell
$env:PYTHONPATH = (Resolve-Path .\src).Path
python -S -m unittest discover -s tests
python -S -m scripts.research.adaptive_lab replay.json
```

To collect a separate one-minute SQLite fixture, use the following commands. Fresh timings and resulting verdicts may vary.

```powershell
python -S -m scripts.research.adaptive_queue fresh-queue.json
python -S -m scripts.research.adaptive_lab fresh-results.json --capture fresh-queue.json
```

To opt in on a separate authorized experimental archive, use `python -S -m scripts.research.recovery_experimental --help`. Specify `--method adaptive`, the input JSONL, `--id`, `--archive-url`, `--max-calls` and `--max-bytes`. The optional `--pair-overhead` and `--slot-bytes` set the forecast. Enable `--exact-mirror` only for the same raw sample stream. The default method remains unchanged.

`summary.csv`, `attempts.csv` and `scale.csv` are compact exports. `artifacts/adaptive-lab-20261220.json` retains all estimates, selected actions, actual bytes and timing samples. `artifacts/adaptive-queue-20261220.json` records the SQLite events and code hashes. The older lab inputs were reduced to the fields needed for replay. `SHA256SUMS.txt` checks package contents. No private operator files or study credentials are included.
