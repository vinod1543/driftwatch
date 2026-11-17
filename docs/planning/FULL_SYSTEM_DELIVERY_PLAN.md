ud

# DriftWatch phase-by-phase implementation and research plan

**Revision:** 3 November 2026, redesigned after the first working application increment.
**Owner:** Solo developer assisted by the coding agent; independent research review is a separately arranged role.
**Purpose:** Build and test each phase, record its evidence, and pass its gate before starting the next dependent implementation phase.
**Companions:** [Project status](../../PROJECT_STATUS.md), [architecture](../architecture/FULL_SYSTEM_ARCHITECTURE.md), [research plan](../research/FULL_SYSTEM_RESEARCH_PLAN.md), [gate log](PHASE_GATE_LOG.md) and [development guide](../development/LOCAL_DEVELOPMENT.md).

## 1. Required final outcomes

1. Implement all original diagram capabilities: GitHub inputs; ingestion; change/relevance detection; evidence retrieval; LLM analysis; aggregation/confidence; recommendations; relational/vector storage; schedules; repository/ADR/status/evidence/history/alert web workflows.
2. Add actual runtime observations through a project-owned instrumented application and Prometheus, with explicit service/environment/deployment and observation-window scope.
3. Deliver reproducible setup/demo/replay/export, failure/recovery handling, access controls, documented operating limits and a portable handoff.
4. Complete mandatory **RP-01**: at least one peer-reviewed DriftWatch paper published through a credible open-access route. Product completion, a preprint, submission or acceptance alone does not close it. Research starts now and has required outputs in every phase. Peer review controls acceptance/timing; rejection requires honest revision and an appropriate subsequent submission.

All 32 existing requirement IDs and A01-A13 acceptance scenarios are retained below. A failed hypothesis changes the method/study/claim, not the full product commitment or RP-01. No phase may invent results or guarantee novelty.

## 2. Rules for advancing between phases

### 2.1 Order and current work

Follow this product implementation chain:

`P0 -> P1a -> P1b -> P2a -> P2b -> P2c -> P3a -> P3b -> P4a -> P4b -> P4c -> P5a -> P5b -> P6a -> P6b`

The mandatory research branch is `P7a -> P7b -> P7c -> P7d -> P7e`. P7a needs P3b and real feasibility/review inputs; P7b also needs the implemented-and-tested method gate P4c; P7d joins completed evaluation P7c with full-product release P6b. Research preparation starts in P0 and is required throughout. Formal experiments can begin once their own dependencies pass, without waiting for unrelated UI polish. P7 is the retained research milestone ID, not an instruction to postpone all research until the end.

P1-P7 retain the original parent IDs; suffixes make individual gates testable. A parent passes only when all its children pass. No dependent implementation or experiment starts before its listed entry gates are PASS. Independent research preparation/access work may continue in parallel; that does not bypass a feature's prerequisite.

```mermaid
flowchart LR
    P0 --> P1a --> P1b --> P2a --> P2b --> P2c --> P3a --> P3b
    P3b --> P4a --> P4b --> P4c --> P5a --> P5b --> P6a --> P6b
    P3b --> P7a
    P7a --> P7b
    P4c --> P7b
    P7b --> P7c --> P7d --> P7e
    P6b --> P7d
```

P0, P1a and P1b passed with evidence in the gate log. P2a is in progress using real owned-repository data; its review/assessment workflow remains incomplete. Later gates retain their prerequisites.

### 2.2 States

- **NOT_STARTED:** work has not begun.
- **IN_PROGRESS:** tasks/checks remain incomplete.
- **READY_FOR_GATE_REVIEW:** required outputs/evidence appear ready; this is not PASS.
- **PASS:** every mandatory check and research output has evidence for the recorded source version.
- **FAIL:** a required check was executed and failed; record the defect and retest after repair.
- **BLOCKED:** required access, data or another prerequisite is unavailable; not a pass.
- **REOPENED:** a relevant later change invalidates a previously passed gate.

Skipped/not-run checks, stubs and missing live credentials never count as passed integration tests. A genuinely inapplicable case needs a reason and appropriate coverage elsewhere: testing disabled Discussions does not prove a working collector on an enabled repository.

### 2.3 Common definition of done

Before recording PASS:

- [ ] All phase build items and its demonstration work; configuration and forward migrations are documented.
- [ ] Required unit/integration/failure checks pass. Regression, frontend and lint evidence is current for the recorded source version.
- [ ] Each required real-service integration is exercised; fixture-only tests are labeled separately.
- [ ] Required research outputs exist, separating engineering checks, exploratory pilots and formal results.
- [ ] No unresolved defect violates an acceptance criterion, authorization, provenance, temporal correctness, data integrity or recovery. Cosmetic follow-up needs a documented impact/reason.
- [ ] Evidence identifies the source commit and dirty-source manifest when needed, locks, migration/configuration versions, environment and actual commands/results.
- [ ] Secrets/private or restricted content are excluded from shareable logs, screenshots and artifacts.
- [ ] Status and gate log reflect the real result; no requirement is silently removed.

The developer/coding agent can record routine engineering PASS decisions from observed evidence without another blanket permission request. Independent reference-label or reviewer claims require actual independent participation; self-review is not independent annotation.

On failure, stop advancement, retain failed evidence, fix or prospectively revise the current phase, rerun affected checks plus justified regressions, and record the new outcome. Do not lower a criterion after failure merely to advance. Record scope/protocol changes and their downstream impact; all original diagram features remain required.

### 2.4 Evidence and reopening

Raw local evidence goes under `artifacts/phase-gates/<phase-id>/<run-id>/` (ignored by Git). Durable summaries go in [PHASE_GATE_LOG.md](PHASE_GATE_LOG.md). Include source identity, dependency/config/schema versions, test IDs/commands/counts, relevant source/output checks, research outputs, defects, reviewer/date and next permitted step. Screenshots support but do not replace API/DB assertions. Do not publish private/raw research artifacts without the applicable data policy.

Reopen affected gates after changes to schemas, authorization, source/version identity, eligibility, measurement semantics, aggregation or study inputs. Preserve earlier results under their original versions and invalidate dependent conclusions where needed. Documentation-only clarification does not require another full runtime run unless commands/contracts/acceptance behavior change. Calendar or subscription pressure cannot bypass a gate.

## 3. Starting point and formal gate status

**Current verification:** 110 tests passed on PostgreSQL; 43 application/operations/repository/review/bridge checks passed on SQLite. Frontend/lint, actual real-source review/export/browser and API-restart checks passed. A genuine confirmation and actual Git snapshot survived isolated PostgreSQL dump/restore; earlier durable execution crash/competing-process checks remain recorded at their source versions. See the [gate log](PHASE_GATE_LOG.md) for exact scope and evidence.

The API, React UI, PostgreSQL migrations, renewable leased worker, durable scheduler and local outbox dispatcher provide the synthetic offline assessment slice with single-operator local-key access. GitHub identity/collection, repository-connected UI/jobs, vector retrieval, runtime monitoring, external LLMs, recommendations and external notifications remain incomplete.

- **P0:** PASS; scope/research preparation, baseline/source identity and data-preservation evidence recorded in the gate log.
- **P1a:** PASS at source manifest b06701f00007482fb3616c66ab83f187706f637c8e49a9f7f166eff0e25e266d; actual PostgreSQL, browser, restart and failure checks recorded.
- **P1b:** PASS at source manifest `8b9ce89e622ca59508efde5acae41cfe35ab2ef8947a9945062fe4638c924aef`; P1a compatibility revalidated. P1 is complete in its local scope. P2a is next; later gates remain NOT_STARTED.
- **RP-01:** pending. No scientific performance result, accepted paper or publication is claimed.

Preserve legacy `conservative-unanimous-v1`, M0/pilot contracts and raw provenance. Its cutoff remains a lower decision boundary. The offline HTTP envelope's separate upper knowledge/declared-availability checks do not constitute the full runtime v2 scope model.

## 4. Time and research allocation

The four-week subscription window is a target for an integrated prototype; gate completion determines advancement. Record actual expiry/college dates, provider/hosting budget and reviewer availability as known or unresolved. Keep paid/external operations disabled until their access/budget policy is configured.

Use approximately **70% engineering / 30% research** as a flexible weekly target. At the earlier provisional 120 focused hours, this means about 84 engineering and 36 research hours. Protect about 24 engineering hours for integration/recovery/handoff, leaving about 60 for new features. This makes the one-month scope ambitious: revise dates/capacity honestly if gates take longer; retain every feature and RP-01. Research is not invisible work added on top of the budget.

Conditional timeboxes: week 1 targets P0/P1 and the first local repository flow; week 2 GitHub and initial runtime evidence; week 3 retrieval/model/aggregation; week 4 the complete user flow and release checks. No dependent feature starts early just to match these week labels. Literature, protocol, baselines, pilots and manuscript methods are ongoing.

Expanded evaluation/manuscript completion remains provisionally 8-10 further weeks, adjusted for engineering overrun, pilot variability and reviewer support; review/publication is externally timed. These are planning estimates, not sample-size/power justifications or acceptance guarantees.

## 5. Detailed phase gates

### P0 - Scope, baseline and research foundation

**Gate state:** PASS. Reviewed checks and required foundation research outputs; see PHASE_GATE_LOG.md.

**Entry gate:** Current instructions and existing repository; preserve the already-built P1a slice.

**Build checklist**

- [X] Reconcile all 32 requirement IDs and RP-01 with current code/status; record unknown dates/resources and external-access boundaries.
- [X] Record source commit/dirty-file manifest, locks/tool versions, migration version and baseline commands; exclude .env values.
- [X] Define lower decision time, upper knowledge time, observation windows and future deployment identity separately. Preserve original study contracts.

**Required verification**

- [X] P0-T01: Retain/check the core+app baseline, production frontend build and lint for a named source version; investigate failures instead of replacing the baseline silently.
- [X] P0-T02: Check diagram-to-phase coverage and preservation of source/pilot/M0 records; synthetic engineering fixtures must be separate from research observations.
- [X] P0-T03: Verify ignored secrets/builds, safe configuration, declared unsupported integrations and explicit bounds on unavailable paid services.

**Research output required for PASS:** Dated candidate RQs/contribution, qualified closest-work comparison, draft unit/label definitions, pilot/data strategy and actual reviewer-access plan. Novelty is unproven.

**Demonstration:** Explain one ADR assumption, eligible evidence, expected support/contradiction/uncertainty and its planned scientific comparison.

**If the gate fails or is blocked:** Resolve ambiguity affecting the next step. Unavailable external credentials disable only their dependent operation; they do not prevent local baseline work.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P1a - Local API, database, worker and assessment UI

**Gate state:** PASS. Reviewed checks and required foundation research outputs; see PHASE_GATE_LOG.md.

**Entry gate:** P0 PASS; consolidate the existing implementation rather than rebuild it.

**Build checklist**

- [X] Package the core with optional app/dev dependencies, CLI, locked dependencies and reproducible Windows/Compose setup.
- [X] Persist complete inputs, fingerprints, jobs, attempts, policy, results/failures and provenance in PostgreSQL; execute assessments in an independent worker.
- [X] Enforce local-key authentication, request/row limits, origin/Host checks, bounded lists and idempotency. State that this is not the future user/GitHub authorization model.
- [X] Preserve legacy evaluator semantics and explicitly validate the offline envelope's declared availability/knowledge boundary.

**Required verification**

- [X] P1A-T01: Run application tests on actual PostgreSQL: computed supported/contradicted/uncertain outputs, broken references, future/unavailable evidence and authentication. SQLite alone cannot close this gate.
- [X] P1A-T02: Repeat an identical idempotency key/input and require one job; changed content with that key must conflict. Test concurrent claim uniqueness and old-worker fencing.
- [X] P1A-T03: Run verify_local.py: stop worker, queue work, restart API, preserve the queued job, resume processing, and publish safe failure without a fabricated conclusion.
- [X] P1A-T04: Build the frontend and run browser_smoke.py on desktop/mobile; inspect evidence, disconnect, and verify startup retains credentials/volumes.

**Research output required for PASS:** Document the legacy baseline adapter and HTTP/provenance contract. Fixture availability is declared, not independently verified historical truth. Test counts are not research accuracy.

**Demonstration:** Submit the synthetic case, inspect its computed status and source records, then show an explicit persisted failure.

**If the gate fails or is blocked:** Lost/duplicated work, unauthorized access, inadmissible decisive output or unreproducible startup blocks PASS; existing verification must be captured in the formal gate record.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P1b - Durability, scheduler, outbox and recovery

**Entry gate:** P1a PASS.

**Gate state:** PASS on 3 November 2026; checks and required research metadata are recorded in [PHASE_GATE_LOG.md](PHASE_GATE_LOG.md).

**Build checklist**

- [X] Generalize typed handlers and add durable schedules/outbox without weakening existing assessment contracts.
- [X] Implement bounded retries/backoff/dead letters, concurrency limits, renewable leases for long work, catch-up horizons and visible missed-window gaps.
- [X] Separate worker/run/connection health from assumption status; keep credentials out of job/export payloads.
- [X] Add forward migrations and an isolated backup/restore procedure with provenance checks.

**Required verification**

- [X] P1B-T01: Kill workers at claim and persist/ack boundaries; recover without duplicate logical effects or obsolete-worker writes.
- [X] P1B-T02: Run multiple schedulers/workers; materialize one logical job per schedule window and preserve cursor consistency.
- [X] P1B-T03: Restart after missed windows; bound catch-up, mark older gaps and exercise retry exhaustion/dead-letter replay.
- [X] P1B-T04: Inject transactional/outbox rollback and dispatcher failures; no orphaned transition or false delivery success. Restore an isolated DB and measure actual recovery/loss behavior.

**Research output required for PASS:** Define execution/availability metadata for reproducible replay and separate collection, evaluation, processing and notification delays.

**Demonstration:** Interrupt scheduled work, resume it, inspect a terminal failure, and restore a small engineering snapshot.

**If the gate fails or is blocked:** Do not add collectors or long provider calls until the durable execution/recovery contract passes.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P2a - Local Git, ADR/source views and human review

**Entry gate:** P1b PASS; reuse existing discovery/materialization/workload/annotation code.

**Gate state:** IN_PROGRESS. Real imports, source-span interpretations, append-only annotation/adjudication recording, exact provenance links and review exports are implemented. One genuine user confirmation and one explicitly AI-authored engineering relation are persisted; AI origin never becomes a human reference label. Frozen assessment jobs, a guarded legacy-rule adapter and exact imported-file comparisons are implemented. The actual check remains BLOCKED. Semantic claim lineage across imports, live positive finalized-human assessment/adjudication verification and the full failure/mutation matrix remain open. See [real-source observations](../research/OWNED_REPOSITORY_OBSERVATIONS.md) and the gate log for evidence.

**Verified substeps within the still-open review items**

- [X] Save the actual project-lead-confirmed rule against an exact source span; preserve confirmation context, original bytes and unknown decision time.
- [X] Persist append-only original records, explicit revisions, idempotency and sequence order; deny unconfirmed, stale, unapproved or cross-workspace writes in the executed checks.
- [X] Display/export the real confirmation and the delegated AI-authored relation with source links and explicit origin; AI review does not count as human agreement or produce an assessment.
- [X] Preserve real review records across API restart and restore a genuine confirmation plus actual Git data in fresh isolated databases.
- [X] Run a frozen assessment check on the actual review set; keep missing human inputs BLOCKED with no assumption status and preserve original source/review digests.
- [X] Import another existing real commit, compare actual file modifications/space-containing paths and prove that review records are not transferred to it.

These verified substeps do not close the compound build items or P2A-T01-T04 below. A coded adjudication form is not a passed positive human adjudication or assessment-bridge check.

**Build checklist**

- [X] Add a server-allowlisted owned local repository source; forbid arbitrary path traversal, remote fetch and repository-code execution.
- [ ] Persist snapshots, ADR/assumption versions, eligible commits/patches and review tasks through durable jobs.
- [ ] Expose exact ADR/patch revision/span/fingerprint, reviewed interpretation, original annotations and adjudication in the UI.
- [ ] Keep candidates, model suggestions and human reference labels separate. Exclude secret/binary/oversized content with visible reasons.

**Required verification**

- [ ] P2A-T01: Use a temporary owned Git history to trace ADR creation and later evidence through import, API/UI and export without losing source identity.
- [ ] P2A-T02: Reimport unchanged and changed revisions; avoid duplicates, preserve supersession, and test rename/delete/malformed ADRs and paths with spaces.
- [ ] P2A-T03: Reject path escapes, unapproved repositories, unsafe Git hook/config execution and mutable-HEAD races; surface excluded files.
- [ ] P2A-T04: Missing review and disagreement stay unresolved; only explicit agreed/adjudicated relations enter the reviewed assessment bridge.

**Research output required for PASS:** Draft pilot interpretations and ambiguity reasons from permitted content; preserve verbatim spans and researcher-authored labeling, without a natural-prevalence claim.

**Demonstration:** Import a Git history, inspect original ADR/patch versions, review a relation and derive its assessment.

**If the gate fails or is blocked:** Missing provenance or automatic labeling of unreviewed patches blocks advancement. Unsupported ADR formats remain visibly unsupported.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P2b - User/workspace identity and GitHub installation

**Entry gate:** P2a PASS; authorized App/account/owned-repository configuration is available.

**Build checklist**

- [ ] Implement user identity, memberships, repository grants and access/session lifecycle; separate sign-in from App installation/repository selection.
- [ ] Request only required read permissions; validate callback state/redirects and protect sessions and mutating actions appropriately.
- [ ] Enforce authorization on API, jobs, artifacts and exports; recheck revoked membership/repository/installations. Local-key development mode is no bypass in shared hosting.

**Required verification**

- [ ] P2B-T01: Perform a real authorized sign-in/install/select-repository flow; mock callbacks alone do not close the live gate.
- [ ] P2B-T02: Test forged/replayed callback state, expired sessions, missing scopes, unauthorized IDs and tenant substitution.
- [ ] P2B-T03: Use two users/workspaces and deny cross-workspace API/object/export/job access at the server.
- [ ] P2B-T04: Revoke memberships/repository grants/uninstall; stop new reads/collection and handle queued work under the revocation policy. Check logs/exports for secrets.

**Research output required for PASS:** Document source authorization, retention and egress boundaries. Owned-repository engineering access does not clear original public-pilot prerequisites.

**Demonstration:** An authorized user connects an owned repository while another user cannot access it or queue work for it.

**If the gate fails or is blocked:** Unavailable credentials keep this gate BLOCKED, not fixture-passed; current research/access preparation may continue.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P2c - All GitHub inputs, webhooks and reconciliation

**Entry gate:** P2b PASS and authorized source access.

**Build checklist**

- [ ] Collect I01-I08: ADRs, code, commits/pushes, PRs/reviews, issues/comments, Discussions, permitted config, docs and tests.
- [ ] Add bounded backfill/pagination, immutable source versions, collection coverage and durable cursors; distinguish proposed PR changes, merges and reported claims.
- [ ] Validate raw webhook signatures/actions/size, deduplicate delivery, persist receipt/job before acknowledgment, and reconcile missed events on schedule.
- [ ] Preserve event/update/receipt/availability times and historical-version uncertainty; record relevance-filter reasons and a bounded rescan path.

**Required verification**

- [ ] P2C-T01: Live-import an owned example of every source group, including enabled Discussions; retain exact permission/version evidence.
- [ ] P2C-T02: Compare fresh backfill with backfill-plus-incremental updates at a frozen snapshot; require equivalent eligible inventory.
- [ ] P2C-T03: Duplicate/reorder/omit delivery and forge signatures; require safe acknowledgments, no duplicate logical work and reconciliation convergence.
- [ ] P2C-T04: Inject partial pages/rate limits/revocation, issue edits, force-push, deletion and large/secret files. Commit cursors only with complete corresponding work; failures never become successful empty searches.

**Research output required for PASS:** Produce a source/provenance inventory and a permitted feasibility funnel; freeze sampling before research acquisition and retain exclusions/availability limits.

**Demonstration:** Push code and update an issue/PR, then inspect the event-to-source-to-run evidence trail.

**If the gate fails or is blocked:** A missing live source class keeps P2c open. Bound depth explicitly, but do not remove a promised class or count disabled Discussions as successful collection.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P3a - Owned runtime testbed, telemetry and deployment identity

**Entry gate:** P2c PASS; the measured service and owned testbed are declared.

**Build checklist**

- [ ] Run an instrumented owned app, Prometheus and a repeatable workload generator; distinguish application telemetry from DriftWatch's own health.
- [ ] Add versioned service/environment/deployment-to-source/build mappings and a read-only connector.
- [ ] Persist intervals, units, query/step/version, observations, quality, collection/availability and provenance; retain high-volume raw series in the telemetry backend.
- [ ] Allowlist backend destinations and bound ranges/cardinality/series/samples. Keep generator intent separate from actually received requests and label synthetic workloads.

**Required verification**

- [ ] P3A-T01: Measure actual received requests on the running app and reconcile with independent request/event records, not just configured generator rates.
- [ ] P3A-T02: Exercise two services/environments and a deployment transition; reject wrong/unknown mappings instead of silently applying observations to a claim.
- [ ] P3A-T03: Test missing metrics, incompatible units, warnings/partial ranges, timeout, excess cardinality and unavailable backends.
- [ ] P3A-T04: Reject unapproved destinations/redirects/DNS-rebinding escapes and metadata endpoints; local/private ranges require explicitly scoped installation policy. Restart collectors and retain gaps rather than invent zero traffic.

**Research output required for PASS:** Archive scenario/testbed and independent measurement design before scoring. Define actual scenario truth separately from status justified by the evidence visible at time T.

**Demonstration:** Generate traffic and inspect real measurements for the correct service/environment/version; show connection failure separately from assumption status.

**If the gate fails or is blocked:** Without reproducible measurements and reviewed scope binding, remain in P3a. GitHub activity is never substituted for app traffic.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P3b - Deterministic checks, freshness and strong monitoring baseline

**Entry gate:** P3a PASS and P1b scheduler/recovery are available.

**Build checklist**

- [ ] Implement reviewed monitor specs: source assumption/version, metric, unit, population, aggregation/window, threshold, persistence/recovery and minimum evidence coverage.
- [ ] Start with explicit request-rate checks. Add payload/workload composition only when their instrumentation/meaning is defined; unsupported claims stay review-only.
- [ ] Compute scoped predicates deterministically; implement expiry, zero vs missing data, immutable history, counter resets, replica aggregation and deployment transitions.
- [ ] Implement the conventional developer-written/template baseline with equivalent inputs and proper time/scope/missingness protections.

**Required verification**

- [ ] P3B-T01: Run normal, sustained violation, brief spike, recovery and recurrence with specified expected windows/persistence; never silently add a threshold or redefine peak as a mean.
- [ ] P3B-T02: Compare stopped telemetry with a healthy zero-increment counter; test stale/partial/delayed/NaN and insufficient-request conditions.
- [ ] P3B-T03: Use high staging and normal production traffic, mixed releases, resets and incompatible units; prevent wrong-scope conclusions and invalid percentile aggregation.
- [ ] P3B-T04: Change assumption/check versions and expire evidence without a new repo event; preserve old history, mark current uncertainty and compare with independently checked baseline queries.

**Research output required for PASS:** Run a labeled exploratory pilot, record measurement/semantic errors and draft reference interpretations/baseline outputs. Seek independent review without claiming participation or agreement before it happens.

**Demonstration:** With unchanged code, show normal traffic, a sustained violation and absent telemetry yield distinct source-linked outcomes.

**If the gate fails or is blocked:** False healthy status from missing data or wrong scope blocks PASS. Revise pilot specs prospectively and preserve failed cases; do not tune on later held-out data.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P4a - Lexical/vector retrieval and evidence indexing

**Entry gate:** P3b PASS with eligible source versions and observations.

**Build checklist**

- [ ] Implement lexical retrieval and embeddings/pgvector with versioned model/dimensions/content/span metadata.
- [ ] Apply authorization, source/version identity, time and service/repository scope before decisive evidence use; deduplicate repeated artifacts.
- [ ] Record retrieval query/rank/exclusions and distinguish empty, partial and failed searches. Start with exact authorized vector search.
- [ ] Implement reindex/deletion across source, vectors and caches; never mix embedding spaces. Add approximate indexes only with measured justification.

**Required verification**

- [ ] P4A-T01: Use a fixed labeled development evidence set to measure relevance/recall at a declared budget and retain missed/negative examples.
- [ ] P4A-T02: Attempt cross-workspace/repository IDs and similar-text retrieval; deny unauthorized returned content and cache sharing.
- [ ] P4A-T03: Exclude future/wrong-version/inapplicable evidence and distinguish no eligible result from query/index failure.
- [ ] P4A-T04: Revise/delete an artifact and switch embedding models; verify namespaces/references/rebuild. If ANN is used, compare restrictive-filter recall with exact search; short results are not proof of evidence absence.

**Research output required for PASS:** Freeze development relevance/reference/configuration and separate final test lineages. Report retrieval quality separately from increased evidence access.

**Demonstration:** Search an assumption, inspect ranked source-linked results/exclusions, rebuild the index and reproduce eligibility.

**If the gate fails or is blocked:** Any unauthorized result, incompatible embedding mix or silent partial index blocks progression to model reasoning.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P4b - External model assistance and reviewed interpretation

**Entry gate:** P4a PASS; provider authorization, egress policy and spend limits exist.

**Build checklist**

- [ ] Connect one real external provider for assumption extraction, text/relevance relations, mapping proposals and grounded explanation drafts.
- [ ] Use bounded retrieved context, constrained outputs, resolvable citations, versioned prompts/models and abstention/failure handling.
- [ ] Require review of ambiguous assumptions/monitor specs; compile approved typed queries. Authorization, numeric math, eligibility and aggregation remain deterministic.
- [ ] Treat source instructions as untrusted data; enforce token/cost/concurrency/retry limits and safe caching. Do not display raw model self-confidence as probability.

**Required verification**

- [ ] P4B-T01: Execute a small authorized real-provider run and retain prompt/model/input/output/usage provenance. Stub-only execution cannot close this gate.
- [ ] P4B-T02: Inject source instructions, fake citations, extra/malformed JSON and unsupported thresholds/claims; reject ungrounded output or unapproved actions.
- [ ] P4B-T03: Test timeout, refusal, truncation, authentication/quota failure and budget exhaustion; never fabricate a successful assessment.
- [ ] P4B-T04: Reject unknown metrics, wrong units/scopes, arbitrary URLs/functions and unbounded queries. Compare development outputs with equivalent-input baselines and repeat a fixed subset to characterize variability.

**Research output required for PASS:** Draft methods and exploratory error/cost logs with model predictions separate from reference labels. Plan full vs fixed-reviewed-interpretation tracks; negative model value remains reportable.

**Demonstration:** Inspect a real cited model proposal, correct it, and activate only its reviewed typed interpretation.

**If the gate fails or is blocked:** Missing provider access keeps the gate BLOCKED; citation, injection or unapproved-action failures must be fixed before wider processing.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P4c - Combined assessment, explanations and recommendations

**Entry gate:** P4b PASS; runtime and text-evidence mechanisms exist.

**Build checklist**

- [ ] Implement the versioned scoped policy without rewriting v1 records; define observation/reported-observation/specification/context roles.
- [ ] Assess each atomic assumption/version/scope/window with explicit completeness, freshness, conflicts and processing health.
- [ ] Prevent intended traffic assumptions from canceling actual runtime counterexamples. Preserve immutable status transitions and transactional outbox events.
- [ ] Generate cited explanations and constrained investigation/ADR-review/missing-instrumentation suggestions, without automatic redesign or unsupported causal claims.

**Required verification**

- [ ] P4C-T01: Test support, contradiction, insufficient/irrelevant, conflict, missing and stale patterns against independently specified semantics.
- [ ] P4C-T02: Combine a valid runtime counterexample with an unchanged intended-scale ADR; do not vote by duplicated comments or merge different scopes/windows.
- [ ] P4C-T03: Optional unrelated collector failure must not suppress a conclusion that does not need it; missing required evidence must block unwarranted support.
- [ ] P4C-T04: Replay using only information available at T, excluding future edits/labels. Resolve every material explanation/recommendation to authorized evidence or an explicit investigation hypothesis, preserving history.

**Research output required for PASS:** Finalize draft warranted-status rules and ablations. Compare primarily with a competent equally informed deterministic pipeline, not only an unchecked-fusion strawman.

**Demonstration:** Inspect why an assumption changed, its exact evidence/window/policy, and the review action suggested from that evidence.

**If the gate fails or is blocked:** False decisive output, overwritten history or unsupported recommendations blocks PASS; reopen upstream semantics if they caused the defect.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P5a - Complete dashboard, source review and historical views

**Entry gate:** P4c PASS; extend the earlier views.

**Build checklist**

- [ ] Complete setup, repository/ADR/assumption browse, review/edit/supersession, source/explanation inspection and current statuses.
- [ ] Add authorized repo/service/environment filters, connection/job health, freshness/coverage and immutable history with units/timezone/gaps/version boundaries.
- [ ] Provide keyboard/mobile-accessible core flows, pagination and safe source rendering; distinguish present uncertainty, past contradiction and monitoring failure.

**Required verification**

- [ ] P5A-T01: Complete the actual connected user journey; displayed statuses/counts must come from persisted API data, not hardcoded examples.
- [ ] P5A-T02: Exercise empty/loading/partial/error/revoked states, filtering and pagination without losing workspace or scope boundaries.
- [ ] P5A-T03: Render XSS-like source/Markdown, malicious or unavailable citations and stale UI state safely; verify server access checks still apply.
- [ ] P5A-T04: Inspect desktop/mobile overflow, keyboard/focus/labels/error announcements and stored-history agreement with chart units/windows/version boundaries.

**Research output required for PASS:** Draft the tool demonstration/review workflow and capture observable correction events needed for a later effort study. No participant/usefulness claim without an actual suitable study.

**Demonstration:** Connect a repository, review an assumption, inspect current evidence/status and compare a correctly qualified history segment.

**If the gate fails or is blocked:** Misleading healthy badges, unsafe/uninspectable sources or inaccessible core actions block PASS. Cosmetic follow-up needs an explicit impact decision.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P5b - Alerts, external notifications and investigation actions

**Entry gate:** P5a PASS, with P1b outbox and P4c transitions.

**Build checklist**

- [ ] Implement episode/state-based alerting, severity, persistence, cooldown, recurrence and recovery notices.
- [ ] Provide in-app plus one real external adapter with consent, verified destinations, delivery attempts and bounded retries.
- [ ] Add acknowledgement/snooze/dismissal reasons, evidence requests and ADR-review completion while retaining assessment/recommendation provenance.

**Required verification**

- [ ] P5B-T01: Trigger violation/recovery/recurrence and replay events/polls; require one logical incident under the declared policy.
- [ ] P5B-T02: Crash at outbox/send/ack boundaries; avoid lost in-app events and document unavoidable external at-least-once duplicate risk.
- [ ] P5B-T03: Verify actual external delivery to an explicitly authorized recipient. A local mail sink is adapter verification, not real delivery proof.
- [ ] P5B-T04: Test unsubscribe/revoked or invalid recipients, timeout/quota limits, retries/cooldown and acknowledgement/review audit history with correct authorization.

**Research output required for PASS:** Define episode-level delay/false-alert and recommendation-grounding metrics before scoring. An alert is not proof of a causal bottleneck.

**Demonstration:** Receive a controlled violation notification, inspect its evidence, and record an ADR review action.

**If the gate fails or is blocked:** Unsupported delivery/diagnosis claims, unauthorized messages or missing audit history block PASS; do not promise exactly-once external messaging.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P6a - Security, lifecycle, workload limits and disaster recovery

**Entry gate:** P5b PASS with the full functional system.

**Build checklist**

- [ ] Close threat/data-handling requirements across API, workers, collectors, retrieval, models, exports, UI and notifications.
- [ ] Implement retention, source/derived/vector/cache deletion, credential revocation and backup-expiry/restoration-time deletion replay.
- [ ] Measure a declared repo/chunk/service/concurrency workload, queue/API/detection latency, telemetry overhead and provider spend.
- [ ] Exercise migrations, consistent DB/artifact restore, vector rebuild and failure runbooks; isolate research labels from predictions.

**Required verification**

- [ ] P6A-T01: Deny cross-user/workspace/source/export/vector/cache access and revoked operations using the actual shared authorization model.
- [ ] P6A-T02: Exercise injection/SSRF/redirect/secret/query-limit attacks and audit release artifacts for accidental credentials/restricted content.
- [ ] P6A-T03: Delete a repo/workspace and verify all stores/caches/index/jobs and the documented backup policy; do not promise instant immutable-backup deletion.
- [ ] P6A-T04: Restore into an isolated environment and verify provenance/vector rebuild. Measure loss/recovery bounds and the declared load under provider/DB/telemetry interruption; hypothetical SLOs are not achieved results.

**Research output required for PASS:** Prepare reproducibility/validity-threat and cost/overhead protocols; operational test results stay separate from research assessment accuracy.

**Demonstration:** Restore a usable isolated installation, reproduce an evidence trail and inspect measured behavior under bounded failure/load.

**If the gate fails or is blocked:** Critical access/data-loss/deletion/false-confidence defects block release; reopen affected gates and preserve integration time for repair.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P6b - Complete pitch acceptance and portable handoff

**Entry gate:** P6a PASS.

**Build checklist**

- [ ] Verify all product capabilities in the 32-row register and A01-A13 together on one release candidate, with real required GitHub/model/notification and measured testbed evidence. E01's engineering reproducibility infrastructure closes here; its formal scientific results close in P7c and RP-01 closes in P7e.
- [ ] Package pinned source/locks/images/migrations, sanitized config, safe startup/stop/demo/replay/export and recovery instructions.
- [ ] Check clean-environment installation, college demo, known limits and research-ready exports, independently of a coding-assistant subscription.

**Required verification**

- [ ] P6B-T01: Map each product acceptance requirement to full evidence, not one successful stub per diagram box; run every A01-A13 scenario and record failures/not-run cases. Leave E01's pending scientific outcomes explicitly open rather than falsely reporting the entire research requirement passed.
- [ ] P6B-T02: Use the written startup/demo/stop/restore commands on a clean checkout/environment; preserve data/credentials properly across restarts.
- [ ] P6B-T03: Rebuild/replay permitted inputs and inspect complete source-to-output/experiment provenance with no exported secrets.
- [ ] P6B-T04: Compare video/screenshots/runbooks/manifests with actual behavior and explain model nondeterminism. Another environment must reproduce the declared demonstration.

**Research output required for PASS:** Provide runner/baselines/reference workflows and drafted methods/system sections. Product release does not close RP-01 or replace formal evaluation.

**Demonstration:** A clean environment or another person installs and demonstrates the entire pitched flow from the written instructions.

**If the gate fails or is blocked:** Any unimplemented mandatory capability keeps P6b open; label an integration candidate and retain the unfinished requirement.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P7a - Consolidate feasibility and defend the contribution

**Entry gate:** P3b PASS, with actual close-work and pilot/reference-interpretation inputs. Literature/pilot preparation already began in P0. This research consolidation can run alongside P4-P6.

**Build checklist**

- [ ] Consolidate closest-work comparisons, actual feasibility/interpretation funnel and a bounded contribution ledger.
- [ ] Preserve original repository-pilot rules and access gates; prospectively version the combined-evidence study and distinguish natural ADRs from researcher-authored scenarios.
- [ ] Obtain actual independent review for independent-label/agreement claims, or explicitly choose the limited developer-authored case-study route.

**Required verification**

- [ ] P7A-T01: Challenge each novelty claim with closest primary work and recorded inspection depth; generic monitoring/RAG is not novelty.
- [ ] P7A-T02: Audit sampling/eligibility/exclusions, rights, lineage/version identity and separation of pilot/development/test cases.
- [ ] P7A-T03: Independently review a declared subset when actual reviewers are available; preserve initial labels/disagreement and report absent independent review honestly.
- [ ] P7A-T04: Check that meaningful assumptions, reference interpretations and measurements support the scope. Feasibility counts are not statistical-power guarantees.

**Research output required for PASS:** A reviewed go/narrow/revise memo, actual pilot report and feasible next study. Inadequate novelty/data requires legitimate revision, not invention or removal of RP-01.

**Demonstration:** Defend a bounded contribution using actual pilot evidence and explain how a comparison could support or refute it.

**If the gate fails or is blocked:** Keep the gate open and revise contribution/data scope if feasibility fails. Product completion stays valid; publication work remains required.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P7b - Freeze protocol, reference outcomes and held-out partitions

**Entry gate:** P7a and P4c PASS; data/reference strategy and evaluation budget are available. Any study of UI correction effort additionally requires the relevant P5a workflow. Full unrelated UI polish is not an evaluation prerequisite.

**Build checklist**

- [ ] Freeze the primary RQ/metric/comparator, useful coverage constraint, relevant effect, sample/repeat justification and clustered analysis before test exposure.
- [ ] Freeze source availability, models/prompts/check/retrieval policy, evidence budgets, source partitions, baselines and dataset/configuration hashes.
- [ ] Separate scenario_truth from warranted_status under each method's allowed evidence; preserve independent/adjudicated/ambiguous references separately.
- [ ] Define alert episodes, timing, uncertainty/cost denominators and a transparent amendment procedure.

**Required verification**

- [ ] P7B-T01: Audit grouped repository/application/assumption lineages, forks/copied ADRs and scenario descendants for leakage and test-driven tuning.
- [ ] P7B-T02: Give methods equivalent permitted metadata/evidence/budgets for the claimed comparison; use competent manual/template monitoring.
- [ ] P7B-T03: Audit interpretations/reference queries independently where feasible and document developer-only references without claiming validation.
- [ ] P7B-T04: Dry-run only on non-test data, including all-uncertain output, zero decisive denominator, missing/censored episodes and unavailable sources. Check clustering/sample justification and reduce inferential claims if necessary.

**Research output required for PASS:** Dated frozen protocol, manifest/split/reference records, baseline/prompt/config versions and analysis scripts. Calibration uses a separate permitted partition.

**Demonstration:** Reproduce a non-test dry run and identify the exact frozen inputs/settings for the first formal comparison.

**If the gate fails or is blocked:** No confirmatory test inspection before freeze. Amendments after exposure retain original runs and distinguish new exploratory work.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P7c - Formal experiments, errors and reproducible results

**Entry gate:** P7b PASS.

**Build checklist**

- [ ] Run the frozen end-to-end and fixed-reviewed-interpretation tracks and justified ablations with complete manifests.
- [ ] Compute decisive-error/coverage and companion class/retrieval/effort/cost outcomes; separate primary and exploratory comparisons.
- [ ] Analyze semantic, retrieval, time/scope, missing-data and aggregation errors; preserve negative/unsupported results and exclusions.
- [ ] Generate figures from raw permitted records with clustered uncertainty and explicit controlled-testbed/generalization limitations.

**Required verification**

- [ ] P7C-T01: Reconcile every denominator/value with actual reference/run records, including failures, undefined decisive error and censored detection delay.
- [ ] P7C-T02: Verify no controller truth, later labels, future edits or later-available artifacts were prediction features at time T.
- [ ] P7C-T03: Regenerate main figures and fixed outputs from a fresh environment; explain model/version availability and nondeterminism limits.
- [ ] P7C-T04: Audit effect/interval calculations and coverage constraints; always-uncertain output is not success. Preserve the distinction between mechanism ablation and a strong primary comparator.

**Research output required for PASS:** Complete results/error/limitations package and claim-to-evidence ledger; engineering acceptance counts are not scientific accuracy.

**Demonstration:** Regenerate the reported results from a named manifest and explain representative correct, false and uncertain cases.

**If the gate fails or is blocked:** Correct defects and justified affected analyses transparently; do not tune on the held-out results and present the rerun as untouched confirmation.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P7d - Manuscript, artifact and legitimate submission

**Entry gate:** P7c and P6b PASS before final full-system submission. Manuscript drafting begins earlier; the final paper and artifact must identify the evaluated and delivered versions and reconcile material differences.

**Build checklist**

- [ ] Complete the paper with related work/task/method/system/study/results/limitations and evidence-linked contribution claims.
- [ ] Prepare the permitted artifact and manuscript review, distinguishing natural ADRs, authored scenarios, generated workloads and any organic observations.
- [ ] Verify a credible open-access venue/route, current format/anonymity/AI disclosure, costs/eligibility and college requirements; investigate no-mandatory-publication-fee options first.
- [ ] Submit under venue rules and retain the actual submitted version, artifact hashes and confirmation.

**Required verification**

- [ ] P7D-T01: Audit every numeric/novelty/usefulness claim against sources/results and scope; remove unsupported guarantees.
- [ ] P7D-T02: Check anonymity, rights/privacy/secrets and manuscript/artifact/command consistency; independently reproduce key results if support is available and record whether it happened.
- [ ] P7D-T03: Verify live venue scope/rules/deadline/publication arrangement at submission time, rather than relying on a historical CFP.
- [ ] P7D-T04: Retain submission evidence and hashes; do not call a submitted/preprint manuscript accepted or published.

**Research output required for PASS:** Reviewed manuscript, reproducibility artifact, claims ledger and actual submission record. RP-01 remains pending.

**Demonstration:** Trace the main paper claims to code/data/comparisons and show submission evidence without account credentials.

**If the gate fails or is blocked:** Revise before submission if evidence or legitimate venue fit is missing. A preprint does not close the peer-reviewed-publication requirement.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

### P7e - Reviews, revisions, acceptance and published paper

**Entry gate:** P7d PASS; review/publication is externally timed.

**Build checklist**

- [ ] Respond to reviewers with honest corrections and justified additional work, versioning changes and retaining the original frozen results.
- [ ] If rejected, record reasons, improve the work and pursue a suitable legitimate subsequent venue under its rules.
- [ ] Complete accepted-version/camera-ready/artifact/presentation requirements and update the college deliverable package.
- [ ] Close RP-01 only when the peer-reviewed paper is actually published and its bibliographic record is retained.

**Required verification**

- [ ] P7E-T01: Map each review response to a justified change/explanation and reopen/rerun affected earlier gates when the method/results change.
- [ ] P7E-T02: Label amendments/new exploratory work and test exposure correctly; do not hide earlier contrary results.
- [ ] P7E-T03: Verify accepted/published paper, source/artifact versions and access/publication obligations match.
- [ ] P7E-T04: Record a real published identifier/URL with peer-review venue evidence. A submission receipt or acceptance email is not a publication record.

**Research output required for PASS:** Published peer-reviewed DriftWatch paper and maintained reproducibility package; timing is not guaranteed, but the requirement stays open until satisfied.

**Demonstration:** Open the actual publication record and trace its principal results to the archived artifact.

**If the gate fails or is blocked:** Remain in review/revision while pending. Never bypass peer review or choose a guaranteed-acceptance outlet just to declare completion.

**Exit:** Complete every build/check item and the common definition of done; log the evidence and PASS before the next dependent phase starts.

## 6. Requirements carried through the gates

Every row is a final requirement. An implemented adapter tested only with fixtures is recorded as **implemented / live integration unverified**, not fully delivered. Requirements can be scheduled into the later hardening period if the month overruns, but none is silently deleted.

| ID  | Pitched/additional capability           | Main phase           | Required evidence                                                                                                                                                                                           |
| --- | --------------------------------------- | -------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| I01 | ADR Markdown                            | P2a, P2c             | Supported-format import; revision/span retained; parser failure and reviewed assumptions visible.                                                                                                           |
| I02 | Source code                             | P2a, P2c             | Bounded snapshots/patches with path/revision and source-linked retrieval; no source execution.                                                                                                              |
| I03 | Commits/pushes                          | P2c                  | Initial backfill, signed webhook updates and reconciliation; duplicate/reordered events safe.                                                                                                               |
| I04 | Pull requests                           | P2c                  | Metadata, changes and supported review/comment content; distinguish proposed and merged state.                                                                                                              |
| I05 | Issues                                  | P2c                  | Text/comments with source versions; reported claims distinguished from direct measurement.                                                                                                                  |
| I06 | Discussions                             | P2c                  | Separate API collector and pagination; unavailable/disabled Discussions explicitly not applicable.                                                                                                          |
| I07 | Configuration                           | P2a, P2c             | Docker/Kubernetes/build/runtime config paths; `.env`, credentials and secret-bearing paths excluded by default.                                                                                           |
| I08 | Documentation/tests                     | P2a, P2c             | Retrievable content; test code does not prove a passing execution; any CI result has separate run provenance.                                                                                               |
| B01 | Webhook/API ingestion                   | P1a, P2c             | Durable receipt/job, asynchronous collection, visible stage progress and errors.                                                                                                                            |
| B02 | Change detection/relevance              | P2a, P2c, P4a        | Successful-cursor comparisons, recorded filtering reasons, bounded rescan path for misses.                                                                                                                  |
| B03 | Evidence retrieval/vector search        | P4a                  | Time/tenant-scoped lexical and vector retrieval; empty/partial/failed searches distinct.                                                                                                                    |
| B04 | LLM assumption analysis                 | P4b                  | Structured relation proposals, validated citations, abstention and failure outcomes.                                                                                                                        |
| B05 | Aggregation/confidence/change detection | P3b, P4c             | Versioned scoped statuses, uncertainty/freshness, history and reasoned changes. Model confidence labeled uncalibrated unless validated.                                                                     |
| B06 | Recommendations                         | P4c, P5b             | Evidence-linked ADR review, investigation/tool/check suggestions and missing-measurement requests; no automatic redesign verdict.                                                                           |
| S01 | Relational database                     | P1a-P1b, P2b, P6a    | PostgreSQL migrations, integrity, tenant scope, history and tested restore.                                                                                                                                 |
| S02 | Vector database                         | P4a                  | pgvector supplies logical vector storage; embedding versions, deletion, scope and index rebuild tested.                                                                                                     |
| S03 | Scheduled monitoring                    | P1b, P2c, P3b        | Configurable repo scans and telemetry evaluations survive restart and show last success/failure.                                                                                                            |
| S04 | External LLM                            | P4b                  | One live configured provider path verified on authorized content; secrets/cost limits; fixture failure tests.                                                                                               |
| U01 | GitHub authorization                    | P2b                  | User identity and installation/repository permissions enforced; revocation stops collection.                                                                                                                |
| U02 | ADR/assumption views                    | P2a, P5a             | Source view, explicit/inferred labeling, reviewed edits and version history.                                                                                                                                |
| U03 | Dashboard                               | P5a                  | Repo/service/environment filters, scoped status, freshness and coverage; unknown never displayed as healthy.                                                                                                |
| U04 | Evidence/explanations                   | P1a, P4c, P5a        | Claims linked to retained source locators and context; unavailable sources surfaced.                                                                                                                        |
| U05 | Historical trends                       | P3b, P5a             | Immutable assessment timeline with windows, versions and reasons.                                                                                                                                           |
| U06 | Alerts/notifications                    | P5b                  | In-app plus one external adapter; subscription, episode deduplication, cooldown, retry and audit trail. Authorized recipients only.                                                                         |
| U07 | Review/investigation workflow           | P2a, P5b             | Acknowledge, dismiss with reason, request evidence, record ADR review without rewriting assessment.                                                                                                         |
| R01 | Runtime connection                      | P3a                  | Read-only telemetry connector; repository/service/environment/deployment binding.                                                                                                                           |
| R02 | Traffic/workload checks                 | P3b                  | Validated metric, unit, aggregation/window and repeatable normal/violation checks.                                                                                                                          |
| R03 | Missing/stale/partial telemetry         | P3b                  | Distinct uncertainty reasons; genuine zero traffic distinguished from unavailable measurements.                                                                                                             |
| R04 | Combined evidence                       | P4c                  | Wrong service/version/environment, future and stale evidence excluded or uncertain.                                                                                                                         |
| N01 | Security/data lifecycle                 | P1a-P6b              | Authorization, signed webhooks, injection/SSRF defenses, safe rendering, redaction, retention and deletion checks.                                                                                          |
| N02 | Reliability/budgets/operability         | P1a-P6b              | Recovery/retries/limits, own-system telemetry, backup, deployment runbook and cost controls.                                                                                                                |
| E01 | Research/reproducibility                | Every phase; P7a-P7e | First-month research outputs, frozen protocol, defensible reference labels, fair baselines, held-out results and runnable artifact supporting actual claims. RP-01 below additionally requires publication. |

**RP-01 â€” Required publication outcome:** at least one peer-reviewed DriftWatch paper published through a credible open-access route, with publication evidence recorded. This cross-cutting requirement supplements the 32 product/reproducibility rows. A demo, preprint, submission or acceptance alone does not close it; legitimate revisions and subsequent submissions remain required work if needed.

## 7. Commands available today and tests to add later

The following commands already exist. Run from the repository root with documented prerequisites:

```powershell
# Start local services without replacing existing credentials or data.
.\scripts\dev.ps1

# Current regressions and application checks; install app/dev extras first.
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_application.py -v
.\.venv\Scripts\python.exe -m ruff check src/driftwatch/application tests/test_application.py scripts/browser_smoke.py scripts/verify_local.py

# Actual Compose restart/failure and desktop/mobile browser checks.
.\.venv\Scripts\python.exe scripts/verify_local.py
.\.venv\Scripts\python.exe scripts/browser_smoke.py --channel chrome

# Reproducible frontend install and type/production build.
npm --prefix web ci
npm --prefix web run build
```

Set `DRIFTWATCH_TEST_DATABASE_URL` only to an explicit engineering test database for PostgreSQL checks; never paste credentials into shared logs. See the [development guide](../development/LOCAL_DEVELOPMENT.md). SQLite-only execution cannot close PostgreSQL integration. Browser checks need installed Chrome or a configured Playwright browser.

P2a-P7 test scenarios are **tests to implement and execute with their features**, not claims that future test files/commands already exist. Add focused meaningful coverage and CI checks per increment; never use an empty passing test to close a checklist. Full regressions are required for gate closure, but documentation-only clarification does not justify needless repeated runtime runs.

## 8. Final integrated acceptance scenarios

Run all A01-A13 together in P6b on the same release candidate. Earlier applicable checks do not replace this final run. Use frozen fixtures or explicitly authorized live integrations. Tests and demonstrations are engineering evidence; research claims require the separate study.

| ID  | Scenario and expected outcome                                                                                                                                              | Requirements                         |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------ |
| A01 | Import all eight repository source groups, retain exact provenance and retrieve each. Disabled Discussions is tested separately from a live Discussion import.             | I01â€“I08, B01, U01â€“U02      |
| A02 | Duplicate/reorder/omit webhooks; scheduled reconciliation converges without duplicate logical assessments.                                                                 | B01â€“B02, S03, N02               |
| A03 | Support/contradiction/irrelevance/insufficiency/conflict fixtures produce scoped outcomes and traceable explanations.                                                      | B03â€“B05, S02, S04, U03â€“U04 |
| A04 | Normal and sustained excessive traffic on a mapped target generate expected evidence/alerts; assumption failure does not automatically condemn the architectural decision. | R01â€“R02, B05â€“B06, U06      |
| A05 | Stop/restore telemetry; distinguish genuine zero from missing/stale values; preserve past assessments.                                                                     | R03, S03, U03, U05                   |
| A06 | Reject or mark uncertain wrong environment/version and future/unavailable-at-time evidence.                                                                                | R04, B03â€“B05, U05               |
| A07 | Inject source instructions/fake citations/malformed model responses; no unapproved actions or confident unsupported status results.                                        | B04, S04, N01                        |
| A08 | Provider timeout/quota exhaustion/invalid credentials remain auditable, bounded and retryable without false success.                                                       | S04, N02                             |
| A09 | Repeated alerts, acknowledgment, recovery and recurrence follow episode/cooldown policy; recommendations link correctly.                                                   | B06, U05â€“U07                    |
| A10 | Two workspaces cannot access each other's API IDs, search/vector results or caches; revoked access is enforced.                                                            | U01, S01â€“S02, N01               |
| A11 | Worker crash/restart, database restore and vector rebuild preserve consistent provenance; measure recovery time and loss window.                                           | S01â€“S03, N02                    |
| A12 | Documented deletion removes source/derived/vector/cache content appropriately; retained audit metadata cannot reconstruct deleted content.                                 | S01â€“S02, N01                    |
| A13 | Clean clone starts local stack and reproduces demo/export without Codex; external dependencies and model variability explicit.                                             | E01, N02                             |

Additional checks cover pagination, clock/time-zone normalization, metric units/counter resets, large/binary/archive inputs, SSRF/redirect handling, safe Markdown/HTML rendering, query parameterization, credential redaction, browser session protection and dependency vulnerabilities. Passing these reduces known risks; it does not prove that no loopholes exist.

## 9. Handoff and distinct completion states

The completed system must run without the coding-assistant subscription. Retain source backups, locks/images/migrations, sanitized configuration, setup/stop/recovery guides, complete demo/replay/export commands, baseline/experiment/analysis commands and a remaining-work record. Hosting and external APIs have separate access/cost dependencies.

The 32-row register has staged closure: all product functionality and the engineering part of E01 must pass P6b; E01's scientific evaluation closes in P7c; the manuscript/submission is P7d; actual publication closes RP-01/P7e. Whole-project completion requires all of them. This avoids making a product demo stand in for research or introducing a dependency cycle between product and paper work.

Implementation exists, engineering acceptance passed, research evaluated and paper published are different states. P6b closes product delivery; P7e closes RP-01. The original public-repository study retains its own M0/data gates and must not be retroactively relabeled as runtime evaluation. If dates slip, carry the unfinished gate forward rather than relabel it complete.

## 10. Gate record template

Use [PHASE_GATE_LOG.md](PHASE_GATE_LOG.md) for durable summaries. This template does not claim a run occurred:

```yaml
phase: P1a
state: NOT_STARTED
source_commit: null
dirty_source_manifest: null
recorded_at_utc: null
reviewer: null
environment_and_locks: null
migration_revision: null
checks_executed: []
research_output_paths: []
blocking_defects: []
nonblocking_followup_with_reason: []
evidence_directory: null
next_phase_permitted: false
```

Before PASS, fields must identify actual evidence and checks must cover the required verification IDs. Nulls/empty arrays are unrecorded, not successful outcomes. Record failed attempts and superseding results without erasing earlier evidence. Never invent logs, labels, participants, timestamps or metrics to populate this record.

## 11. Risks and replanning

| Risk                                                | Signal                                                     | Response                                                                                                                          |
| --------------------------------------------------- | ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| One-month integration target exceeds solo capacity  | Weekly completed work below forecast                       | Reforecast; retain buffer; carry explicit incomplete requirements into following months. Do not call mocks complete integrations. |
| Close research already covers proposed contribution | Direct comparison removes claimed gap                      | Refine empirical question/dataset/evaluation; product work continues; no unsupported novelty claim.                               |
| Too few measurable real ADR assumptions             | Low pilot eligibility or interpretation disagreement       | Report funnel; choose bounded assumption class; distinguish researcher-authored scenarios; adapt paper route.                     |
| No deployed external app                            | Already known                                              | Use owned instrumented targets and labeled synthetic workloads; limit real-world generalization.                                  |
| Subscription ends before transfer                   | Startup/reproduction still depends on chat or manual steps | Protect P6 packaging time; complete runbooks, locks, demo and backup early.                                                       |
| Real provider access unavailable                    | Missing GitHub App/LLM/notification credentials            | Build fixture-tested adapter, record exact blocker, verify live later; requirement remains open.                                  |
| Misinterpreted assumption                           | Wrong metric/unit/scope/window                             | Reviewed specifications, manual/template baselines and abstention.                                                                |
| Unfair scientific comparison                        | Combined method gets information withheld from others      | Separate source-availability tests from method comparisons; include manual telemetry baseline.                                    |
| Leakage/wrong deployment                            | Future edits or wrong revision enter result                | Immutable versions, event/availability/window fields, binding and leakage tests.                                                  |
| Misleading support/confidence                       | Empty/stale evidence gets a healthy badge                  | Separate status/freshness/coverage, reason codes and calibrated vs raw confidence.                                                |
| API limits and gaps                                 | Incomplete pages/repeated failures                         | Durable cursors, bounded retry, reconciliation and explicit coverage.                                                             |
| Sensitive content exposure                          | Credentials/private text in logs/provider payloads         | Allowed sources, redaction, transfer controls, scoped credentials and deletion checks.                                            |
| Expense exceeds budget                              | Dispatch approaches caps                                   | Guard calls, cache safely, defer visibly; preserve fair experiment budget.                                                        |
| Solo ground truth lacks independence                | Only developer labels model outputs                        | Arrange independent reviewers; preserve blind initial labels; report limitations if unavailable.                                  |
| Happy-path-only demo                                | Failures under restart/gaps/replay                         | A01â€“A13 and clean-environment reproduction mandatory before final release.                                                   |
| Publication after college deadline                  | Venue review cycle extends beyond hand-in                  | Deliver full manuscript/submission evidence; distinguish submission, acceptance and publication.                                  |

The developer owns engineering decisions; independent research review is a separately arranged resource. A mitigation written here is not proof that a risk is closed.

## 12. Next implementation session

1. Read current status and P0/P1a/P1b closure evidence in the gate log.
2. Continue P2a from the verified review/bridge/file-comparison increments: finish semantic claim re-confirmation across imports and the remaining live finalized-human, mutation, timing and failure cases.
3. Implement and test every P2a build/check item and its required research output; preserve legacy semantics and pilot records.
4. Record its real gate outcome before P2b. Retain failed evidence and fix P2a before advancing.
5. Continue research preparation/reviewer arrangements without bypassing formal research prerequisites.

Routine gate closure is evidence-driven and does not add an approval request. Overall publication remains required and pending until P7e.
