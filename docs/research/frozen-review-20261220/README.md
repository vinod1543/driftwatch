# DriftWatch v2 | Evidence review of the frozen implementation

20 December 2026 · Internal software validation · No changes to product code, study kit or paper

**Decision for the team.** Keep the research question focused on the cost of obtaining a justified decision when live evidence is incomplete. The best evidence here supports a limited claim about small response budgets. The strongest counterexample is a sustained violation the adaptive policy misses even with abundant bytes. Preserve both findings.

## What the comparison established

The primary check allowed six HTTP calls and 400 response-body bytes per window. All methods started from the same live readings with a complete archive. A correct resolution needed to agree with the full reference and be justified by the readings the method actually acquired. An uncertain answer scored zero, including when no retrieval could possibly settle the case.

| Method | Correct out of 96 | Violations detected out of 48 | Compliant cases settled out of 48 | Uncertain | Compact body bytes, total |
|---|---:|---:|---:|---:|---:|
| Adaptive v2 | 58 | 41 | 17 | 38 | 22,665 |
| Adaptive v1 | 52 | 39 | 13 | 44 | 20,303 |
| Grouped selective | 42 | 33 | 9 | 54 | 32,368 |
| First-to-last gap span | 0 | 0 | 0 | 96 | 38,400 |

V2 resolved all 42 cases resolved by grouped selective and 16 more. For the 42 both settled, v2 spent 11,537 bytes and grouped selective spent 10,768. V2's lower total bytes across all attempts partly reflect stopping on other cases. Relative to v1, v2 obtained six extra decisions and consumed 2,362 additional bytes overall. All six extra decisions came from the aligned-clock integer subgroup. On the jittered decimal subgroup both resolved 27 of 48. Clock precision and numeric formatting varied together, so the subgroup comparison cannot isolate a cause.

**What a perfect choice could have achieved.** Exhaustive search with access to the hidden readings found an affordable, sufficient lookup for 63 of 96 windows. V2 recovered 58 of those 63, or 92.1%. Its unconditional result was 58 of 96, or 60.4%. The 92.1% figure is conditional on feasibility. It must never be described as overall accuracy. Of the 38 uncertain cases, 33 lacked an affordable sufficient lookup and five had one that v2 missed.

| Type | Available cases | Affordable with hindsight | Resolved by v2 | Missed despite feasibility |
|---|---:|---:|---:|---:|
| Violation | 48 | 44 | 41 | 3 |
| Compliance | 48 | 19 | 17 | 2 |

The five missed cases were `qa-001`, `qa-003`, `qa-007`, `qa-050` and `qa-056`. Each used one lookup and then rejected further work on estimated cost. This is a concrete limit of the policy. A single counterexample can establish a breach, whereas supporting the assumption may require ruling out many possible breaches and passing coverage.

## When a simpler approach wins

The following table uses the compact replay. The hindsight column is the attainable number of decisions given the hidden data, the request allowance and the actual serialized body lengths. Each row reuses the same 96 windows.

| Archive | Calls | Bytes per window | V2 | V1 | Grouped | Span | Hindsight |
|---|---:|---:|---:|---:|---:|---:|---:|
| Complete | 6 | 400 | 58 | 52 | 42 | 0 | 63 |
| Complete | 2 | 4,096 | 95 | 95 | 42 | 96 | 96 |
| Complete | 6 | 16,384 | 95 | 95 | 88 | 96 | 96 |
| Two pairs missing | 6 | 400 | 27 | 24 | 23 | 1 | 31 |
| Two pairs missing | 2 | 4,096 | 44 | 27 | 20 | 45 | 45 |
| Two pairs missing | 6 | 16,384 | 44 | 42 | 36 | 45 | 45 |

At six calls and 16,384 bytes on the complete archive, v2 resolved 95 cases using 226 requests. Span resolved 96 with 192 requests. For their 95 shared successes, v2 transferred 38,622 body bytes versus 78,798 for span. This supports a trade-off between response volume and requests. The 400-byte setting is an intentionally restrictive stress condition. Its operational relevance must be justified independently.

## Failure reproduced on Prometheus

Window `qa-091` contains a 25-second persistence rule and a five-second grid. Positions 11 through 16 look like a complete breach once index 13 is filled. Their raw timestamps run from 54.450 to 79.258 seconds, only 24.808 seconds apart. Including the violating reading at index 10 moves the start to 49.881 seconds and proves the violation.

| Budget | V2's actual requests, inclusive indices | Body bytes on Prometheus | Outcome |
|---|---|---:|---|
| Two calls, 512 B | [10,13] | 389 | Correct violation |
| Two calls, 640 B | [13,19] | 550 | Uncertain |
| Six calls, 512 B | [13,13], [19,19] | 456 | Uncertain |
| Six calls, 16,384 B | [13,13], [19,19], [17,17] | 684 | Uncertain |

A larger allowance changes which evidence the heuristic selects. It can omit a necessary earlier reading. The evaluator correctly withholds judgment on inadequate timestamps. The weakness is the selection of evidence. The system cannot promise that a higher budget always improves results.

Across 3,840 adjacent byte-budget comparisons, v2 gained a decision 327 times and lost one 48 times. Of the 48 losses, 44 reached the actual byte cap. Across 1,920 call-budget comparisons it gained 40 and lost six. With the same input and budget, switching from compact JSON to spaced JSON lost 81 decisions in 2,304 comparisons. In 62 of these, a sufficient alternative still fit the spaced budget. These counts concern repeated comparisons, not independent failures.

## How the review was conducted

- The test design and seed were written to `protocol.json` before execution. Its SHA-256 is `e5a16f5ae1cb4e9adc15ba4246726cf06d06b41fcdbd8dd659cf3ad7440e71b1`. This is an internal record without external registration. The objective, source hashes, primary budget, controls and parameter grid were fixed for the run.
- The 96 generated windows cover 13, 17 and 21 positions, four persistence widths, two coverage floors, two clock/value formats and both truth labels. Each has five hidden positions including one inside a constructed run. Tested breaches have one extra high reading beyond the required width. Tested compliant runs are one reading short. These are deliberately challenging fixtures. A central hidden point, a single excursion and exactly five gaps limit generalization.
- The team should keep these new cases separate from the earlier application recordings. They test software under controlled conditions. They provide no new independent deployment, operator or human validation. Do not pool them with the team's study or use them as journal results.
- The 18,432 policy attempts cover 96 windows × two archive states × two serializations × twelve budget pairs × four policies. Every attempt includes failed reads in its cost. Two independent code paths checked definite verdicts from purchased evidence, and the test compared each against the complete label. Of 8,651 definite decisions, none disagreed with the reference or failed those checks. This finite exercise provides no universal guarantee.
- The hindsight check enumerates every subset of the available missing points and every grouping of that subset into at most one or three contiguous ranges. On these clean, ordered fixtures, retrieving additional genuine observations preserves an established verdict. Overlapping requests can be merged and unnecessary margins trimmed without increasing serialized cost. Therefore the cheapest enumerated grouping suffices to determine whether a decision was attainable under the tested paired-read model. The search excludes retries, corrupted evidence and alternative query languages. It never guides the running policies.
- For 768 primary-budget checks over both archive conditions, a real loopback HTTP server and the in-memory transport agreed on ranges, statuses, stop reasons, call counts and charged body bytes. A second check loaded the complete generated gauges into a temporary Prometheus 3.5.0 instance using promtool. All 384 primary decisions agreed with compact replay. V2 consumed 21,957 body bytes on Prometheus. The 20 extra Prometheus attempts tested the counterexample across five additional budgets. These are repeated tests of the same fixtures, not field measurements. The temporary container was removed.
- The frozen package's 37 included tests passed in an isolated extraction. No existing runtime file, test, algorithm, deployment or study lock was modified.

## Implications for the human-led paper

1. Ask when selective recovery helps at a justified operating budget. A universal ranking or a claim of guaranteed improvement with more resources is contradicted by the tests.
2. Keep the team's locked grouped-versus-span experiment intact. A human-led test of v2 requires its own protocol and fresh inputs. If the guide proceeds, choose the operational cap from external cost constraints before seeing results. Keep span and grouped selective as controls.
3. Report all uncertain outcomes, wrong decisions, supported and contradicted strata, calls and response bytes. Report paired wins and losses on identical inputs. Show the cost of all attempts alongside the subset both methods settle. Preserve failures like `qa-091` in the limitations.
4. Count actual independent deployments or independently justified blocks. Repeated budgets, formats and masks do not create additional samples. No p-value or worldwide novelty claim follows from this review. Confirm eligibility and truthful disclosure with the journal before manuscript work.

## Reproduction

The validation ZIP includes a frozen copy of the v2 sources and their existing tests, plus the review scripts and checked outputs. Extract it into a new directory separate from any operator run. Use Python 3.11 or later. The reference run used Python 3.13.9.

```powershell
$env:PYTHONPATH = (Resolve-Path .\src).Path
python -S -m unittest discover -s tests
python -S review.py replay --http
python -S paired.py replay
```

The optional Prometheus replication needs Docker and the local `prom/prometheus:v3.5.0` image. It launches one temporary loopback-only server without connecting to the study archive. Run `python -S prometheus_check.py prom-replay`. Each output directory must be new.

See `results/summary.csv` for all budgets and `results/paired.csv` for direct comparisons. `results/sensitivity.csv` and `results/counterexamples.json` contain the budget reversals. `results/attempts.csv`, `results/cases.json` and `results/http.csv` support case-level checks. `prometheus/` contains real server counts and image provenance. The archive inventory in `SHA256SUMS.txt` covers all included files except itself.
