# DriftWatch

DriftWatch will monitor whether the assumptions behind architectural decisions remain supported by repository changes and runtime evidence. The final college product includes every component of the original pitch: GitHub inputs, six analysis stages, relational/vector storage, scheduled monitoring, external LLM integration, and a web application with evidence, history, recommendations and alerts.

**Research and publication are required.** Research begins in week one alongside implementation. Requirement RP-01 remains open until at least one peer-reviewed DriftWatch paper is published through a credible open-access route. Completing the product or submitting a manuscript alone does not close it.

## Start here

1. [Master plan](docs/planning/MASTER_PLAN.md): what we are building and why.
2. [Delivery plan](docs/planning/FULL_SYSTEM_DELIVERY_PLAN.md): phases, 32 requirements and 13 acceptance scenarios.
3. [Architecture](docs/architecture/FULL_SYSTEM_ARCHITECTURE.md): components, contracts, deployment and failure handling.
4. [Research plan](docs/research/FULL_SYSTEM_RESEARCH_PLAN.md): candidate contribution, fair baselines, evaluation and publication.
5. [Project status](PROJECT_STATUS.md): implemented code, current checks and next work.

Use the [detailed phase guide](docs/planning/FULL_SYSTEM_DELIVERY_PLAN.md) to execute the project and the [gate log](docs/planning/PHASE_GATE_LOG.md) to track evidence. Each dependent step starts only after its prerequisites pass; P0/P1a/P1b are passed; P2a real local-Git ingestion/review is in progress.

The [documentation guide](docs/README.md) distinguishes the current product plan, the original repository-study protocol and archived history. Earlier plans are retained in the [archive](docs/archive/2026-11-03/README.md); they do not override the current product scope.

## What works today

A local React/FastAPI application imports DriftWatch's real committed Git history through a durable PostgreSQL job. Inspect exact source documents, commit IDs, fingerprints, unreviewed patches and visible exclusions, then export the actual snapshot. The dashboard shows real imports. Durable schedules, retries, attempt history and a local outbox receipt sink are implemented. GitHub, LLM, telemetry and external notifications remain planned.

The current history contains no assumptions in the exact format supported by the extractor. The app keeps human interpretations in a separate source-linked review workflow, preserving originals, revisions and adjudication. AI-authored judgments do not count as human agreement. Frozen assessment checks block a conclusion when specifications, human relations, timing or coverage are incomplete. The current real case is BLOCKED with no assumption status. Positive finalized-human evaluation and the full P2a gate remain unfinished.

You can also import actual earlier commits and compare exact source-file versions. Comparisons retain before/after object IDs and ancestry; they never automatically transfer review labels to another snapshot.

The Python core supports local Git evidence discovery, explicit-assumption extraction, provenance-preserving patch materialization, candidate/review exports, annotation/adjudication ingestion and conservative offline assessment. The demonstration uses labeled synthetic fixtures.

## Start the local application

With Docker Desktop's Linux engine running, use PowerShell from the repository root:

```powershell
.\scripts\dev.ps1
```

Open **http://127.0.0.1:8010** and connect with `DRIFTWATCH_API_KEY` from your ignored `.env` file. Select `driftwatch` and import the committed repository. Setup preserves existing credentials/data; stop with `.\scripts\dev.ps1 -Stop`. No GitHub or LLM key is needed yet.

See the [development guide](docs/development/LOCAL_DEVELOPMENT.md) for prerequisites, manual setup, API behavior, tests and limitations. The remaining plan includes a GitHub App, vector retrieval, external model provider and Prometheus connector.

The [real repository import guide](docs/development/REAL_REPOSITORY_IMPORT.md) explains read-only access, committed versus uncommitted files, provenance, limits and current review gaps. Existing synthetic fixtures are retained only for isolated automated engineering tests and historical baseline reproduction; they are not product evidence or paper results.

## Run the existing core

From the repository root in PowerShell, run:

```powershell
$env:PYTHONPATH = "src"
$env:PYTHONDONTWRITEBYTECODE = "1"
python -m unittest discover -s tests -v
python examples/synthetic_offline_demo/run_demo.py
```

The existing core uses the Python standard library. See the [offline demo instructions](examples/synthetic_offline_demo/README.md) for its inputs and limitations. Install app/dev dependencies as described in the development guide to run the additional application tests.

## Implementation sequence

1. Establish the baseline, package the core, and define explicit time/scope contracts.
2. Build the API, database, durable jobs and minimal web interface around one complete local assessment.
3. Connect GitHub and cover ADRs, code, commits, PRs, issues, discussions, permitted configuration, docs and tests.
4. Run an owned instrumented application and generate controlled traffic; connect measurements to reviewed assumptions.
5. Add lexical/vector retrieval, grounded model analysis, explanations and versioned aggregation.
6. Complete recommendations, dashboard/history, schedules and notifications.
7. Exercise failures, permissions, recovery and reproducible installation; finish the full acceptance matrix.
8. Continue the research started alongside steps 1–7: freeze the protocol before confirmatory evaluation, collect defensible reference cases, compare strong baselines, analyze results and complete the paper; pursue submission, revisions and publication.

Target four weeks for an integrated solo prototype plus initial research deliverables, with a protected integration reserve. Expanded evaluation/manuscript completion is provisionally 8–10 further weeks plus externally timed peer review. Reforecast from actual progress. Novelty and publication acceptance are not established outcomes; publication remains a required pending milestone.
