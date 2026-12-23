# DriftWatch runtime testbed

For the [isolated historical recovery check](../docs/research/2026-12-20-archive-check.md), run `./testbed/recovery/run.ps1` from the project root. The optional `-Fresh` switch selects separate follow-up scenarios. This stack does not withdraw targets from the original deployment.

The [NGINX recovery check](../docs/research/2026-12-20-edge-validation.md) runs with `./testbed/recovery/run-edge.ps1`. It uses isolated containers and saves the budget explorer and raw engineering logs under `artifacts/`.

This directory holds the controlled environment for the execution-grounded evaluation. The rationale is in `docs/planning/RESEARCH_STRATEGY_REVIEW_2026-11-17.md`.

- **Application:** Weaveworks Sock Shop, a widely used microservices research benchmark. Prod is the full application. Staging is a second catalogue deployment, used for wrong-scope scenarios.
- **Telemetry:** Prometheus `v3.5.0`. It scrapes every 5 s and adds the `env` and `service` labels at scrape time from `sockshop/prometheus/targets/*.json`.
- **Load:** k6 `1.3.0`, open-model constant-arrival-rate phases (`load/phases.js`).
- **Controller:** `scenarios/controller.py` runs a scenario spec. It:
  - launches the loads;
  - withdraws and restores scrape targets, so telemetry goes out while the service keeps serving;
  - writes `testbed/runs/<id>/`, which contains the manifest, the action log, raw k6 output and `truth-<load>.csv`.

## Ground truth

Ground truth is independent of DriftWatch and Prometheus:
- **Achieved request rate:** taken from k6's own completed-request records (`truth-*.csv`).
- **Telemetry availability:** taken from the controller action log.

## Commands (PowerShell or Git Bash, from the repository root)

```
docker compose -f testbed/sockshop/compose.yaml up -d      # about 1.6 GB RAM
.venv/Scripts/python.exe testbed/scenarios/controller.py run testbed/scenarios/specs/<spec>.json
docker compose -f testbed/sockshop/compose.yaml down
```

Prometheus UI: http://127.0.0.1:9090. Front-end: http://127.0.0.1:8079.

## Verified on 17 November 2026 (engineering smoke checks only, not research data)

`smoke-ramp`:
- k6 truth: 19.8 req/s, then 78.9 req/s.
- Prometheus peak through DriftWatch: 80.2 req/s.
- `<= 50` came back CONTRADICTED and `<= 100` came back SUPPORTED.

`smoke-outage`:
- Window before the outage: SUPPORTED.
- Window straddling the outage: UNCERTAIN/STALE. Freshness is measured from raw scrape timestamps, because `rate()` smears data about one range window past the last scrape.
- Never-seen scope: SCOPE_NOT_OBSERVED.
