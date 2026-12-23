# Monitoring interpretation pilot · 14 December 2026

Internal plan recorded before this comparison. The historical runs and previous experiments have already been inspected. This work is exploratory. Keep the original setup study available separately.

## Offline comparison

Use all 63 official Sock Shop runs in the original main results, one ten-minute window per run. Use the original template's service, production scope and thresholds. For throughput choose front-end, the load entry point, once per run. Use the original warranted status from the independent workload and telemetry record. Keep ambiguous cases in the ledger, exclude them from agreement counts. Group results by family, scenario and repetition. The three repetitions of a scenario are related. Do not treat the ADR count as the number of runs.

Compare the production evaluator against Prometheus 3.5.0 alert rules on the same 15-second grid and 60-second rate, histogram or ratio. Replay the derived values using promtool. Capture firing at any evaluation in the window for a strict upper-bound breach with a two-minute hold. Reset on missing observations. Record a basic threshold alert and a stronger variant using additional coverage and freshness checks. A firing alert anywhere takes precedence. With no firing, missing evidence means uncertain for the stronger variant and supported for the basic one. Both variants begin with no alert history. Compare matches, incorrect definitive decisions and abstentions, including every disagreement. Preserve the unrounded values and raw scrape timestamps. These are lab recordings.

## Participant comparison

Compare interpretation of two preconfigured reports on identical evidence. One presents the conventional alert history with telemetry checks. The other adds the DriftWatch verdict and reason instead of the alert history. Use the same chart, table, policy, response choices and timing. No setup work in either arm. This complements the original manual configuration study. The baseline is an alert report using real rule results, not the native Prometheus dashboard.

Each person sees six cases per condition, no exact repeats. Cross report order and form assignment over four consecutive slots. Rotate task positions between groups. Include the first chronological run in each chosen family/scenario, without outcome-based replacement.

| Form | Throughput | P95 latency | HTTP errors | Memory | Connections | Cache |
|---|---|---|---|---|---|---|
| A | brief s3 | sustained s2 | stale s6 | rising load | interrupted series | repeated keys |
| B | stale s6 | normal s1 | early breach s7 | interrupted series | short peak | unique keys |

Memory and connections are deterministic simulated controls. The cache comparison uses ten verified pairs of request blocks from the second lab deployment. Show the same totals and per-block results on both sides. A conventional reduction calculation supplies the threshold alert. DriftWatch uses its paired comparison. Report cache separately from the time-series tasks and exclude it from the primary outcome.

Primary outcome is correct verdict count out of five time-series cases per condition. Secondary measures include supporting evidence, elapsed seconds, confidence and cache performance. Report paired differences by participant. Use 16 slots as a feasibility target subject to supervisor review. No human data have been collected. Keep all participant responses private. No claims of human benefit before actual evaluation.

## Amendment after replay and before recruiting

The initial guarded alert missed a case with 35 derived values but only 31 raw timestamp observations. A supplementary test adds a raw coverage alert. The original comparison remains frozen in replay.json and the extra analysis is in sensitivity.json. Use the enhanced alert report for all human sessions to avoid deliberately giving one condition a known disadvantage. The two reports now agree on every selected time-series reference. This makes the human comparison about interpretation of these reports. Do not present the extra alert as independently validated on this dataset.
