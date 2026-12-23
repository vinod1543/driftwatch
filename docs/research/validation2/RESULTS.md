# DriftWatch follow-up pilot | 14 December 2026

**The strongest demonstration is the cache decision.** A team expecting caching to halve origin traffic gets opposite answers under different request patterns. A missing comparison block produces an uncertain result. The local extraction screen also found a serious category error. Keep human review in the workflow.

[Internal design record](PROTOCOL.md) · [Developer study](STUDY.md) · [Independent review setup](REVIEW_SETUP.md)

## What changed when caching was enabled?

A separate Docker deployment used Nginx, go-httpbin and Prometheus. The lower-is-better comparison is a [Python research API](../../../src/driftwatch/runtime/comparison.py). It requires a baseline and matched measurements. The web dashboard still evaluates individual threshold checks.

| Workload | Bypass origin calls | Cached origin calls | Reduction | Verdict for at least 50% | Median client ms, bypass → cached |
|---|---:|---:|---:|---|---:|
| Repeated key | 200 | 10 | 95% | Supported | 61.373 → 15.340 |
| Unique keys | 200 | 200 | 0% | Contradicted | 61.506 → 60.981 |

Each row describes ten pairs of 20 requests per arm. Each block starts with fresh keys. The first miss counts. Each treatment ran first in five blocks. The [client records](cache_run/client.jsonl) and [server ledger](cache_run/server.jsonl) matched on all 1,460 IDs, including the 660 monitoring requests. All responses returned HTTP 200. The paired comparisons checked ordered key sequences and response body hashes. This verifies the returned bodies in these requests, without assessing headers or long-term cache freshness.

Removing one block from either comparison gave **UNCERTAIN**. The 5,000-resample paired block intervals collapse to 95–95% and 0–0% because every block within a workload had the same effect. The test deliberately uses extreme key reuse patterns on one machine. Treat latency as descriptive. A different service, mixed key distribution, expiration policy or changing content could give different results.

### Monitoring on the new deployment

Three repetitions supplied four cases each. A separate check monitored whether the origin saw at most one request per second. The reference used observed client cache status cross-checked with the server ledger. The absent environment and paused exporter were deliberate controls. Both evaluators received the [same recorded windows](cache_run/traces.json).

| Case | Reference | V1 matched | V2 matched |
|---|---|---:|---:|
| Bypass | Contradicted | 3/3 | 3/3 |
| Repeated-key cache | Supported | 3/3 | 3/3 |
| Missing environment | Uncertain | 3/3 | 3/3 |
| Scrape interruption | Uncertain | 3/3 | 3/3 |

Both matched 12/12. This is evidence that the monitoring workflow ran on a second lab application. It cannot distinguish the versions or establish production accuracy. See [complete numerical output](cache_run/summary.json).

## How well did the new ADR screen transfer?

Four projects outside the original corpus were selected by convenience. The sampling script checks repository names and source hashes, then uses seeded path ranking within each project. These documents are new to the project benchmark. Model pretraining exposure is unknown. Twelve of the 28 documents exceeded the 4,000-character limit. Each screen used the same local model digest, prompt version and temperature zero.

| Project | Documents | Truncated | Candidates | Normalized quote matches | Matched runtime candidates |
|---|---:|---:|---:|---:|---:|
| Backstage | 8 | 1 | 7 | 5 | 0 |
| Grafana OATS | 4 | 0 | 4 | 3 | 1 |
| Microsoft Agent Governance Toolkit | 8 | 4 | 10 | 6 | 0 |
| Oak Open Curriculum Ecosystem | 8 | 7 | 8 | 4 | 0 |
| **Total** | **28** | **12** | **29** | **18** | **1** |

All responses parsed as JSON with an assumptions list. Of the 29 suggestions, 18 matched after the production normalization rules and only 5 matched exactly as stored. The narrow direct-bound recognizer found no matching patterns in the excerpts. Other assumptions or usable limits may exist.

**27 of 29 evidence categories were invalid.** The small local model repeated the list of alternatives. Seventeen of the 18 traceable suggestions had that problem. The remaining one classified a memory observation in [Grafana OATS ADR 0003](https://github.com/grafana/oats/blob/1ba44c0074c8b23db2fa00d75384f8113ae80ef4/docs/adr/0003-parallel-fixture-isolation.md) as throughput and quantitative. It describes a relative change without a threshold. The category mismatch is a manual diagnostic observation pending independent review.

The UI previously treated any nonempty family as evidence for live monitoring, including an invalid family. It now separates a text match from an evidence classification. Missing or inconsistent categories prompt a manual choice. An unresolved item can be saved for review.

### Exploratory second pass

After observing the failure, the same local model classified just the 18 matched passages with a constrained list of single labels, including an abstention option. It returned 13 configuration, two organizational and three runtime labels, including resource usage for the memory example. All 18 were syntactically permitted by construction. This changed both the instructions and input context. It cannot isolate a causal effect of constrained decoding or demonstrate improved accuracy. The second pass runs separately from the product and cannot recover missed passages.

[Source manifest](heldout/manifest.json) · [Original screen](heldout/screen.jsonl) · [Candidate metadata](heldout/predictions.jsonl) · [Exploratory outputs](heldout/exploratory.jsonl)

## Reproduce from the project root

Recheck all recorded requests and both evaluators offline with the first command. Use the second command for regression tests with the project environment installed.

~~~powershell
.\.venv\Scripts\python.exe scripts/research/score_cache_pilot.py docs/research/validation2/cache_run
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_followup_research.py
~~~

For a new live run use a fresh output directory, Docker and the isolated pilot Compose project. Wait for Prometheus readiness before starting traffic. The collector briefly pauses only the pilot exporter. Stop the pilot after the run.

~~~powershell
docker compose -f testbed/cache/compose.yaml up -d
Invoke-WebRequest http://127.0.0.1:18664/-/ready -UseBasicParsing
.\.venv\Scripts\python.exe scripts/research/cache_pilot.py artifacts/cache-repeat
.\.venv\Scripts\python.exe scripts/research/score_cache_pilot.py artifacts/cache-repeat --save
docker compose -f testbed/cache/compose.yaml down
~~~

For a fresh screen, use a local Ollama server with the model tag recorded in the screen file. Check its digest before comparing results. Public GitHub access is required to recreate the manifest. The exploratory command uses the selected local response archive and checks the quote hashes. Raw text and full responses are excluded from the public project. A fresh checkout needs both steps. Generated passages may vary between runs.

~~~powershell
.\.venv\Scripts\python.exe scripts/research/heldout_adrs.py artifacts/screen-repeat
.\.venv\Scripts\python.exe scripts/research/reclassify_quotes.py artifacts/exploratory-repeat.jsonl --screen artifacts/screen-repeat
~~~

## Evidence still needed

No human ratings, completion times, satisfaction outcomes or productivity estimates have been collected. The next independent evidence comes from the two blind reviews and the counterbalanced developer pilot. Keep this sample for diagnosis once predictions have been inspected. Reserve another untouched sample for confirmatory evaluation after changing the extractor.
