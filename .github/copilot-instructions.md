# DriftWatch Copilot Instructions

These are repository-scoped instructions for GitHub Copilot experiences and other coding agents that load `.github/copilot-instructions.md`. They do not configure tools that do not support or load this file.

## Start each substantial task

1. Read the root `PROJECT_STATUS.md` and these instructions before work begins.
2. Read the relevant approved decision records, research protocols, and source documents for the task. Do not rely on prior chat summaries when the current files can be inspected.
3. Treat approved project decisions and protocols as authoritative. Do not silently reverse or weaken them.
4. For narrowly scoped questions or changes that do not alter project state, inspect only the relevant context and avoid unnecessary documentation churn.

## Work, evidence, and validation

- Perform the requested work within its authorized scope. Do not infer implementation, research, data, or results from plans.
- Validate affected documentation, links, consistency, and relevant tests as appropriate. Run only checks authorized by the task and report their actual outcomes.
- Never claim a feature, test, integration, literature check, data-rights review, or behavior was verified unless it was actually checked.
- State remaining uncertainty, failed or incomplete checks, and blockers explicitly.
- At the end of substantial work, report files changed, validation performed, unresolved blockers, and the recommended next step.

## Keep project records synchronized

- Update `PROJECT_STATUS.md` when a meaningful milestone, blocker, status label, research or implementation state, or next step changes. The status file records current state; do not hardcode changing project state in these instructions.
- Update `docs/planning/DECISION_LOG.md` when a material project decision is made or changed. Do not record routine implementation choices as project decisions.
- Update relevant research, architecture, planning, risk, or implementation documents when their content changes. Do not edit unrelated files merely to create activity.
- For literature work, update the applicable search log and preserve the distinction between full-text, abstract, metadata, artifact/README, and unresolved lead verification.
- Keep uncertainty explicit. Do not mark an audit complete, novelty established, a pilot started, or implementation verified without supporting evidence.

## DriftWatch scope and data constraints

- No dummy, synthetic, fabricated, mock, or placeholder research data. Never create fake records, sample annotations, or invented metrics.
- Blank schema templates may be created during preparation, but must not be populated with invented research records.
- Do not start feasibility-pilot screening, collect repository data, or implement application functionality unless the current project gate and explicit task authorization permit it.
- The project lead's approved M0 decisions remain authoritative unless the project lead explicitly changes them. Consult `docs/planning/M0_DECISION_RECORD.md` and the current protocol documents; do not duplicate changeable protocol details here.
- Keep actual decision-adoption time distinct from the first ADR-introducing commit. The latter is only a labelled proxy when adoption time is unknown; proxy-relative evidence does not prove evidence postdates actual adoption.
- Missing evidence, empty searches, retrieval failures, partial retrieval, and temporal uncertainty do not imply contradiction. Keep artifact-level relation labels distinct from aggregate assumption statuses.
- External LLM processing is approved only under the safeguards in `docs/planning/DECISION_LOG.md` D-2026-11-17-01: openly licensed public ADR text and testbed metric catalogues only, free providers or a local model, no secrets, schema and catalogue validation of all outputs, and recorded exchanges. Anything beyond that still needs explicit project-lead approval.
- The current research and scope authority is `docs/planning/RESEARCH_STRATEGY_REVIEW_2026-11-17.md`. Infrastructure is frozen; prioritise the ACS method, testbed, baselines and experiment runner.
- Do not request faculty approval for routine project decisions already approved by the project lead.

## Scope of these instructions

This file provides repository-scoped guidance only to compatible agents that load it. It does not guarantee coverage of every editor, extension, external service, agent, or future task. Use the repository's current `PROJECT_STATUS.md` and approved records to determine project state and task authorization.
