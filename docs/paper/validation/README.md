# DriftWatch · Validation plan for the research paper

23 December 2026 · Internal guide meeting notes

**Project team** · Togu Vinod, Gampa Raghini, Naveen and Harsha

This is the team roster from the project records. Final author order, complete names, affiliations and contributions require confirmation by the people involved. The plan concerns timing-aware recovery. The older [Markdown paper](../DRAFT.md) and [Word draft](../jetia/DriftWatch-review.docx) studied interpretation of architectural assumptions. They have different research questions, data, evaluators and error rates.

## 1. Decide what the paper will claim

I recommend a focused systems evaluation of how much archive data a monitor has to retrieve. Start with an approved rule. When missing readings prevent a decision, ask whether requesting one carefully selected interval can establish the same answer as a wider query. The two requests fetch metric values and their observation times. Every method uses the same underlying evaluator.

| Claim | Present evidence | What would strengthen or change it |
|---|---|---|
| Fewer response-body bytes for identical decisions on the complete public replay at 16 KiB | Supported by the paired logs, full reference and new arithmetic check | Independent rerun on a clean machine, with archived receipts |
| Duration contributes beyond a coverage target | The exploratory coverage-only comparison resolved 365 of 561, versus 561 for the timing-aware lookup | Repeat the coverage comparison on unseen data under a fixed protocol, measuring actual responses for both |
| Works under naturally missing archive data | Weak evidence. Wider retrieval won the sparse PostgreSQL stress test | Test incomplete archives, real gaps, stale timestamps and failed requests in fresh deployments |
| Reduces latency, billing or server load | Unmeasured | Record actual latency, network traffic or server work separately under controlled conditions |
| Beats competing monitoring systems | Unestablished. The five policies share one backend | Identify a comparable published method, reproduce it under equivalent constraints and report both successes and losses |
| Understands real architecture decisions automatically | Outside this experiment | Independently review the source passage, scope, metric, threshold and time rule before testing recovery |

A journal or conference may accept a well-scoped replay study. The proposed checks below are research recommendations. There is no general requirement here for a specific number of judges, deployments or student participants. The target venue and college determine their own requirements.

## 2. Understand the denominator before presenting the result

The [public protocol](../../research/timed-range/public-protocol.md) uses all ten CPU files from the [pinned NAB dataset](https://github.com/numenta/NAB/tree/ea702d75cc2258d9d7dd35ca8e5e2539d71f3140/data/realAWSCloudwatch). These are historical measurements. No live AWS account was tested. The task uses a numerical persistence rule and ignores NAB anomaly labels.

- Each file has 4,032 readings. The first 672 define that file's nearest-rank 90th percentile. The remaining 3,360 form 70 disjoint blocks of 48 readings per file. Across ten files this produces 700 candidate blocks.
- Four blocks had irregular timestamps. Of the remaining 696, the full reference shows 146 breaches and 550 supported cases. After ten readings were hidden in each block, 135 breaches were still visible without any lookup.
- The eligible 561 comprise 550 supported cases and 11 breaches. Only four CPU series supplied those 11 breaches, distributed 5, 4, 1 and 1. This sharply limits claims about breach detection. Always report the two classes separately.
- Hiding ten observations leaves 38 of 48. The 90% coverage rule needs 44, so every otherwise compliant window begins below the coverage floor. That design makes this a specific recovery stress test. A deployment losing one or two readings may behave differently.
- Four consecutive readings five minutes apart span 15 minutes. Three span only ten minutes. The complete CPU series uses observation timestamps as the raw clock. It does not establish robustness to scrape jitter.

### Primary result at two calls and 16 KiB per window

| Method | Correct of 561 | Confirmed breaches of 11 | Response bytes across attempts |
|---|---:|---:|---:|
| Timing-aware range | 561 | 11 | 597,757 |
| First to last gap | 561 | 11 | 999,080 |
| Adaptive v2 | 561 | 11 | 796,825 |
| Full window | 561 | 11 | 1,415,186 |
| Grouped selective | 10 | 10 | 153,844 |

Subtracting the first two costs saves 401,323 bytes. Dividing by 999,080 gives 40.1693%. Each of these two methods made 1,122 requests. Across matched windows the new policy read fewer bytes 379 times, tied 182 times and read more zero times. This ratio uses totals. It is different from averaging per-window percentages. It excludes headers, transport and server work.

**Keep the negative results alongside the headline.** For continuous missing blocks the measured savings versus gap span were zero. The scattered and periodic groups saved 51.3% and 40.4%. They contain different windows. At 512 bytes Adaptive v2 resolved 167 cases versus 162 for the new method. On the incomplete PostgreSQL replay at 16 KiB the new policy resolved 14 of 28 versus 26 for span. These are reasons to limit the claim to specified conditions.

The 11,220 public attempts equal 561 eligible windows × five methods × four limits. The 10,900 local attempts include repeated cases, budgets and sparse replays. The sum of 22,120 counts attempts. It does not count independent experiments, participants or production systems.

## 3. What has been verified locally

The [standalone check](check_public.py) uses Python's standard library and no DriftWatch evaluator. It verifies the 155 manifest entries and ten cached file hashes, recalculates thresholds, rebuilds the masks, identifies excluded windows and checks each logged interval against a four-reading rule. It also checks the call and byte limits and sums the recorded body counts. [Saved audit output](audit.txt).

This checks the recorded experiment for consistency. It reconstructs responses from complete public traces and the recorded ranges. It cannot independently establish the number of bytes the HTTP client read, the authenticity of the original collection, independent human agreement, priority over prior work or production reliability.

From the project root, with the original cache in artifacts and Python 3.13 available, run the following command.

```powershell
python docs/paper/validation/check_public.py
```

If the raw CSV cache is absent, the public replay in the next section downloads the pinned data. The evidence ZIP contains source hashes and logs. It does not bundle those public CSVs.

## 4. Independent reproduction on another machine

**Goal.** Check that someone other than the original operator can obtain the same results with the supplied data and implementation. A teammate can perform the rerun. Describe their actual involvement and machine. A rerun by a project member is internal reproduction. An outside group is stronger evidence of independent replication.

**Procedure.** Give the operator the [evidence ZIP](../../research/timed-range/DriftWatch-evidence.zip) and this procedure. Keep a dated copy of its SHA-256. Use a clean extraction and empty output folders. Record OS, CPU, Python and Docker versions, dependency lock, container image IDs and the exact commands. The first run uses a previously captured PostgreSQL ledger. A new capture is a different experiment.

```powershell
# From the extracted ZIP root, using a fresh Python 3.13 environment
$env:PYTHONPATH = "src"
python -m pip install -r requirements-app.lock
docker pull prom/prometheus:v3.5.0
docker build -t driftwatch-local:0.1.0 .
python -m unittest discover -s tests -p test_timed_range.py
python -m scripts.research.timed_lab artifacts/local-recheck
python -m scripts.research.timed_public artifacts/public-recheck
python -m scripts.research.timed_ablation artifacts/local-recheck artifacts/public-recheck artifacts/coverage-recheck.csv
python -m scripts.research.timed_report artifacts/local-recheck artifacts/public-recheck artifacts/comparison.html
```

Use a dedicated machine or isolated Docker context. The build uses the local image tag driftwatch-local:0.1.0. Run network-heavy checks sequentially. Earlier Windows attempts exhausted available connections. The public script runs the client in the temporary Prometheus container's network namespace.

**Compare paired rows.** Match by workload, source, window, method and budget. Compare the reference, returned status, independently warranted status, accepted range, stop reason, calls and body bytes. The CSV records requested ranges, so verifying every accepted observation separately requires inspecting an instrumented rerun. Keep every exclusion and failed execution. Do not silently replace a failed trial with a successful retry.

**Pass condition for exact reproduction.** Expect identical eligible sets and row-level results under the pinned setup. Both primary methods must settle the same 561 cases with the same correct decisions. Confirm 597,757 versus 999,080 bytes and the negative outcomes. If results differ, preserve both copies and investigate the first differing row, data hashes, image version, precision and serialization. Do not average away discrepancies. Return logs, receipts, hashes, deviations and a dated operator note.

## 5. Human review of the decision rule

This optional retrospective audit checks whether a person applying the written rule reaches the same decision as the evaluator. It does not by itself validate the usefulness of the CPU threshold, the correctness of the original ADR mapping or the population error rate. It has not been completed.

**Coordinator.** Use the generated private folder under `artifacts/validation-20261223`. Keep `coordinator-only.csv` private. The sample includes all 11 recovered breaches and eight supported cases per gap pattern, 35 distinct windows in total. This is an intentionally enriched sample selected after results were known. Reviewers should see only the [reviewer card](reviewer-card.md) and their own first sheet. Do not give them this guide, the answer mapping or summary tables before they finish. If the files need to be recreated, run the checker with `--packets artifacts/new-review` using a new folder.

**Reviewers A and B.** Each person judges 35 rows using the recovered subset first. Lock both first submissions before distributing the two complete-view sheets. Each then judges the same 35 windows in a different order with the complete readings. Each person makes 70 decisions. Method names, reference labels and costs are omitted. The missingness pattern remains visible and a reviewer may remember a case. Record prior exposure and do not describe the exercise as fully blinded.

**Adjudicator.** Preserve the two original ratings. A third person can judge disagreement cases without seeing the prior votes. Keep a separate final decision, supporting offsets and reason. A mismatch about the rule itself warrants a protocol clarification and a new version, with original outcomes retained.

**Reporting.** Match by case ID within each phase, never by row order. Give raw agreement as agreeing cases divided by cases with both ratings. Show the three-by-three label table, missing ratings, false support, false contradiction and uncertainty separately. Report disagreements with the archived output even when the two reviewers agree with each other. If measuring human behavior for a publication, consult the college about ethics review and consent before collecting ratings.

**Different study kit.** The [older independent kit](../../research/independent-run/START-HERE.md) evaluates grouped selective versus span. Its scoring script is incompatible with these new sheets. Do not relabel its results as a timing-aware study.

## 6. Fresh validation for a stronger claim

1. **Validate the architectural assumption.** For each new case, keep a pinned ADR quotation, responsible service, environment, metric, aggregation, unit, comparator, threshold source, persistence, coverage, staleness and approved version. Ask a service owner or qualified reviewer whether the metric truly tests the claim. Retain disagreements. A percentile chosen for a benchmark is a proxy unless an owner separately justifies it.
2. **Freeze a new protocol before viewing outcomes.** Choose the primary comparison, operating budget, minimum useful saving, acceptable error criteria, groups, stopping rule and exclusions. Save the code and data hashes. The 16 KiB cap came from a product setting. Justify any claim that it represents a real operating constraint from actual deployment requirements.
3. **Capture fresh workloads.** Collect a separate client or transaction ledger and an immutable metric archive. Preserve the original live verdict. Include routine traffic, threshold equality, brief spikes, sustained breaches, stale scrapes, duplicate times, clock jitter and outages near the beginning or end of a run. Distinguish natural outages from injected failures. Deliberately test more breach cases, reporting enriched stress cases separately from ordinary traffic.
4. **Separate the effects of missingness.** Vary losses below and above the coverage threshold. For a 48-position grid, use one, four, five and ten missing positions. Run each gap pattern on the same complete window. Four missing positions still leave 44 readings. Five leave 43. Vary archive loss separately from live loss and record timeouts and conflicts as outcomes.
5. **Compare fairly.** Use identical inputs, request budgets and response accounting for all methods. Include span, full range, Adaptive v2 and coverage-only. Add a feasible external baseline if prior work implements the same task. Randomize execution order within each matched group. Retain all abstentions, errors, over-budget attempts and failures. Do not preselect only successful requests.
6. **Test timing specifically.** Replay the known 24.808-second counterexample, then fresh unrelated cases just below, exactly at and above the persistence boundary. Compare two otherwise identical policies with and without the timing constraint. Recheck using an independent ledger. Treat the known case as a regression test.
7. **Avoid inflated sample sizes.** Group repeated windows by originating service or deployment. Count dependent masks and budgets once per independent unit for inference. Report paired wins, ties, losses and changes in bytes and correct decisions within each source. Ten public files do not establish ten independent deployments. If independence cannot be defended, keep the analysis descriptive.

For the existing controlled workload, a fresh capture can be made after pulling the postgres:17 image. Record the exact image ID. Timing can vary.

```powershell
docker pull postgres:17
python -m scripts.research.timed_capture artifacts/new-ledger.json
python -m scripts.research.timed_lab artifacts/new-local --capture artifacts/new-ledger.json
```

## 7. Literature, authorship and submission

Search the guide's authorized library databases for selective monitoring, runtime verification with gaps, missing telemetry, cost-aware time-series range retrieval, out-of-order observations and architecture decision monitoring. Start with [runtime verification over out-of-order streams](https://arxiv.org/abs/1909.11593) and the [existing project review](../../research/2026-12-20-study-design.md). Save database, search string, date, included papers, exclusions, DOI and the relevant full-text section. Compare the task, evidence assumptions, decision rule, request budget, baseline, cost metric and limitations. Identify the closest implementable control. IEEE Xplore access helps obtain literature. It does not establish novelty, authorship or acceptance.

For the paper byline, list only qualifying human authors. Use [IEEE authorship criteria](https://ieeexplore.ieee.org/Xplorehelp/author-center/publishing-policies) to verify substantial intellectual contribution, manuscript drafting or substantive revision, and final approval. Record real contributions and confirm names and order together. Check the venue's anonymous review instructions before placing names in the submission file.

Preserve the actual assistance history. Under the [IEEE Editorial Style Manual](https://journals.ieeeauthorcenter.ieee.org/wp-content/uploads/sites/7/IEEE-Editorial-Style-Manual-for-Authors.pdf#page=12), generated content included in an article requires an acknowledgment identifying the system, affected material and extent. Check the selected venue's exact rules, including treatment of code and supplementary artifacts. The [JETIA policy](https://itegam-jetia.org/journal/index.php/jetia/en/generative-ai-usage-policy/index) has separate, stricter limits. The existing Word paper has a provisional disclosure. Get explicit editorial guidance on eligibility before using this work there. The original disclosure predates the recovery experiments and cannot document them by itself.

## 8. Take to the guide meeting

- [Interactive comparison](../../research/timed-range/DriftWatch-comparison.html), [protocol](../../research/timed-range/protocol.md), [public extension](../../research/timed-range/public-protocol.md), [evidence archive](../../research/timed-range/DriftWatch-evidence.zip) and [audit output](audit.txt).
- Decide whether to pursue a bounded replay paper or a wider deployment study. Agree on the venue, closest baseline, acceptable evidence, independent operator and next dataset.
- Leave uncompleted reviews marked pending. Draft the method, results and limitations using the scoped claim. Confirm the byline, disclosures, data rights and final numbers before submission.
