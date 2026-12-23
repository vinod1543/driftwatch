# Monitoring replay | 14 December 2026

**The original guarded Prometheus rules and DriftWatch both agreed with 56 of 57 scorable windows.** They made different errors. After inspecting its miss, adding a raw timestamp coverage alert brought the conventional rules to 57/57 on this same dataset. These observations do not establish superiority for DriftWatch.

[Study materials](README.md) · [Protocol and amendment](PROTOCOL.md) · [Per-run results](replay.json) · [Post-hoc check](sensitivity.json)

## Measurements

One recording per official Sock Shop run was recovered from a disposable copy of the historical Prometheus database. The original volume was mounted read-only. Three families, seven scenarios and three repetitions produced 63 ten-minute recordings. Each window has 41 evaluation points at 15-second intervals. References are inherited from the original workload and telemetry evaluation. Six ambiguous brief-excursion cases were retained in the file and excluded from agreement counts. The 57 scored references include 18 uncertain cases. A correct uncertain response counts as a match.

| Report policy | Matches | Incorrect definitive verdicts | Uncertain outputs |
|---|---:|---:|---:|
| Basic Prometheus limit alert | 39/57 | 18 | 0 |
| Prometheus with derived coverage and freshness | 56/57 | 1 | 17 |
| DriftWatch evaluator V2 | 56/57 | 0 | 19 |
| Prometheus with additional raw coverage, exploratory | 57/57 | 0 | 18 |

| Family | Basic | Guarded | DriftWatch |
|---|---:|---:|---:|
| HTTP 5xx ratio | 12/18 | 17/18 | 18/18 |
| P95 latency | 12/18 | 18/18 | 18/18 |
| Throughput | 15/21 | 21/21 | 20/21 |

The unit is a recorded workload window. Repeated runs share scenarios and one deployment. The matched counts are descriptive. They cannot establish an effect in production or developer performance. No tuning of DriftWatch was performed on these examples in this step.

## What the disagreements teach us

- **Stale HTTP error telemetry** in er-s6-stale-20261118T044428Z produced 35 derived values but only 31 grid positions with a raw timestamp. The last scrape was recent after the gap. Both original Prometheus freshness and derived coverage checks passed. DriftWatch accepted 30 usable points, below the 33 required. Checking raw timestamp availability separately also catches the gap. This extra alert was chosen after inspecting the error. Test it on new runs before making general claims.
- **Early traffic breach** in tp-s7-early-viol-20261118T061536Z was present in the independent reference and the derived rate. Missing raw timestamps interrupted the run. DriftWatch found about 104 seconds of continuous evidence against the 120-second requirement and returned uncertain. Treat this as a missed breach, even if withholding a verdict is defensible. More independent evidence, such as request logs, could resolve cases like this.

## How the comparison works

Both methods consume the same archived derived series and raw scrape timestamps. The reference queries use the front-end for throughput and latency, and catalogue for errors. Bounds were 100 requests per second, 1 second P95, and 1% HTTP 5xx. Values use a 60-second window. The conventional rule input is the measured value divided by its bound. A strict excess held for two minutes fires the alert. Every firing in the window counts, even after recovery. Missing points receive stale markers. The initial guarded variant also checks fewer than 33 derived values and raw freshness over 60 seconds. The extra variant adds a count of observed raw timestamp positions. A raw timestamp position need not be a distinct scrape.

Prometheus 3.5.0 promtool executed [the rules](rules.yml) against the archived values. The Python script builds expected alert states from the series and requires the engine to match every one. Each suite covers 2,747 timeline states over 63 real traces and four simulated controls. The original suite also checks 134 final health states. The extra suite checks 201. The recorded [verification hashes](promtool.json) bind the rules and the generated inputs and expectations. For the basic policy the study maps no firing to supported. That interpretation is a modelling choice. Prometheus itself does not claim that absence of an alert proves a design assumption. The guarded policy abstains for missing evidence unless a breach already fired.

## Study data

The [12 task datasets](packets/facilitator-data.zip) and [source map](packets/sources.csv) use six historical Sock Shop recordings, four deterministic memory and connection controls, and two cache experiments from [the Nginx lab](../validation2/RESULTS.md). The cache report compares matched response bodies and origin contacts across ten paired blocks. Its ordinary threshold calculation is separate from the Prometheus replay. The task claims are study prompts, not attributed to the projects’ architects. The recorded evidence comes from controlled test deployments. A metric limit alone cannot prove an architecture is sufficient for every use case.

The final human study uses the extra raw coverage alert. All selected time-series cases therefore have matching correct guidance under both policies. A ceiling effect is possible. Evaluate how well people interpret the reports, including confidence and timing. A participant advantage has yet to be measured.

## Reproduce

From the project root, the first command recomputes the comparison from [the recorded windows](windows.jsonl) offline. The second also reruns both rule suites in disposable network-isolated containers. Docker needs the Prometheus image locally or access to pull it.

~~~powershell
.\.venv\Scripts\python.exe scripts/research/monitoring_replay.py
.\.venv\Scripts\python.exe scripts/research/monitoring_replay.py --promtool
~~~

To acquire a new copy from an independent Prometheus instance containing the original timestamps, supply its URL with --capture and a new folder with --folder, together with --promtool. Do not point a new Prometheus process at the original data directory. The disposable copy used here has been stopped. The published offline replay requires no running server.
