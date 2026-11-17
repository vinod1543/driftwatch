# Documentation guide

## Current product authority

Read [MASTER_PLAN.md](planning/MASTER_PLAN.md) first. Its companion [delivery plan](planning/FULL_SYSTEM_DELIVERY_PLAN.md), [architecture](architecture/FULL_SYSTEM_ARCHITECTURE.md) and [research plan](research/FULL_SYSTEM_RESEARCH_PLAN.md) describe the complete product and proposed evaluation. [PROJECT_STATUS.md](../PROJECT_STATUS.md) records actual implementation and checks; the [decision log](planning/DECISION_LOG.md) records current choices.

Requirements and engineering acceptance checks live in the delivery plan. Component/data/time/security decisions live in the architecture. Research hypotheses, comparisons and measurement rules live in the research plan. Other documents should link to those definitions rather than create competing versions.

The delivery plan now defines 20 smaller phase steps with required tests and research outputs. [PHASE_GATE_LOG.md](planning/PHASE_GATE_LOG.md) records actual gate attempts; a planned checklist or historical test count is not a new PASS. Product and formal research branches retain their own prerequisites, and submission joins completed product and evaluation evidence.

The [local development guide](development/LOCAL_DEVELOPMENT.md) documents the implemented application slice, startup, API and verification commands. It describes actual behavior; unimplemented planned integrations remain identified in project status.

Research is mandatory from week one. RP-01 requires at least one peer-reviewed DriftWatch publication; a completed product, preprint or submission alone does not satisfy it. The research plan defines first-month research outputs alongside implementation, and the later evaluation/review work continues toward publication.

## Retained repository-study protocol

The original repository-only pilot is a separate, unexecuted study. Keep these records because existing schemas, code and provenance depend on their definitions:

- [M0 decision](planning/M0_DECISION_RECORD.md): the original approved working defaults; not an authorization to skip research/data prerequisites.
- [Feasibility protocol](research/FEASIBILITY_PILOT.md), [execution plan](research/PILOT_EXECUTION_PLAN.md), [runbook](research/PILOT_RUNBOOK.md) and [preflight checklist](research/PILOT_PREFLIGHT_CHECKLIST.md).
- [Pilot data dictionary](research/PILOT_DATA_DICTIONARY.md) and [annotation guidelines](research/ANNOTATION_GUIDELINES.md): field/label semantics for the existing CSV contracts.
- [Literature audit plan](research/LITERATURE_AUDIT_PLAN.md), [search log](research/LITERATURE_SEARCH_LOG.md) and [related-work matrix](research/RELATED_WORK_MATRIX.md): supporting research records, with their stated verification limits.

The pilot's stop/proceed rules apply to that study. They do not make the final dashboard, recommendations or runtime connector optional. New combined-evidence experiments require a prospectively versioned protocol; they do not silently replace historical records.

## Source, data and history

- [Source modules](../src/driftwatch/) and [tests](../tests/) contain the existing engineering foundation.
- [Offline demonstration](../examples/synthetic_offline_demo/README.md) contains engineering fixtures, separate from research observations.
- [Pilot templates](../data/pilot/templates/) remain header-only. [Metadata discovery](../data/pilot/metadata_discovery/2026-10-18/) contains raw outputs and audit provenance; apparent `initial`/`retry` files are not disposable duplicates.
- [Archive guide](archive/2026-11-03/README.md) indexes superseded plans, dated review memos and the earlier long status/decision logs. Historical statements such as "no code exists" or "dashboard excluded" do not describe current project state.

Public-repository acquisition, external processing and human studies follow the applicable source/data protocol. Engineering can begin on project-owned fixtures and the local demo without pretending that the public-repository pilot has passed its gates.
