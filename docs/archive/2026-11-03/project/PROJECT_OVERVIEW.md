# DriftWatch Project Overview

> **Current direction — 3 November 2026:** DriftWatch is planned as the complete college-pitched web product, with repository/runtime evidence, all six analysis stages, dashboard, history, alerts and recommendations, plus a separately evaluated research contribution. Start with the [master plan](../../../planning/MASTER_PLAN.md) and [delivery coverage matrix](../../../planning/FULL_SYSTEM_DELIVERY_PLAN.md). Existing offline code is present; see [project status](../../../../PROJECT_STATUS.md). The research-only overview below is historical. Its no-code statements and product exclusions are superseded.

**Document state:** Planning document. This describes the proposed project, not a deployed or implemented system.

## Evidence and status

- **Confirmed:** The project is named DriftWatch: *Evidence-Grounded Monitoring of Architectural Decision Assumptions from Repository Evolution*. The workspace contains planning documents only; no product code, benchmark, verified citations, or results have been established.
- **Proposed:** The scope and outputs below are a working direction for review.
- **Open:** Research novelty, pilot feasibility, operational definitions, and final scope remain undecided.
- **Decisions awaiting approval:** Pilot frame and thresholds, annotation/temporal rules, and whether evidence supports moving beyond the feasibility stage.
- **Implemented / verified / evaluated:** No application functionality has been implemented, no product tests have been run, and no empirical evaluation has taken place.

## Problem and motivation

Architectural Decision Records (ADRs) preserve decisions, context, and rationale. Over time, the repository accumulates commits, pull requests, issues, source changes, configurations, and documentation that may bear on assumptions made when a decision was adopted. Those signals are distributed, time-dependent, and not necessarily explicit or consistent.

DriftWatch proposes to help researchers and software practitioners connect a decision's assumptions to later repository evidence. The aim is not to declare an architecture healthy or unhealthy. It is to make an evidence trail inspectable and assess how well a specific assumption is supported, contradicted, or unresolved within a defined evidence scope.

The motivation has two parts: reduce the manual effort of tracing assumptions through repository history, and investigate empirically whether the resulting assessments can be made reliably. Whether there is sufficient data and a novel research contribution is not yet known; see the [research specification](../research/RESEARCH_SPECIFICATION.md), [literature audit plan](../../../research/LITERATURE_AUDIT_PLAN.md), and [feasibility pilot](../../../research/FEASIBILITY_PILOT.md).

## Intended users

- **Researchers** designing and evaluating methods for ADR assumption and evidence analysis.
- **Architects and maintainers** reviewing historical assumptions against repository changes.
- **Annotators / domain reviewers** establishing a human-labeled benchmark and adjudicating difficult cases.

These are intended user groups, not evidence of validated demand.

## Intended outputs

The proposed research prototype may produce:

1. A repository-scoped inventory of candidate ADRs and decisions.
2. Assumption candidates linked to their ADR passages and temporal context.
3. Evidence-artifact candidates with source, timestamp, revision, and retrieval provenance.
4. Explicit evidence-to-assumption relation labels and a conservative aggregate status: `SUPPORTED`, `CONTRADICTED`, or `UNCERTAIN`.
5. An auditable record of exclusions, errors, and unresolved cases for analysis.

An assessment concerns a claim and its defined evidence scope. It is not a recommendation to redesign an architecture. Recommendations and a dashboard are out of the MVP pending a measurable justification.

## Core distinctions and boundaries

### Assumption validity is not architectural conformance

**Architectural conformance** asks whether an implementation follows an architectural decision or its stated constraints. **Assumption validity** asks whether a proposition on which a decision's rationale depended remains supported by later evidence, in a specified scope and time period. An implementation may conform to a decision whose assumption is no longer supported; it may also deviate while the assumption remains valid. These are distinct analytical questions and must not be conflated.

A contradicted assumption does not automatically make its associated decision wrong. The decision may have been reasonable given information available at the time, its benefits may remain, or circumstances may have changed. DriftWatch should report evidence and uncertainty for human review, not render a decision verdict.

### In scope for the proposed research prototype

- ADR identification in selected repositories.
- Extraction or annotation of decision assumptions.
- Retrieval of later repository artifacts within an explicit time window.
- Evidence relevance and relation assessment with traceable provenance.
- Human annotation and evaluation of reliability.

### Out of scope unless justified and approved

- Automatic architecture redesign, conformance checking, or decision approval.
- Claims about production runtime behavior from repository artifacts alone.
- Treating missing or inaccessible evidence as contradiction.
- Multi-agent orchestration or mandatory external monitoring infrastructure.
- Dashboard and recommendation functionality absent a measurable research need.

## Working terminology

Use the controlled terms in the [annotation guidelines](../../../research/ANNOTATION_GUIDELINES.md). Evidence relation labels are `SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, and `INSUFFICIENT`. Aggregate assumption statuses are `SUPPORTED`, `CONTRADICTED`, and `UNCERTAIN`. A missing artifact, failed retrieval, outdated artifact, and actual contradiction are different states.

## Review gates

Full implementation is conditional on approval of the pilot protocol and its provisional thresholds, evidence that a benchmark is feasible, and a literature-informed research-scope decision. See the [implementation plan](../planning/IMPLEMENTATION_PLAN.md) and [decision log](../../../planning/DECISION_LOG.md).
