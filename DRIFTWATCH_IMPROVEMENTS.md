# DriftWatch improvement log

Started 14 December 2026. This log covers the changes following the research audit.
The existing paper, frozen inputs, results and original study are kept separate.

## What changed for the user

1. Open an assumption and select **Guided setup**. The app lists compatible measurements
   seen for the specified service and environment over the previous hour. Choose an
   event rate, HTTP 5xx share, response-time percentile or gauge. Supply a limit and
   explain its basis. Error percentages and milliseconds are converted to ratios
   and seconds for review. If no suitable series exists, the form identifies the
   kind of instrumentation required. No model call is needed for this path.
2. **Let AI suggest a check** uses the V4 translator followed by a deterministic
   source check. A single matching quantity, comparison and value must be recognisable
   in the assumption or operator notes. Unsupported drafts get no executable spec.
   Direct bounds can still refer to the wrong concept. The approval step is essential.
   Manual entries are labelled as operator supplied. The manual editor no longer
   supplies a 100 requests/s limit, and changing the aggregation clears incompatible fields.
3. **Review and approve** shows the metric, scope, timing and recorded basis for
   the limit. Browser approval uses the signed-in identity. Approval rechecks the
   live catalogue, exact series and latest version. If an older AI draft lacks
   provenance, redraft it or enter the approved limit manually.
4. **Check now** displays usable samples, excluded derived points and observed
   breach duration. After replacing a check, its new status starts pending.
   Only results from the same version can cause a transition alert. History keeps
   each version and its own units. Earlier alerts are identified.
5. **Record a review** attaches an investigation, retention, revision or replacement
   decision to the exact evidence selected. The note, author, timestamp and version
   remain in the evidence report after the check changes. Recording an outcome
   does not modify the source repository or stop monitoring.

## Engineering changes

- [Grounding](src/driftwatch/runtime/grounding.py) and [runtime service](src/driftwatch/application/runtime_checks.py)
  enforce the service and environment. A global or mismatched draft is rejected.
  The research template now declines when required labels cannot be preserved.
  AI and guided checks default to a 60 s rate window, 15 s step, 600 s lookback,
  120 s persistence, 60 s freshness and 80% coverage. Use the manual editor for
  an explicit alternative. Existing approved specifications were not silently rewritten.
- [Evaluator V2](src/driftwatch/runtime/evaluator.py) pairs each derived point with
  an advancing raw timestamp. It discards points without fresh backing, breaks runs
  at gaps in either time series, and uses the shorter elapsed span. Two samples
  60 seconds apart cannot demonstrate a 120-second violation. A breach established
  before an outage still counts. When a gap leaves persistence unresolved, the
  result is UNCERTAIN with reason GAP_DURING_BREACH. Raw time is the newest scrape
  across the selected series. This does not prove every replica was available.
- [Research methods](src/driftwatch/experiment/methods.py) keep the V1 evaluation
  path for historical comparison. Short assessment windows no longer reduce the
  persistence requirement. The latency script writes a new filename. The original
  latency table has not been regenerated and the original early detections remain
  unsuitable for claims about speed.
- [Migration 0008](src/driftwatch/application/migrations/versions/0008_decision_reviews.py)
  adds an append-only application review log. The API and web app include the
  corresponding measurement and review flows. The normal Compose migration job
  applies the schema change. Research recordings are excluded from Docker builds.

## Replay on original Prometheus measurements

I used a disposable copy of the historical Prometheus store. The original volume
was mounted read-only. I reused the frozen V4 drafts, template drafts and labels,
and required every original V1 verdict to match before reporting results. There
were 1,266 scored combinations from 67 passages and 57 distinct recordings.
The other 141 combinations had ambiguous references. These are repeated
measurements on one application, not independent field trials.

| Method | Correct including warranted uncertainty | Definite answers | Wrong definite | Confirmed of 402 warranted breaches |
|---|---:|---:|---:|---:|
| V4 drafts, V1 original timing | 952 (75.2%) | 698 | 74 | 294 |
| V4 drafts, V1 fixed timing | 1,021 (80.6%) | 629 | 5 | 294 |
| V4 drafts, V2 fixed timing | 1,018 (80.4%) | 616 | 0 | 286 |
| Template, V1 | 1,260 (99.5%) | 870 | 6 | 402 |
| Template, V2 | 1,254 (99.1%) | 852 | 0 | 390 |

The [first replay](docs/research/replay_2026-12-14.json) exposed eight V4 false
reassurances with fixed timing. Missing measurements split a sustained breach.
I changed V2 to abstain on unresolved spans, then ran the
[final replay](docs/research/replay_gap_2026-12-14.json). Both files use the V2
name. Only the latter represents the delivered code. The fixed-timing V4 path lost
eight confirmed breaches relative to the original. Of the 650 uncertain results,
402 were warranted, 132 had a supported reference and 116 had a contradicted
reference. The template remains substantially stronger for fully specified inputs.
This is post-hoc failure analysis on known data. It does not measure the complete
guided workflow, validate the original semantic mappings or establish external accuracy.

## Reproduction and independent review

From the repository root with the project Python environment active, run
`python scripts/research/audit_grounding.py`. This needs no provider or database.
Replacing or rotating the source passages left all 67 canonical template rules
unchanged. Only four distinct operational rules were generated. The new source
check accepted 49 of 49 available canonical V4 drafts for human review, and
routed all seven available no-bound drafts to clarification. The other 18 and 60
inputs respectively had no saved draft. This measures a guard on existing outputs,
not a new model run.

With the matching Prometheus history available at a local endpoint, run
`python scripts/research/replay_evidence.py --url http://127.0.0.1:19090 --out replay-new.json`.
The script refuses to overwrite the output or silently accept a mismatch with
the original verdicts. Port 19090 was temporary and is no longer running.

Two [blank review sheets and rating instructions](docs/research/independent_review/README.md)
cover all 67 passages. No independent human judgements were generated. The next
study needs independent ratings, unseen repositories, a second application and a
developer comparison against well-configured manual monitoring. Comparative
claims still require an external controlled baseline. The product does not
infer that a design change caused an observed metric difference.

## Verification and startup

- All 208 tests in the full run passed. After the final scope regression was
  added, targeted reruns passed all 52 runtime and 13 experiment tests.
  Ruff, TypeScript, Vite and the final Docker build passed. The model checks
  used saved drafts and scripted responses, with no new cloud generation.
- Built the web bundle and Docker image. Tested PostgreSQL migration and API readiness
  in a separate Compose project. Used a disposable SQLite workspace as well.
- In Edge, tested guided selection against live Sock Shop telemetry, approval,
  evaluation, review, replacement and report export. Tested guided and approval
  layouts at 390 px. A local demonstration generated 540 successful catalogue requests.
  The 0.6 events/s demonstration bound was chosen only to exercise the breach path.
- Temporary test services and their volumes were removed. The existing project
  database was not migrated during verification. Start the normal environment with
  `docker compose -f testbed/sockshop/compose.yaml up -d` and
  `docker compose up -d --build`, then open http://127.0.0.1:8010.
  The existing study, source data and paper were left intact.

## Follow-up validation and participant preparation · 14 December 2026

The [follow-up results and reproduction steps](docs/research/validation2/RESULTS.md)
record the second application, the previously unseen repositories and a separate
exploratory classification pass. The [internal protocol](docs/research/validation2/PROTOCOL.md)
covers the original pilot. No paper text or historical measurements were changed.

### Product and experiments

- Fixed a Decisions page error that could display an invalid AI family as live
  system behaviour. Incomplete and contradictory categories now require an explicit
  choice, including an option to leave the evidence unresolved. The saved context
  records the choice. Invalid inferred families stay unclassified. Bumped the
  inference cache version. Quote messages now describe normalization accurately.
- Added a paired comparison API for reductions at equal exposure with a workload
  fingerprint, response checks and a block bootstrap. It abstains on missing pairs,
  unusable baselines and inconclusive intervals. This is a research API. The main
  dashboard still runs individual checks.
- Tested a second deployment using Nginx, go-httpbin and Prometheus. Reconciled
  all 1,460 requests. Caching reduced origin calls from 200 to 10 with repeated
  keys and from 200 to 200 with unique keys. Both V1 and V2 matched 12/12 reference
  cases. The pilot gives no evidence of a V2 advantage in these cases.
- Screened 28 ADR excerpts from four projects using local Qwen. Of 29 candidates,
  18 matched normalized source text and 27 had invalid evidence categories.
  The exploratory constrained pass returned one allowed category for each of the
  18 matched passages. Human semantic accuracy remains unknown. The original
  outputs remain separate. No cloud model calls were needed.

### Study materials and verification

- Prepared [independent review instructions](docs/research/validation2/REVIEW_SETUP.md),
  separately shuffled sheets and a local excerpt reader. Added validation of review
  records, agreement and document-level scoring after independent adjudication.
- Built the [developer study](docs/research/validation2/STUDY.md) with a
  [participant sheet](docs/research/validation2/PARTICIPANT.md), consent and
  withdrawal, a temporary local workspace, counterbalanced tasks, private JSON
  export and paired analysis. The proposed 16 slots are a feasibility target.
  Confirm the institution's process and complete contact and retention details
  before recruitment. No participant responses or human ratings were collected.
- Passed 9 follow-up tests, 52 runtime tests, 13 experiment tests and 10 GitHub
  tests. The TypeScript and Vite build, Ruff checks and JavaScript syntax check
  passed. Two simulated Edge sessions exercised both task orders, scoring, export
  and withdrawal. A separate UI check verified that invalid AI labels required
  a review choice. Automated responses were disposable. The test deployment was
  removed after capture. Rebuilt driftwatch-local:0.1.0 with the follow-up UI.
  Verified both CSV ingestion and scoring on temporary synthetic records.
  The normal application database was left unchanged.

### Recruitment materials

Added separate [developer](docs/research/validation2/invite_developer.txt) and
[reviewer](docs/research/validation2/invite_reviewer.txt) invitations. Captured
[manual](docs/research/validation2/preview/manual.png) and
[guided](docs/research/validation2/preview/guided.png) previews in disposable
local sessions. Keep these examples with the facilitator to avoid exposing the
timed tasks in advance. No messages were sent or participant answers collected.

### Study data preview

Exported the six simulated [monitoring tables](docs/research/validation2/preview/monitoring/index.html)
and [CSV bundle](docs/research/validation2/preview/monitoring.zip) for the facilitator.
Checked the samples against all four task orders. Empty CSV cells preserve missing
measurements. Verified the local reader against all 28 pinned excerpts and confirmed
that both reviewer sheets are blank. The exports contain no answer keys.

## Expanded monitoring study · 14 December 2026

- Added [a portable, 12-case report study](docs/research/validation3/README.md)
  with 16 numbered offline files, a practice mode, consent and withdrawal,
  private response download, scoring and [new data](docs/research/validation3/packets/facilitator-data.zip).
  It compares interpretation of two preconfigured report styles. The earlier
  setup and independent reviewer studies are unchanged.
- Used six recorded Sock Shop traces, two recorded cache workloads and four
  simulated controls for gradual memory growth, connection spikes and gaps.
  Built a separate cache score and counterbalanced report order and case assignment.
- Recovered 63 time windows from a read-only copy of the lab telemetry. Verified
  two rule suites in Prometheus 3.5.0. The [replay](docs/research/validation3/RESULTS.md)
  retains six ambiguous windows outside the scored denominator. Both DriftWatch
  and the initial guarded alert policy matched 56/57. An extra raw coverage alert
  selected after inspection matched 57/57. It is included in the participant baseline.
- Passed 6 new and 9 prior study tests, Ruff and four automated Edge sessions
  covering 48 task submissions, export and withdrawal. No human outcomes were
  generated. Confirm the institutional process and complete the information
  sheet before recruiting. The original paper, results and running database
  were left intact.
