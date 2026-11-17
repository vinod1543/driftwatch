# Risks and Mitigations

> **Current register — 3 November 2026:** use the full-product risks and acceptance checks in [FULL_SYSTEM_DELIVERY_PLAN.md](../../../planning/FULL_SYSTEM_DELIVERY_PLAN.md) and [FULL_SYSTEM_ARCHITECTURE.md](../../../architecture/FULL_SYSTEM_ARCHITECTURE.md). The register below is historical research-prototype context. In particular, mitigation by excluding dashboard/recommendations is superseded by the user's full-scope requirement; manage that effort through phased implementation and explicit acceptance checks instead.

**Document state:** Proposed risk register. Likelihood and impact ratings are qualitative placeholders, not measured estimates.

## Evidence and status

- **Confirmed:** Feasibility, novelty, annotation reliability, and system performance have not been established.
- **Proposed:** Risks, controls, and validation methods below.
- **Project-lead-approved defaults:** M0 pilot protocol defaults were approved on 2026-10-17; see [M0_DECISION_RECORD.md](../../../planning/M0_DECISION_RECORD.md) and [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md).
- **Open:** Risk owners, ratings, budget, actual data-handling readiness, any applicable ethics review, and residual-risk acceptance at later gates.
- **Implemented / verified / evaluated:** No mitigation has been implemented or validated; no risk register review has occurred.

## Register

| ID | Risk | Mitigation | Validation / trigger |
|---|---|---|---|
| R1 Research novelty | The task substantially overlaps prior work or contribution is too incremental. | Complete remaining literature verification and compare tasks, data, methods, temporal handling, and evaluation before claiming novelty. | Verified matrix and project-lead contribution-gate review before benchmark design. |
| R2 Benchmark feasibility | Too few ADRs contain identifiable/checkable assumptions or later evidence. | Follow the approved staged pilot and joint thresholds; report absolute counts, repositories, annotation/access feasibility, ambiguity, and contextual percentages; one expansion maximum only under the predeclared inconclusive criteria. | Pilot funnel and documented proceed/expand/revise/stop decision. |
| R3 Sampling bias | Selecting only successful/superseded/clear ADRs overstates feasibility or performance. | Use seed `20261017`, a recorded candidate-frame source/query and randomized order, date bands where feasible, and predeclared eligibility; screen before outcomes and retain all candidates/exclusions. | Audit frame hash, selection log, revisions, deviations, and inclusion/exclusion patterns. |
| R4 Annotation ambiguity | Assumptions and labels cannot be applied consistently. | Double-annotate at least 20 prespecified repository-diverse evidence bundles where available; preserve original labels/adjudication; use descriptive agreement, not an arbitrary pass threshold. | Category-level disagreement, prevalence, confusion, agreement measures, unresolved-case rate. |
| R5 Missing evidence misread | Repository silence/access failure is labeled contradiction. | Separate retrieval outcomes from relation labels; require direct evidence for contradiction; explicit tests and review. | Adversarial cases for no results, denied access, and partial failure. |
| R6 Temporal leakage | Future ADR edits/artifacts leak into evidence or model inputs. | Snapshot revisioning, explicit cutoff, separate event/retrieval times, grouped temporal/repository splits. | Automated cutoff tests; manual leakage audit on held-out sample. |
| R7 Evidence validity | Repository artifacts do not establish runtime or external truth. | Bound claims to the artifact and scope; distinguish direct/indirect evidence; no conformance/decision verdict. | Reviewer audit of rationale and claim wording. |
| R8 Data access / durability | Deleted, private, rate-limited, or changing sources break reproducibility. | Prefer approved public snapshots; record immutable revisions, source manifests, access errors and retrieval dates. | Re-fetch/replay tests; report unavailable items. |
| R9 Licensing / privacy / ethics | Collected text or identities cannot lawfully/ethically be stored or released. | Before any collection, verify source artifact/version/provenance and terms; document data minimization, access, retention/deletion, and any applicable ethics requirements. M0 approval did not complete these checks. | Documented readiness review before collection or public release; unresolved blocker means do not proceed. |
| R10 Security / secrets | Tokens or sensitive repository content leak through logs, exports, prompts, or dependencies. | Least privilege, secret storage, redaction, no secrets in prompts/artifacts, threat model, restricted data handling. | Secret scanning and access/log review before release; incident plan. |
| R11 Prompt injection / untrusted content | ADRs/issues/code contain adversarial instructions that affect LLM behavior. | External LLM processing of collected text is disabled by default during the pilot. Any exception requires rights, provider-term, privacy/security, and prompt-injection review plus explicit project-lead approval; treat source text as data, not instructions. | Recorded approval and adversarial evaluation before any external model use. |
| R12 LLM reliability | Hallucinated evidence, unstable output, bias, or overconfidence produces false status. | Retrieval-grounded output, provenance validation, abstention, deterministic aggregation, model-version logging, human benchmark. | Held-out stage-wise metrics, calibration/abstention and error analysis. |
| R13 Cost / rate limits | Broad GitHub collection or LLM inference exceeds budget or access quotas. | Pilot narrow sources, cache permitted snapshots, estimate costs, cap retrieval, compare non-LLM baselines. | Measure cost/latency per case and project scenarios before scale. |
| R14 Engineering complexity | Premature infrastructure delays research and creates maintenance burden. | Minimal batch pipeline, portable data model, defer dashboard/services/orchestration until justified. | Architecture review at each gate; compare complexity to requirement. |
| R15 Metric validity | Aggregate accuracy obscures rare contradiction errors or abstention failures. | Per-class metrics, confusion matrices, uncertainty/coverage measures, grouped analysis, confidence intervals. | Preregister primary metrics and inspect false contradiction cases. |
| R16 Publication overclaim | Exploratory pilot or benchmark is described as representative, causal, or novel without support. | Version hypotheses, distinguish exploratory/confirmatory, report limitations, citations verified, claims traceable to results. | Internal methods/results review and claim-to-evidence audit. |
| R17 Dashboard/recommendation scope creep | Product features consume effort without scientific need or imply prescriptive authority. | Exclude from MVP unless a measurable RQ and acceptance criteria justify inclusion. | Decision-log approval and separately evaluated requirement. |
| R18 Environmental / dependency risk | Unapproved dependencies or environment modifications compromise reproducibility/security. | Defer dependency choices to implementation gate; use existing approved environment and lock versions; review provenance. | Dependency review/SBOM and reproducible setup at implementation stage. |

## Review cadence and residual risk

Review before pilot screening, before full data collection, before external model use, and before release. The project lead owns routine project decisions; identify and meet any applicable independent legal/ethics obligations. Assign an owner and residual-risk decision when implementation begins. A mitigation is not considered effective merely because it is documented; record its validation evidence and update [PROJECT_STATUS.md](../../../../PROJECT_STATUS.md) only when appropriate.
