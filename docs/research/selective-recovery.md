# Can a small archive lookup settle an uncertain assumption?

**Engineering handoff · 20 December 2026**

See the [Docker validation record](2026-12-20-archive-check.md) for the separate archive check, the cost of competing approaches and follow-up tests of grouped reads.

The [second application check](2026-12-20-edge-validation.md) tests NGINX under three budgets and an empty archive. The [claim review and statistical design](2026-12-20-study-design.md) explains how future independent runs could test the result.

DriftWatch still evaluates a human-approved architectural assumption against Prometheus. The extra step takes place during review. It asks which missing observation could rule out or confirm a sustained violation. It records what a separate archive actually returned.

The research question is whether this policy resolves more windows correctly at a fixed cost than the alternatives below. The answer may depend on whether the decisive gaps cluster together. See the [prior-art audit](DriftWatch-prior-art-2026-12-19.md) for the claim boundary. The software tests establish behavior on controlled inputs. Worldwide priority, deployment performance and publication readiness remain open.

## What a reviewer can inspect

1. Apply migration `0009_evidence_recovery` through Compose or the existing migration command. Configure `DRIFTWATCH_ARCHIVE_URL` on the API only if there is a trusted historical Prometheus-compatible service. The default is blank. Do not use the live feed as its own independent reference. Verify series identity, units, retention, scrape cadence, tenant, clock, query semantics and raw history for the full rate window. A distinct URL alone cannot establish independence.
2. Evaluate the approved check normally. The database preserves the accepted measurements and raw timestamps for uncertain V3 windows with at least one accepted point, a missing grid position and at most 4,096 positions. This storage applies even with archive access disabled. Protect the database like the metrics store. Existing verdicts without a snapshot stay ineligible. Reports and history omit the private snapshot.
3. Open **Assumptions → Historical evidence**. Choose an uncertain check and select **Check archive**. The default allowance is six HTTP requests and 16 KiB of response bodies per attempt. Each lookup requests the original expression and the raw timestamp expression. The dashboard and Markdown report list the queried and accepted offsets from the window start. Both show the latest 50 attempts. Unavailable archives and incomplete pairs cannot resolve an assessment.
4. A reviewer can also post to `/api/v1/runtime/verdicts/{verdict_id}/recoveries` with the usual authentication and JSON body `{"max_calls": 6, "max_bytes": 16384}`. Server limits are 2–20 requests and 1–1,048,576 bytes. The response contains the lookup log and accepted triples of evaluation time, value and raw scrape time. Historical reassessments do not update the live verdict, its alert history, its forecast or the approved specification. A new attempt starts from the original snapshot.

## Frozen comparison rules

| Method | Input and stopping rule |
|---|---|
| V2 | Original readings and raw scrape checks, no archive. An agreement can occur without sufficient evidence. |
| V3 | Same inputs with the gap guard, no archive. This defines the eligible set. |
| Chronological | Earliest untried missing point. |
| Nearest | Minimum distance to an observed breach, then earliest offset. |
| Selective | Prefer points occurring in both minimum completion plans, then either plan, then the greatest number of still possible breach intervals, then the earliest offset. When the sampled predicate is already settled, try the newest gap first for freshness or coverage. |
| Full | One pair of ordinary range queries over the whole window. Reject conflicts at known points. |

Each archive method gets the same per-window limits. After a usable response, V3 recomputes coverage, freshness and elapsed persistence. No prior accepted point can be displaced. Stop on a definite assessment, exhaustion, an archive error or a budget limit. Empty results are eligible for no further retry at that position. The selector is a heuristic. The minimal plans for individual signs do not imply a minimum-cost adaptive policy.

Costs count application response body bytes read and attempted requests. They exclude transport overhead, unread error bodies, storage reads, raw samples scanned by Prometheus, server compute and cached work. A single range-vector estimate may use many underlying scrapes. A scope-wide newest timestamp cannot prove that every replica contributed. Single-point queries cannot detect every archive conflict outside their requested offsets.

## Reproduce the engineering checks

Run from the repository root in PowerShell with the project environment active.

```powershell
python -m unittest discover -s tests -p test_recovery.py
python -m unittest discover -s tests -p test_runtime_app.py -k historical
python scripts/research/compare_recovery.py docs/research/validation3/windows.jsonl --check-only
```

The offline check read 63 original windows and identified 19 eligible for an attempt. It issued no archive requests and assigned no reference labels. Some runs have workload ledgers under `testbed/runs/official`. Those ledgers cannot substitute for an independent archive of the required metrics.

**Three software test cases, excluded from study results.** B is a breach, C is compliant and ? is missing. All examples use a 15-second grid and a two-request allowance.

| Original trace | Required points | What the test verifies |
|---|---|---|
| `?CCBB?CCC` | 3 | At 75 seconds a breach confirms a violation. The selective and nearest policies tied at 225 response bytes in the local HTTP fixture. Full retrieval used 505 bytes. Chronological spent its pair at zero seconds and stayed uncertain. |
| `B?CCBBB?C` | 4 | Both gaps touch a breach. The first cannot complete four consecutive breaches. Selective checks 105 seconds and confirms the violation. Nearest checks 15 seconds and stays uncertain. |
| `BB?CCBB?C` | 3 | Both missing points are compliant. Full retrieval resolves both risks in one pair. Selective can inspect only one and stays uncertain. |

## Run a paired comparison on independently verified inputs

Keep the two JSONL files separate and retain an immutable archive snapshot. The runner does not create observations or reference labels.

- **Windows** require a unique string `id`, the approved `spec`, Unix `start` in seconds, `values` and `stamps`. Both arrays have one entry per grid position including the start. Stamps are raw scrape seconds relative to start. Use JSON null for a missing entry. The runner ignores embedded labels, including the earlier study's reference field.
- **References** require the same unique IDs, independently adjudicated `telemetry` and `ledger` labels and a Boolean `recoverable`. Labels are SUPPORTED, CONTRADICTED or UNCERTAIN. Independently establish whether available archival evidence can justify a definite telemetry answer. Keep disagreement with actual request behavior visible. Audit IDs against the service, version and time before joining.
- **Budgets** must be selected before evaluating new recordings. The example uses the interface defaults for illustration. Choose a fresh output path for every run.

```powershell
python scripts/research/compare_recovery.py windows.jsonl --references references.jsonl --archive-url $env:DRIFTWATCH_ARCHIVE_URL --max-calls 6 --max-bytes 16384 --out paired.json
```

Use `matches_recoverable / independently_recoverable` as the reference agreement fraction on recoverable cases. Also report `matches / eligible` and counts for false support, false contradiction, definite answers where evidence is insufficient, archive failures and ledger disagreement. A zero denominator is undefined. Inspect the per-case requests before crediting agreement as justified recovery. The runner rotates strategy order and retains ineligible cases with no methods. It does not prove reviewer independence or calculate statistical significance.

Before a paper claim, freeze the protocol and safety criteria with the guide, review the human contributions and journal disclosure requirements, obtain independent evidence, and compare paired results by scenario or deployment. Include a strong raw-coverage Prometheus configuration and an independent completion check in the larger study. Report conditions in which full retrieval wins. Do not count related windows as independent replications or use the engineering fixtures as scientific observations.
