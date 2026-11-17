# DriftWatch Research Preflight Approval-Request Package

**Draft date:** 2026-10-18  
**Purpose:** Provide coordinated request drafts for review and submission by the student project lead.  
**Package status:** Draft only. No request has been sent, no authority has approved a proposal, and no pilot activity is authorized by this document.

## How to use this package

Replace bracketed placeholders before submission:

- `[Institution name]`
- `[Recipient name/title]`
- `[Department or office]`
- `[Submission channel]`
- `[Project lead name]`
- `[Supervisor name]`
- `[Submission date]`
- `[Project identifier, if required]`

Send each tailored request through the institution's actual channel. Attach this package, the [preflight closure audit](DRIFTWATCH_RESEARCH_PREFLIGHT_CLOSURE_AUDIT_2026-10-18.md), and the referenced source records as appropriate. Keep written responses, conditions, and attachments in the restricted project operations record. Do not treat a sent draft, an unanswered request, or a general public policy as approval.

## Current state and non-negotiable pause

The canonical [preflight checklist](../../../research/PILOT_PREFLIGHT_CHECKLIST.md) remains **6 PASS / 10 UNRESOLVED / 0 FAIL**. The feasibility pilot remains **NOT STARTED** and **NOT READY TO START**. The closure audit classified the ten unresolved gates as:

- **Methodological decisions:** PF-02, PF-11.
- **External approvals or determinations:** PF-03, PF-05, PF-06, PF-07.
- **Internal actions after applicable permissions:** PF-04, PF-09, PF-10, PF-16.

No unresolved gate has been reassessed as `PASS`. Until the applicable determinations are recorded and the protocol is frozen, the team must not retrieve ADR text, source code, issue or pull-request content, commit content, or other repository source material; select a final pilot sample; screen content; assign research cases; or populate pilot records.

## Common technical and research summary

### Research question and unit of analysis

DriftWatch provisionally asks:

> For explicitly documented, checkable assumptions in architectural decision records, how reliably can methods retrieve repository artifacts eligible under a declared historical cutoff and classify artifact-level evidence relationships, while preserving uncertainty and provenance?

The primary unit is one frozen explicit ADR assumption paired with a candidate later repository artifact or recorded search outcome within a declared repository snapshot and temporal scope. An evidence relationship (`SUPPORTS`, `CONTRADICTS`, `IRRELEVANT`, or `INSUFFICIENT`) is a judgment about one artifact-assumption pair. An assumption-level status (`SUPPORTED`, `CONTRADICTED`, or `UNCERTAIN`) is a separate conservative aggregation. Evidence absence, retrieval failure, incomplete history, and temporal uncertainty are not contradiction. A contradiction finding does not establish that the architectural decision was wrong.

The primary population is explicit assumptions. Inferred assumptions are secondary and must remain separate. The proposed feasibility sample targets approximately 40 ADRs across approximately 10 public repositories, using seed `20261017`, with a one-time conditional expansion of approximately 20 ADRs. These are project-lead-approved working defaults, not validated statistical thresholds or claims of representativeness.

### Proposed minimum collection

Subject to permissions and source-specific review, the minimum proposed material is:

- Candidate-frame provenance, discovery query/source, dates, and coverage limitations.
- Repository identifier and canonical URL, default branch, pinned commit/tree/blob revisions, and UTC capture time.
- The minimum ADR source span needed to identify and normalize an assumption, with its path, revision, introducing commit or closest reconstructable revision, and temporal limitations.
- Assumption classification, atomicity, checkability, observable implication, and screening rationale.
- Declared search scope, query/path, tool/API version, start/completion times, cutoff basis/time, result count, and retrieval outcome.
- For each candidate evidence artifact: stable native identifier or URL, immutable revision where available, source type, exact relevant span or locator, event timestamp and timestamp basis, retrieval timestamp, snapshot membership, and access/version uncertainty.
- Independent annotation records, adjudication records, disagreements, rationale, guideline version, and study pseudonyms.

Raw text, identities, email addresses, unrelated profile information, secrets, and substantial quotations are not minimum requirements. If a sensitive item or secret is encountered, the proposed procedure is to stop handling that artifact and follow an approved incident process; no such process is currently approved.

### Provenance and reproducibility

The proposed records retain source locators, repository and artifact identifiers, revision/tree/blob SHAs where available, event-time basis, retrieval time, snapshot cutoff, tool/API versions, search outcomes, exclusions, and protocol/component hashes. Hashes are provenance aids, not substitutes for license permission or proof of event time. Retrieval time must never be used as event time. If a revision is deleted, inaccessible, truncated, shallow, or otherwise unreconstructable, the record must preserve the attempt and limitation rather than silently substituting a current version.

The final protocol manifest, selected frame, guideline version, and ranked sample must be frozen and independently checked before search. None of those final freeze records exists yet.

### Minimization and external processing

Collection should be minimized because repository artifacts may contain contributor names, handles, email addresses, personal statements, third-party references, credentials, or unrelated sensitive material. Proposed controls include pseudonymous study IDs, field-level minimization, omission of unrelated personal data and secrets, restricted institutional storage, least-privilege accounts, access logging, controlled backups, deletion of raw working material under an approved schedule, and release only of cleared aggregate results or minimal source references.

These are **proposed safeguards, not approved controls**. The current workspace is under a OneDrive-named user path, and its suitability for research content has not been approved.

External LLM processing is disabled by the approved working defaults and repository instructions. No repository source content may be sent to an external LLM unless source rights, provider terms and retention, privacy/security, prompt-injection, and data-handling reviews are completed and the project lead gives explicit written approval. No such exception exists.

### Proposed annotation and evaluation

The draft procedure uses two independent annotators and an adjudicator, with initial labels preserved and annotators blinded to each other's labels and system predictions where feasible. The guidelines require calibration on two genuine eligible units outside the agreement subset, resolution of ambiguities, and a frozen version `1.0` with a hash before independent annotation. Synthetic examples cannot satisfy genuine-case calibration.

The proposed evaluation is stage-wise: assumption identification/extraction, evidence retrieval, evidence-relation classification, and aggregate status, with end-to-end provenance validity and abstention/uncertainty behavior reported separately. Candidate baselines include metadata/rule, lexical retrieval, simple classification, and retrieval-grounded methods. An external-LLM baseline is not available unless separately approved. Matching tolerances, denominators, treatment of `UNCERTAIN` and unanswerable cases, final baseline configurations, sample-size/power rationale, and benchmark splits remain draft or open. The feasibility pilot does not evaluate model performance.

## A. Internal project-lead methodology decision

**Decision owner:** `[Project lead name]`  
**Decision date:** `[Decision date]`  
**Subject:** Adopt the internal DriftWatch methodology decisions before protocol freeze

The project lead should review and record adoption of the internal methodology memo rather than delegate routine project-design choices to faculty. The [internal methodology decisions memo](DRIFTWATCH_INTERNAL_METHODOLOGY_DECISIONS_2026-10-18.md) records the decisions, rationale, alternatives, limitations, and remaining freeze requirements.

### Internal decisions recorded

1. ADRMiner is the primary candidate frame; GitHub metadata discovery is fallback/coverage evidence only and neither choice authorizes source-content acquisition.
2. The primary unit is an explicit, atomic, checkable ADR assumption with eligible later repository evidence; inferred assumptions remain separate exploratory cases.
3. Actual adoption time is preferred; the first ADR-introducing commit is a labeled proxy only. Proxy-relative evidence must not be described as definitively post-adoption.
4. The existing seeded/date-band sampling approach, target counts, shortfall handling, and one-expansion rule are retained without invented coverage claims.
5. Annotation is independent-first, preserves disagreements and retrieval uncertainty, and separates evidence relations from aggregate assumption status.
6. Pilot reporting is feasibility-only until later benchmark decisions establish comparable baselines, splits, denominators, matching rules, and sample-size justification.

### Internal record still required

The project lead should record the decision date, any amendments, and the eventual protocol version/hash. The following remain proposed or require later evidence: final frame selection, frame/sample manifest, guideline v1.0, role assignments, genuine calibration, independent subset selection, and PF-16 manifest verification.

### External boundaries

This internal decision cannot determine PF-03/PF-05 source rights or platform terms, PF-06 privacy/security/storage/retention, or PF-07 ethics/IRB applicability. Those requests remain directed to the responsible institutional authorities below. The pilot remains paused pending those determinations and all other preflight requirements.

## B. Draft request to the institutional ethics / IRB authority

**To:** `[Research ethics office / IRB / human-research authority]`  
**From:** `[Project lead name]`  
**Date:** `[Submission date]`  
**Subject:** Determination request for DriftWatch research using public software-repository records

Dear `[Recipient name/title]`,

I request a written institutional determination about whether the proposed DriftWatch feasibility pilot requires ethics review, approval, an exemption determination, or another institutional process. Please do not assume that public accessibility resolves this question.

### Proposed activity

DriftWatch is a research prototype studying whether explicitly documented architectural assumptions can be linked to later observable evidence in public software repositories. Subject to authorization, the team would use a reproducibly selected set of public GitHub repositories, ADRs, commits, pull requests, issues/comments, source/configuration/documentation/test changes, and their metadata. The intended primary unit is an explicit ADR assumption paired with a later repository artifact under a declared historical cutoff.

The material may contain contributor names, handles, email addresses, personal statements, URLs, timestamps, issue or pull-request text, and references to third parties. The proposed collection is minimized: only source spans and provenance needed for assumption identification, temporal eligibility, annotation, and reproducibility would be retained. Unrelated personal information and secrets would not be intentionally collected. External LLM processing is disabled by default.

The pilot is a feasibility exercise, not a clinical, intervention, or performance study. It would use two independent annotators and an adjudicator, with pseudonymous study IDs and restricted access if approved. Results would be reported conservatively and would not claim that repository evidence proves real-world truth or that an architectural decision was correct.

### Determination requested

Please answer:

1. Does this activity require ethics review, approval, exemption, registration, consultation, or another institutional process?
2. Does the answer change because repository records may contain identifiable contributor information or third-party personal statements?
3. Must a determination be obtained before metadata screening, before opening ADR text, or before retrieving later repository artifacts?
4. What limits apply to linkage, quotation, source spans, storage, sharing among annotators, retention, deletion, publication, or release of derived data?
5. What privacy, complaint, removal-request, or incident procedures must be followed?
6. Which documents, protocol version, data-management plan, or consent/waiver materials must accompany a formal submission?

### Evidence provided

- [DRIFTWATCH_RESEARCH_PREFLIGHT_CLOSURE_AUDIT_2026-10-18.md](DRIFTWATCH_RESEARCH_PREFLIGHT_CLOSURE_AUDIT_2026-10-18.md), including PF-06 and PF-07.
- [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md), especially the proposed minimum handling and data-handling sections.
- [FEASIBILITY_PILOT.md](../../../research/FEASIBILITY_PILOT.md), which states that screening has not begun.
- [ANNOTATION_GUIDELINES.md](../../../research/ANNOTATION_GUIDELINES.md), which describes the proposed units and labels.
- [rights-data-handling-gate.md](../../../../data/pilot/metadata_discovery/2026-10-18/rights-data-handling-gate.md), which records that no ethics determination exists.

### Requested record and pause

Please provide a written determination, conditions, required amendments, and the effective protocol/document version. Until that record is received and all other applicable gates are satisfied, the team will not retrieve ADR text, screen source content, annotate repository material, or begin the pilot.

Sincerely,  
`[Project lead name]`

## C. Draft request to institutional legal/IP or research-data authority

**To:** `[Institutional legal/IP or research-data office]`  
**From:** `[Project lead name]`  
**Date:** `[Submission date]`  
**Subject:** Source-license, platform-terms, and permitted-use determination for DriftWatch

Dear `[Recipient name/title]`,

I request a written determination of the rights and terms governing the proposed DriftWatch feasibility pilot. The project needs source-specific guidance rather than an assumption that public visibility or repository-level SPDX metadata grants permission for every proposed use.

### Sources and proposed purposes

The preferred candidate frame is an ADRMiner artifact, subject to verification of exact version, provenance, repository references, and terms. A predeclared GitHub code-search fallback is also documented, but the current metadata-only discovery is partial and does not establish source-content rights. The saved technical source-license review covers 128 repositories and 1,253 candidate paths, with preliminary categories including likely-compatible, ambiguous scope, no applicable grant found in the scoped scan, and restrictive/nonstandard terms. The review expressly states that no repository is legally cleared.

For eventually selected public repositories and exact revisions, the proposed purposes are:

1. Acquire the minimum ADR and later-artifact source spans needed for screening and annotation.
2. Temporarily store permitted material in approved restricted storage.
3. Share minimized bundles among four authorized project roles for independent annotation and adjudication.
4. Retain source locators, revision identifiers, hashes, labels, rationales, and approved metadata.
5. Quote only short passages if permitted and necessary for a paper.
6. Publish aggregate findings and, only if cleared, minimal quotations, locators, or derived data.
7. Delete raw source material and working extracts according to an approved schedule.

These are proposed purposes, not completed activities or permissions. The project will not copy or retain material merely because it is publicly visible.

### Determinations requested

Please advise:

1. How the rights in the ADRMiner software/artifact are distinguished from rights in ADR text originating in source repositories.
2. Whether repository-level SPDX metadata is sufficient for any proposed use, or whether each selected ADR and artifact requires exact file-scope and revision review.
3. Whether the proposed acquisition, restricted temporary storage, annotation sharing, quotation, retention, deletion, publication, and redistribution are permitted for each relevant source/terms category.
4. How to handle ambiguous scope, absent applicable license, restrictive/nonstandard terms, conflicting license evidence, notices, platform terms, and deleted or inaccessible revisions.
5. What attribution, notice, license, platform, or repository-owner conditions apply.
6. Whether a publication route must provide open access under the applicable platform research-use condition, and what publication license, repository deposit, embargo, fee, or no-mandatory-fee conditions must be verified.
7. Whether the planned release should be limited to aggregate results, locators, hashes, labels, or other derived records, and which source spans must never be released.
8. What written evidence and per-source fields must be recorded before PF-03 and PF-05 can be reassessed.

### Evidence provided

- [source-license-review.md](../../../../data/pilot/metadata_discovery/2026-10-18/source-license-review.md).
- [source-license-classification-audit.md](../../../../data/pilot/metadata_discovery/2026-10-18/source-license-classification-audit.md).
- [rights-data-handling-gate.md](../../../../data/pilot/metadata_discovery/2026-10-18/rights-data-handling-gate.md).
- [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md), candidate-frame, provenance, and data-handling sections.
- [PILOT_PREFLIGHT_CHECKLIST.md](../../../research/PILOT_PREFLIGHT_CHECKLIST.md), PF-03 and PF-05.
- [PILOT_DATA_DICTIONARY.md](../../../research/PILOT_DATA_DICTIONARY.md), repository-frame and provenance field definitions.

### Requested record and pause

Please provide a written determination, conditions, exclusions, required attribution, and the source-specific evidence format to retain. Until the applicable determination is recorded, the team will not retrieve ADR or later-artifact content, quote source text, share source spans, or publish derived source-linked material.

Sincerely,  
`[Project lead name]`

## D. Draft request to institutional privacy, security, and data-governance authority

**To:** `[Institutional privacy/security/data-governance office]`  
**From:** `[Project lead name]`  
**Date:** `[Submission date]`  
**Subject:** Review of DriftWatch data minimization, storage, access, retention, and release proposal

Dear `[Recipient name/title]`,

I request review and approval, or required amendment, of the proposed data-management and security controls for the DriftWatch feasibility pilot. The current project records describe safeguards as proposals only; no storage location or operational configuration has been approved.

### Proposed data and processing

If separately authorized, the team would collect a small, reproducibly selected set of public repository-derived records: minimum ADR and evidence spans, source locators and revision identifiers, timestamps and temporal bases, search outcomes, study pseudonyms, annotation labels, rationales, and adjudication records. Potential personal information includes contributor names, handles, email addresses, personal statements, URLs, issue/PR text, and third-party references. Secrets and unrelated personal information are not needed and should not be copied.

The proposed controls are:

- Institution-approved encrypted local or restricted institutional storage.
- Named individual accounts, MFA, automatic screen lock, least-privilege roles, and access logging.
- Four roles: project lead/data custodian, annotator A, annotator B, and adjudicator.
- Minimized bundles for annotators; no access to each other's initial labels; controlled adjudication handoff.
- No personal cloud, unapproved OneDrive/sync folder, public repository, hosted notebook, or external LLM.
- Controlled backups and documented access changes.
- A proposed deletion point of raw clones, raw API bodies, and working text extracts within 30 days after the adjudicated pilot report/decision, unless an approved institutional schedule differs.
- Release limited to approved aggregate results and cleared minimal quotations/locators; omission of text when rights or privacy are uncertain.
- An incident/removal-request process if sensitive content, credentials, or complaint/removal requests are encountered.

These controls are **not approved**. The current workspace path is under a OneDrive-named directory and must not be treated as approved research storage.

### Review requested

Please determine:

1. Whether the proposed fields and source spans are sufficiently minimized, and which fields must be excluded, redacted, pseudonymized, or separately keyed.
2. Which exact storage location and backup service may be used, and whether encryption, MFA, logging, endpoint controls, and sync settings are adequate.
3. Whether the four-role access model and blind annotation handoff satisfy least-privilege requirements.
4. What retention, deletion, backup-propagation, legal-hold, and audit requirements replace or approve the proposed 30-day schedule.
5. What incident, credential/secret exposure, privacy complaint, and removal-request procedures apply.
6. Whether any source-linked metadata, URLs, hashes, timestamps, or quotations may be shared with annotators, reviewers, publishers, or the public.
7. Whether external processing remains prohibited and what additional review would be required for any exception.
8. What written evidence and configuration record are required before PF-06 can be reassessed.

### Evidence provided

- [rights-data-handling-gate.md](../../../../data/pilot/metadata_discovery/2026-10-18/rights-data-handling-gate.md), privacy and storage gate matrix.
- [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md), data-handling proposal.
- [PILOT_RUNBOOK.md](../../../research/PILOT_RUNBOOK.md), operational handling and retention proposal.
- [PILOT_PREFLIGHT_CHECKLIST.md](../../../research/PILOT_PREFLIGHT_CHECKLIST.md), PF-06 and external-decision questions.
- [ANNOTATION_GUIDELINES.md](../../../research/ANNOTATION_GUIDELINES.md), proposed annotation fields and role separation.
- [DRIFTWATCH_RESEARCH_PREFLIGHT_CLOSURE_AUDIT_2026-10-18.md](DRIFTWATCH_RESEARCH_PREFLIGHT_CLOSURE_AUDIT_2026-10-18.md).

### Requested record and pause

Please provide the approved or amended data-management conditions, storage/configuration requirements, retention schedule, incident process, and release restrictions. Until this record is received, the team will not place repository source content in the current workspace, begin screening, share evidence bundles, or start annotation.

Sincerely,  
`[Project lead name]`

## Decision-and-evidence checklist

The following preserves the existing identifiers and statuses. It is a submission checklist, not a status change.

| Gate | Decision/evidence required | Recipient or responsible role | Supporting project document | Record needed to reassess | Dependencies |
|---|---|---|---|---|---|
| PF-02 | Freeze seed `20261017`, ordering, date bands, shortfall handling, canonicalization, and ranking procedure; independently reproduce output. | Project lead/research lead | [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md); [PILOT_PREFLIGHT_CHECKLIST.md](../../../research/PILOT_PREFLIGHT_CHECKLIST.md) | Approved protocol version/hash, reproduced ranking, frame hash, final manifest | PF-03 and usable frame |
| PF-03 | Select one candidate frame and determine provenance, version, access, terms, coverage, and fallback authorization. | Project lead; institutional legal/IP or research-data authority | [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md); [source-license-review.md](../../../../data/pilot/metadata_discovery/2026-10-18/source-license-review.md) | Written terms determination, frame choice, exact artifact/query metadata, coverage limits, project authorization | PF-05; PF-06/PF-07 before content |
| PF-04 | Verify selected repositories, path existence, public access, history, fork/mirror status, revision, and capture time. | Research engineer | [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md); [metadata-frame-audit.md](../../../../data/pilot/metadata_discovery/2026-10-18/metadata-frame-audit.md) | Per-repository access and revision record, SHA/tree/capture time, limitations | PF-03, PF-05, PF-06, PF-07, PF-16 |
| PF-05 | Determine source-level license scope and permitted acquisition, storage, annotation, quotation, retention, publication, and redistribution. | Institutional legal/IP or research-data authority; research engineer applies criteria | [source-license-classification-audit.md](../../../../data/pilot/metadata_discovery/2026-10-18/source-license-classification-audit.md); [rights-data-handling-gate.md](../../../../data/pilot/metadata_discovery/2026-10-18/rights-data-handling-gate.md) | Written institutional determination plus per-selected-source license/terms scope record | PF-03, PF-06; publication route |
| PF-06 | Approve actual minimization, storage, access, backups, retention/deletion, incident response, and release controls. | Institutional privacy/security/data-governance authority; project lead accepts configuration | [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md); [PILOT_RUNBOOK.md](../../../research/PILOT_RUNBOOK.md) | Written review, approved location/configuration, access matrix, retention and incident records | PF-05, PF-07 |
| PF-07 | Determine ethics review, exemption, approval, or other institutional process and conditions. | Faculty supervisor and ethics/IRB authority | [PILOT_PREFLIGHT_CHECKLIST.md](../../../research/PILOT_PREFLIGHT_CHECKLIST.md); [rights-data-handling-gate.md](../../../../data/pilot/metadata_discovery/2026-10-18/rights-data-handling-gate.md) | Written determination and any approval/exemption/conditions | PF-05, PF-06 may be coordinated |
| PF-09 | Assign custodian, two independent annotators, adjudicator; configure blind handoff and access. | Project lead and operations owner | [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md); [ANNOTATION_GUIDELINES.md](../../../research/ANNOTATION_GUIDELINES.md) | Restricted role/account matrix and blinding confirmation | PF-06, PF-07, lawful cases |
| PF-10 | Select at least 20 or all eligible real bundles, plus separate no-evidence controls if available, before labels/system outputs. | Research engineer | [FEASIBILITY_PILOT.md](../../../research/FEASIBILITY_PILOT.md); [EXPERIMENT_PLAN.md](EXPERIMENT_PLAN.md) | Dated deterministic selection list, repository spread, control designation | PF-02, PF-04, PF-06, PF-09, genuine cases |
| PF-11 | Calibrate on two genuine units, resolve wording, freeze guideline v1.0 and hash. | Annotators, adjudicator, project lead | [ANNOTATION_GUIDELINES.md](../../../research/ANNOTATION_GUIDELINES.md); [PILOT_DATA_DICTIONARY.md](../../../research/PILOT_DATA_DICTIONARY.md) | Calibration record, resolved edits, v1.0 hash, approval, excluded calibration units | PF-06, PF-07, PF-09, genuine cases |
| PF-16 | Generate and approve final protocol manifest with component hashes, byte lengths, freeze time, and approver. | Research engineer and project lead | [PILOT_EXECUTION_PLAN.md](../../../research/PILOT_EXECUTION_PLAN.md); [PILOT_PREFLIGHT_CHECKLIST.md](../../../research/PILOT_PREFLIGHT_CHECKLIST.md) | Canonical manifest, aggregate hash, reviewer/approver, freeze timestamp | PF-02, PF-03, PF-05, PF-06, PF-07, PF-09, PF-11 |

### Decisions versus internal work

**Human/institutional decisions:** ethics/IRB determination (PF-07); rights and source/platform terms (PF-03/PF-05); storage, privacy, security, retention, and release controls (PF-06); publication-route conditions; and project-lead approval of the final methodology and freeze package (PF-02/PF-16).

**Internal work after permissions:** repository/path verification and revision pinning (PF-04); role/account setup (PF-09); selection of the independent annotation subset after genuine eligible cases exist (PF-10); genuine-case calibration and guideline freeze (PF-11); and final manifest generation/independent verification (PF-16).

## Missing information the project lead must supply

The source records do not establish:

- Institution, supervisor, ethics office, legal/IP office, privacy/security office, or research-data office names and submission channels.
- Project lead identity, team membership, annotator/adjudicator identities, or approved accounts.
- The final candidate-frame choice.
- An institution-approved storage location and backup configuration.
- A verified open-access venue or repository-deposit route, publication license, fee arrangement, or embargo decision.
- Any institutional case/reference number or response deadline.

The project lead must fill these placeholders from authoritative institutional information. No names, contacts, permissions, or decisions should be inferred from this package.

## Exact next human action

The student project lead should review the four drafts, fill only the verified institutional placeholders, attach the cited records, and submit the coordinated requests through the institution's actual ethics, legal/IP or research-data, privacy/security/data-governance, and supervisory channels. The team should retain the written responses and conditions in the restricted operations record, without changing any preflight status until the required evidence is actually received and reviewed.

## Package integrity statement

This package creates request drafts only. It does not send a request, collect repository content, alter the preflight checklist, modify pilot data or annotations, change approved templates, modify [M0_DECISION_RECORD.md](../../../planning/M0_DECISION_RECORD.md), authorize external processing, or authorize pilot execution.
