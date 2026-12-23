# DriftWatch

DriftWatch checks whether the runtime assumptions behind architectural decisions still hold. Architecture Decision Records (ADRs) often rest on statements such as "the service stays under 100 requests per second" or "errors stay below 1%". DriftWatch turns such an assumption into an executable check, runs it against live Prometheus metrics, and returns one of three verdicts: **SUPPORTED**, **CONTRADICTED** or **UNCERTAIN**. Every verdict carries a reason code (for example `VIOLATION_PERSISTED`, `STALE`, `NO_DATA`, `SCOPE_NOT_OBSERVED`), so "I cannot tell" is an honest answer rather than a guess. AI only drafts: a human approves every check before it runs.

This final-year project includes a frozen study and an exploratory replay. See the
[improvement log](DRIFTWATCH_IMPROVEMENTS.md) for controls, denominators, limitations and reproduction commands.
The study and the current product use different evaluation policies.

The optional [historical evidence workflow](docs/research/selective-recovery.md) lets reviewers check specific missing readings against a separate archive and compare lookup strategies under the same limits. It preserves the original verdict and alerts.

The [timing-aware lookup study](docs/research/timed-range/README.md) compares five ways to request historical evidence. Open the [offline comparison](docs/research/timed-range/DriftWatch-comparison.html) in a browser to explore the measured costs, missed breaches and incomplete-archive failures. Under Historical evidence, choose Timing-aware range or First to last gap to use a single pair of queries. Individual readings remains the default.

## How it works

1. **Discover.** Read-only GitHub access lists ADR files in a repository, always at a pinned commit, so each passage can be cited by an immutable link and line number.
2. **Extract.** An LLM proposes assumptions from the ADR text. Each one must carry a verbatim quote, and the quote is checked against the document; unverifiable quotes are flagged and not trusted. Inferred assumptions are anchored to verified passages.
3. **Approve.** Use Guided setup to select a measurement and explain the limit, or review an AI or manual draft. A person approves the final Assumption Check Specification (ACS). DriftWatch constructs PromQL from validated fields.
4. **Evaluate.** The monitor evaluates approved specs against Prometheus every 60 seconds (default). A deterministic evaluator abstains when data is stale, missing, under-covered or about the wrong scope.
5. **Act.** Review the evidence, record a decision and rationale, and export the review history. Changes to a verdict within a check version can raise alerts. A contradiction is a reason to review the decision.

```
GitHub ADRs --> AI extraction --> human-approved ACS --> monitor --> verdict + alert
 (pinned       (verbatim quote    (scope, limit,          (Prometheus,  (reason code,
  commit)       verified)          window, freshness)      every 60 s)   recommendation)
```

## Quick start (Windows, PowerShell, Docker Desktop)

1. Create the local settings file. This generates an ignored `.env` with random credentials:
   ```powershell
   python -m driftwatch.application.cli init-local
   ```
   (Run with `$env:PYTHONPATH="src"` if the package is not installed.) You can also copy `.env.example` to `.env` and edit it by hand.
2. Edit `.env`. Variables, from `.env.example`:
   - `DRIFTWATCH_API_KEY`, `DRIFTWATCH_DB_PASSWORD`, `DRIFTWATCH_DATABASE_URL`, `DRIFTWATCH_WORKSPACE_ID`, `DRIFTWATCH_WEB_DIR`: required; API auth key, Postgres password and connection, workspace name, built web UI location.
   - `DRIFTWATCH_PROMETHEUS_URL`: Prometheus to read evidence from (default `http://127.0.0.1:9090`).
   - `DRIFTWATCH_LLM_PROVIDER`, `DRIFTWATCH_LLM_MODEL`, `DRIFTWATCH_LLM_API_KEY`: optional; the main LLM (for example a free Gemini key). Without it, AI drafting is unavailable.
   - `DRIFTWATCH_LLM_FALLBACKS` and `GROQ_API_KEY`: optional fallback chain (default: Groq, then a local Ollama model). `DRIFTWATCH_OLLAMA_URL` points Docker at a host Ollama.
   - `DRIFTWATCH_GITHUB_TOKEN`: optional read-only fine-grained token for ADR discovery. Public repositories also work without it at GitHub's lower rate limit.
3. Start everything:
   ```powershell
   docker compose up -d --build
   ```
   This starts Postgres (pgvector), a migration job, the API, worker, scheduler, dispatcher and monitor.
4. Open http://127.0.0.1:8010 and create the first account or sign in. Compose applies migrations through 0009 for historical reassessments. If launching outside Compose, run `python -m driftwatch.application.cli migrate` before starting the API.
5. For a local demo with live metrics, start the Sock Shop testbed (needs about 1.6 GB RAM; Prometheus then listens on 127.0.0.1:9090):
   ```powershell
   docker compose -f testbed/sockshop/compose.yaml up -d
   ```

**Never commit `.env`.** It holds your API key, database password and LLM tokens.

## Features and status

Built:
- GitHub ADR discovery at pinned commits, plus extraction and inference of assumptions with verbatim-quote verification.
- ACS schema, catalogue validation, deterministic PromQL construction and a deterministic evaluator with reason codes and abstention.
- Human approval step, scheduled monitoring, alert list with acknowledge, grounded recommendations.
- Provider-neutral LLM access (Gemini, Groq, OpenRouter, local Ollama) with record and offline replay of every call.
- Web UI (React) with panels for GitHub, review, runtime assumptions and source lineage; FastAPI backend; job, schedule and outbox operations endpoints.
- Research testbed: Sock Shop, Prometheus, k6 load, scenario controller, ground truth from k6 and the controller log.

Deliberately out of scope:
- GitHub App and webhooks (discovery is by manual sync with a read-only token).
- Multiple isolated workspaces or per-user roles. The local workspace supports team accounts and a separate API key for scripts.
- External notifications (alerts appear in the app only).

## Research artifact

- Protocol, written before results: [docs/research/EVALUATION_PROTOCOL.md](docs/research/EVALUATION_PROTOCOL.md)
- Testbed and ground truth: [testbed/README.md](testbed/README.md)
- Paper draft for the original study: [docs/paper/DRAFT.md](docs/paper/DRAFT.md)

Pipeline, in order (from the repository root; LLM steps need the `DRIFTWATCH_LLM_*` settings):

```powershell
python scripts/research/build_corpus.py                 # pin and download ADRs from the Su et al. package
python scripts/research/screen_assumptions.py           # LLM screening, quotes verified
python scripts/research/select_benchmark.py             # two-model selection and audit sheet
python scripts/research/make_items.py                   # mechanical benchmark items, dev/test split
python scripts/research/official_batch.py --reps 3 --families tp,er,lt   # record scenario runs (see --blackout, --until)
python testbed/scenarios/ledger.py <run-dir>            # build the sent-load ledger for a run
python scripts/research/run_benchmark.py --items <items.jsonl> --out <dir> [--context-field <field>] [--first-repetition] [--replay]
python scripts/research/score_benchmark.py <dir>        # per-method table and summary.json
```

`--context-field` selects the context field. `--first-repetition` restricts evaluation to the first repetition. `--replay` serves LLM calls from recordings. The benchmark also needs the matching Prometheus history. Keep new output separate from [the original results](results/). To audit the existing recorded inputs offline, run `python scripts/research/audit_grounding.py`.

## Repository layout

| Path | Contents |
|---|---|
| `src/driftwatch/runtime/` | ACS, evaluator, PromQL, translator, extraction, GitHub, LLM, Prometheus, recommendations, template baseline |
| `src/driftwatch/application/` | FastAPI app, CLI, persistence, worker and monitor |
| `src/driftwatch/experiment/` | Benchmark methods, runner, truth and scoring |
| `web/` | React and Vite front end |
| `scripts/research/` | Corpus, screening, selection, item and benchmark scripts |
| `testbed/` | Sock Shop compose, k6 load, scenario controller and specs |
| `data/` | Corpus manifest and benchmark data |
| `docs/` | Protocol, planning, paper draft, architecture notes |
| `tests/` | Unit and integration tests |
| `compose.yaml`, `Dockerfile` | Product stack |

## Tests and build

```powershell
$env:PYTHONPATH="src"; python -m unittest discover -s tests
cd web; npm ci; npm run build
```

The Docker image builds the web UI itself, so the manual build is only needed for development (`npm run dev`).

## Data and licensing

- The ADR collection comes from the replication package of Su et al. (ICSA 2026), licensed CC BY 4.0.
- Raw ADR text is not committed; only a manifest (URLs, pinned commits, hashes, licences) is. Raw files are downloaded locally and gitignored.
- Only ADRs under an open licence are sent to AI models.
- The repository has no LICENSE file yet.
