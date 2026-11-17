# Owned-source engineering observations, 3 November 2026

This is an exploratory engineering record from DriftWatch's actual local Git
history, authorized by the project lead. It is not the original external-repository
feasibility pilot, an independently labelled dataset, or a paper evaluation.
No new commits, ADR contents, relation labels or traffic samples were invented.

## Provenance and observed inventory

Source: owned local repository ID `driftwatch`; exact committed snapshot
`3dfd8449d2f395f9eb145c2c87bf25c3de75bdf4`. The working tree's subsequent implementation
and documentation are not part of that historical snapshot. Import policy:
`local-git-inventory-v2`. Source bytes, blob IDs, SHA-256, lines and actual commit
metadata are retained in the authenticated snapshot export. External transmission
is disabled.

At this snapshot, the reader observed 65 tracked files, four commits, five eligible
decision-related Markdown documents, 73 patch inventory entries and 37 materialized
patches. Other patches have explicit exclusions; inventory count does not equal
eligible evidence count. None has an assigned relation or established temporal
eligibility. The exact `## Assumptions` / `- [stable-id] text` extractor found zero
supported entries across those five documents.

## Actual documents and interpretation limits

- `docs/architecture/DATA_MODEL.md`, lines 1-71: architecture/data design material;
  not converted automatically into a list of architectural assumptions.
- `docs/architecture/SYSTEM_ARCHITECTURE.md`, lines 1-79: architecture description;
  design choices are not automatically verified operational properties.
- `docs/planning/DECISION_LOG.md`, lines 1-299: recorded project choices with prose
  context. Stable assumption identifiers and explicit reviewed claim scopes are
  absent in the currently supported format.
- `docs/planning/M0_DECISION_RECORD.md`, lines 1-60: research/project gate decisions.
  These are not a deployed application's architecture or traffic observations.
- `docs/research/FEASIBILITY_DECISION_MEMO.md`, lines 1-114: study preparation and
  feasibility reasoning. Its presence does not establish completed experiments.

These descriptions are Codex's engineering interpretation, not independent human
reference annotations. Full verbatim text remains in the source export; descriptions
do not replace it. Current product state is `NOT_REVIEWED` with no aggregate status.

## Implications for implementation and research

1. A strict zero-result extractor demonstrates a format limitation on this source,
   not the absence of implicit assumptions. Human-confirmed source-span extraction
   is needed before any reviewed claim or relation can be assessed.
2. Committer time and first introduction are potential metadata/proxy clocks, not
   proven decision-adoption times. No post-adoption claim is justified yet.
3. Test/example/pilot-data files are visibly excluded from product evidence. Their
   existence in a real repository does not turn their fixture contents into actual
   observations.
4. This developer-owned repository is useful for end-to-end engineering/provenance
   checks. It cannot alone establish natural ADR prevalence, independent reference
   quality, comparison superiority, external validity, novelty or publishability.
5. Next P2a work is human interpretation/review and its durable provenance, original
   labels/disagreement/adjudication and the reviewed assessment bridge. The current
   import must remain unreviewed until that work actually happens.

RP-01 remains required and pending. Public-repository acquisition, real LLM use,
controlled runtime measurements and confirmatory evaluation retain their separate
authorization, protocol and phase prerequisites.

## Subsequent genuine project-lead confirmation

On 3 November 2026 the project lead explicitly confirmed this interpretation after
being shown the committed source statement: “DriftWatch must retain the original
source passage and keep human labels separate from model suggestions.” Codex
recorded that confirmation on the user's behalf through the live review UI. The
record identifies the entry method and retains the exact source passage at line 45
of `docs/architecture/SYSTEM_ARCHITECTURE.md` in the original snapshot above.

The historical strict extractor still has zero supported-format entries; the new
human-confirmed interpretation is a separate append-only review record. Its scope
is a required project design rule, not evidence that runtime behavior satisfies it.
Decision-adoption time and temporal applicability remain unverified. This is not an
independent research reference annotation and does not establish reviewer agreement.
All 37 materialized-patch tasks remain missing human relation review. No pair label,
adjudication or aggregate assessment follows automatically from this confirmation.

The exact confirmation record was saved, displayed and exported in the running app.
An isolated PostgreSQL restore drill copied that genuinely approved input and actual
Git data, preserved the resulting source-review row exactly and resumed another
real queued commit import. These are engineering checks, not research performance.

The project lead subsequently delegated a patch-label choice rather than supplying
an original human label. Codex selected SUPPORTS for the actual initial commit's
addition of the documented rule and recorded it as AI_ASSISTED_ENGINEERING_REVIEW.
The requirement is textually supported; runtime compliance and adoption chronology
are not established. This actual engineering judgment is preserved separately from
the user's confirmed interpretation. It contributes zero human relation annotations,
creates no independent agreement/adjudication and leaves all 37 patch tasks missing
human review. The app UI/export and a subsequent API restart preserved both records.

## Subsequent frozen-check and file-version observations

The real two-record review set was captured in a versioned assessment check, with
actual source/review availability as the upper knowledge boundary. It returned
BLOCKED, no aggregate status and zero finalized human relations. Reported reasons
were missing assessment specification, unknown/unverified decision boundary,
unfinalized human relations and unavailable potentially in-scope patches. The
AI-origin SUPPORTS judgment was retained in provenance but did not become a human
reference relation. No measurement specification or timing approval was invented.

The live UI also imported the actual initial commit
`c59aece2adaac69dda098366482deef95490cc60` and compared it with the real snapshot
`3dfd8449d2f395f9eb145c2c87bf25c3de75bdf4`. The comparison verified ancestry and
observed 62 unchanged/three modified file identities. No added/deleted/renamed file
was present in this actual comparison. A path containing spaces was preserved. The
earlier imported snapshot contained zero transferred review records. These are
engineering observations of actual history, not manufactured rename cases, natural
ADR prevalence, agreement measurements, evaluation accuracy or publication evidence.

The guarded adapter implements the legacy rule for appropriately finalized human
relations, but a live positive finalized-human assessment remains unverified. File
version comparison does not establish semantic identity of assumptions across
snapshots; explicit re-confirmation/claim lineage and the full failure/mutation
matrix remain P2a work. No later phase or research requirement is closed by this
increment.
