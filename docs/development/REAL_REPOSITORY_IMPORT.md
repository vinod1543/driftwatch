# Real local repository import

The current product flow imports actual committed Git objects. The project lead
has no other repository and authorized starting with DriftWatch's own history.
No GitHub or LLM credential is required for this phase. No repository text is sent
to an external provider.

## Run it

Start `scripts/dev.ps1`, open http://127.0.0.1:8010, and connect using the local API
key from the ignored `.env`. Select `driftwatch` and click **Import committed
repository**. Inspect the exact snapshot SHA, actual decision documents, blob IDs,
SHA-256 fingerprints, source lines, commit metadata and unreviewed patches. Export
the same snapshot through the authenticated download button.

Compose mounts only this workspace's `.git` directory read-only at
`/sources/driftwatch/.git`. It does not mount the working directory or `.env`.
The server's operator configuration maps the source ID to its allowed root:

```text
DRIFTWATCH_LOCAL_REPOSITORIES={"driftwatch":"/sources/driftwatch"}
```

For a host-run API and worker, set that variable to the actual absolute workspace
path in both processes. Paths are operator configuration; HTTP clients submit only
an approved repository ID and an immutable commit SHA. An unavailable source is
shown as unavailable; it is never substituted with a fixture.

## What the data means

- The input is `REAL_LOCAL_GIT`, policy `local-git-inventory-v2`. Jobs persist the
  submitted source ID/commit and output, with idempotency per input fingerprint.
  Job lists expose small summaries; authenticated details/exports retain source.
- **Committed objects only:** current uncommitted implementation/docs do not appear
  in the snapshot. An older committed file can exist in an import even when it has
  since been archived or deleted in the working directory. No automatic commit or
  remote push is performed.
- Decision-related Markdown files are source documents, not automatically valid
  ADRs. The existing extractor accepts the exact `## Assumptions` section with
  `- [stable-id] text` entries. Other prose stays verbatim and is marked unsupported
  for automatic extraction. An empty candidate list does not mean no assumptions
  exist in the project's decisions.
- Committer time is Git metadata, not established decision-adoption time. Patch
  exports use first-parent differences (or root introduction). A rename is
  represented as deletion/addition under this import policy. No patch is declared
  temporally eligible, supporting or contradicting merely because it was imported.
- Every import remains `NOT_REVIEWED` with no aggregate assumption status. Human source interpretation and append-only relation/adjudication recording are
  available through the review panel. Shared-key identities remain self-declared;
  the complete review/mutation matrix and positive finalized-human assessment
  verification remain unfinished P2a work. Do not use this inventory
  as paper ground truth, research accuracy or proof of novelty.

The first actual import at commit `3dfd8449d2f395f9eb145c2c87bf25c3de75bdf4`
contained 65 files, five eligible decision-related documents and four commits.
Zero supported explicit assumption entries were found. These are observations of
this real owned repository, not a generated demonstration or a prevalence study.

## Boundaries

The reader creates an isolated temporary bare object view and never loads the
source repository's config, hooks or worktree. Its Git environment disables global
config, replacement objects, prompting and lazy remote access; protocols are
disabled. Commands read pinned objects without checkout, remote fetch, external
diff/textconv or repository-code execution. Credentials are not part of an import
request or error message.

Linked worktrees, shallow histories, external object alternates and grafted history
are currently unsupported and rejected. Secret-like paths, test/example/pilot data,
symlinks/submodules, binary/non-UTF8/oversized content and detected potential secrets
are excluded visibly. Pattern-based secret detection is a bounded safeguard, not a
guarantee that arbitrary private text is safe to publish or send to an LLM.

Limits: 5,000 files, 100 decision documents, 128 KiB per document, 2 MiB total document
text, 100 commits, 500 patch inventory entries, 64 KiB per patch and 2 MiB total patch
text. Limits and unavailable content are visible. History/patch truncation is
explicit; an incomplete search is not proof of missing evidence. Git reads have
20-second per-command timeouts, a 60-second import read budget and bounded output reads. The Git OS package is installed at
image build time; its resolved version must be captured with build evidence because
the apt repository itself is not frozen by the Python image digest.

## Verification

`tests/test_local_repository.py` reads this project's actual Git history, verifies
document bytes/blob fingerprints and unlabelled patch hashes, imports two actual
revisions, tests auth/idempotency/export, and rejects unapproved paths/repositories
and inherited command configuration. It creates no invented commits or labels.
Existing deterministic unit fixtures remain isolated engineering tests; they are
not displayed as product evidence or used as paper results.

`scripts/verify_local.py` now checks a real import across API restart and repeated
submission. It uses a real blob ID to verify rejection when a commit is required.
Its report distinguishes newly queued work from an already completed idempotent
import; reusing a completed snapshot is not reported as a new worker execution.
`scripts/browser_smoke.py` exercises real import/document/export/mobile/disconnect.

P2a stays open until its entire review, provenance, mutation and failure matrix
passes. GitHub login/installation follows in P2b, and LLM integration in P4b;
configure required credentials locally when those phases need them.

## Source interpretations and review history

Forward migration `0003_source_reviews` adds `source_review_records`. Each record
belongs to an exact imported job and workspace. Source interpretations retain the
verbatim line span, original blob ID, document SHA-256, immutable snapshot, declared
scope/classification, author, entry method and explicit review acknowledgment.
Unknown decision time stays unknown. A declared adoption or record-proxy clock is
not independently verified by entering it.

Open **Source review** beneath the selected document. Enter your actual reviewer
identifier and entry method, select exact source lines, write your interpretation
and scope, choose explicit/inferred/ambiguous, and acknowledge your review before
saving. Forms have no prefilled interpretations, labels or acknowledgments. An
assistant recording a user's judgment must identify the explicit confirmation;
it cannot claim that the assistant is an independent human reviewer.

The project lead confirmed this rule in chat on 3 November 2026: ?DriftWatch must
retain the original source passage and keep human labels separate from model
suggestions.? One actual confirmation was saved through the live UI against line
45 of `docs/architecture/SYSTEM_ARCHITECTURE.md` at the original committed snapshot.
Its source quote is preserved verbatim. This is a declared design rule, not verified
implementation compliance, an independently labelled research case or a fabricated
ADR. No patch relation was approved by that confirmation.

The relation form selects a confirmed interpretation and an exact materialized,
unexcluded patch. A reviewer supplies their own relation and rationale. Revisions
append records with the previous review ID rather than replacing originals.
Interpretation revisions preserve their parent and reject competing forks. Actor
names are scoped by the local workspace, self-declared and unverified; different
names do not establish different independent people. AI-assisted engineering
annotations are explicitly tagged, kept separate, and never counted as human
agreement. Human relations require a human-confirmed source interpretation.

Two distinct declared human actor labels with the same current label produce an
operational AGREED relation; disagreement or missing review remains unresolved.
An explicit human adjudication references the current review-set digest and preserves
all originals. A later human review invalidates a resolution based on old IDs.
Choosing UNRESOLVED never finalizes a relation. These states do not themselves run aggregation; separate versioned assessment
checks apply scope, completeness and timing safeguards. Relation review alone never
implies deployment/temporal applicability.

Review writes require `Idempotency-Key`; changed content with a reused key conflicts.
Append-only per-import sequence numbers preserve order independently of wall-clock
ordering. Limits are 25 interpretation versions and 2,000 total records per import.
There are no review update/delete endpoints. Supersession currently applies within
the same imported document/snapshot; cross-snapshot source lineage remains P2a work.

Authenticated endpoints:

- `GET /api/v1/repository-imports/{job_id}/reviews` returns source-linked originals,
  active versions, derived patch tasks, missing/disagreement states and export data.
- `POST /api/v1/repository-imports/{job_id}/claims` records an interpretation.
- `POST /api/v1/claims/{claim_id}/annotations` records an original relation/revision.
- `POST /api/v1/claims/{claim_id}/resolutions` records explicit adjudication.

`Export review history` includes original source quotes, all review versions and
identity/independence qualifications. API restart acceptance verifies that existing
real review records remain identical. `python scripts/verify_review_recovery.py`
uses a genuinely confirmed source interpretation from the local authenticated API,
reimports real Git data into new isolated databases, restores an actual PostgreSQL
dump, compares all rows/review content and resumes another actual queued commit
import. It never invents a missing confirmation or overwrites application data.
This small local drill does not establish production RPO/RTO. Dumps and reports are
ignored under `artifacts/phase-gates/P2a/`.

## Frozen reviewed-assessment checks

Select **Interpretation to assess**, then **Run assessment checks**. This queues a
separate durable job, kind `reviewed_source_assessment`. Its input captures the exact
source-result digest, claim/spec IDs, review sequence and complete original-review
digest. The information boundary is the latest actual recorded availability of the
captured source/review records. It is not fabricated historical availability, the
execution time, live HEAD or a current production-traffic assessment. Repeated
unchanged inputs reuse one job. A later review/specification makes a different
input; historical results retain their original record set and are labelled as such
in the context view. Editing the frozen knowledge time, record sequence or content
fingerprint is rejected rather than silently recomputed against new evidence.

A missing/non-human specification, ambiguous/compound/uncheckable claim, unfinalized
human relations, missing source time, incomplete inventory or unavailable in-scope
patch blocks assessment. A BLOCKED check has **no aggregate status**. Job SUCCEEDED
means the check executed, not that an architectural assumption was supported. The
current genuine rule and AI-authored documentary label produce BLOCKED: no human
specification, no verified decision boundary and no finalized human relations.

The optional specification records explicit atomicity/checkability, observable
implication, exact path population and time-basis rationale. It is append-only and
needs actual human confirmation; an AI-origin draft never substitutes for it. Paths
must exist in the imported inventory. No threshold, atomicity or measurement meaning
is guessed by the system. Use the same admitted source-text population/exclusions
when comparing baselines. Truncated history/patches and failed in-scope reads do not
become successful empty searches. Test/data files remain explicitly outside the
current product-evidence population.

For the current adapter, a typed/entered adoption date remains unverified and blocks
a decisive assessment. A reviewer may explicitly select a **file-introduction
proxy** instead. Git verifies a single first-parent path addition in the pinned
snapshot, and the exact quoted passage must already exist at that addition. Multiple
add/delete/re-add candidates or unavailable source prevent verification. This is a
path-record proxy based on Git committer metadata, not actual decision adoption or
an independently verified physical event time. A supported result under this mode
must remain labelled **PROXY_RELATIVE_NOT_PROVEN_POST_ADOPTION**. No actual-adoption
verification capability is claimed.

Only current operational AGREED/ADJUDICATED human relations within the declared
scope, strictly after the lower proxy boundary and available by the captured upper
boundary, may reach the existing `conservative-unanimous-v1` evaluator. Missing or
disagreeing reviews cannot be silently dropped. An admitted empty evidence window
or nondecisive finalized labels yields UNCERTAIN through that existing rule, never
SUPPORT or contradiction from absence. Original source/annotations remain in the
export. Local shared-key reviewer independence and research-reference validity are
still false. A live positive finalized-human assessment case has not been verified;
this does not close P2a or establish paper results.

- `GET /api/v1/claims/{claim_id}/assessment-context`: current descriptor, specification
  and bounded prior jobs with current-versus-historical review-set flags.
- `POST /api/v1/claims/{claim_id}/assessment-specs`: explicit reviewed specification,
  with Idempotency-Key and expected previous spec ID for revisions.
- `POST /api/v1/claims/{claim_id}/assessments`: queue/reuse a frozen check; request body
  may name the current spec or leave it unset for truthful readiness diagnostics.
- `GET /api/v1/jobs/{id}`: complete frozen result and source/review provenance.

## Real source-version lineage

**Import this commit** reads another actual commit already listed in the real source
history; it does not manufacture a Git history. Choose a previous import under
**Compare imported source versions** to queue a `local_source_lineage` job. Both
imports must be complete, in the same workspace/repository and match their queued
result fingerprints. The reader verifies actual ancestry in an isolated Git view.

The result distinguishes same commit, ancestor direction and divergence, and retains
before/after file paths, exact object IDs, modes/exclusions and source import policy
versions. Additions, modifications and deletions are enumerated; a rename candidate
requires an object/mode unique in both inventories. Ambiguous copies and modified
renames are not silently treated as the same decision. No interpretation or label
is automatically transferred, even when the entire document blob is unchanged.
Source interpretations still need explicit re-confirmation in a different import;
complete cross-snapshot assumption lineage is not yet implemented.

`POST /api/v1/repository-imports/{target_id}/lineage` accepts the real
`previous_import_id` and returns a durable job. Repository job-list filtering keeps
assessment/lineage work from displacing the visible import history. Some historical
v2 import coverage strings describe the earlier importer; frozen results are not
rewritten to pretend they were reviewed or assessed at import time.

`python scripts/browser_bridge_smoke.py` requires the actual user-confirmed source
interpretation and at least two real committed revisions. It checks the real
BLOCKED result/export, imports an existing historical commit through the UI, proves
that reviews were not copied to it, compares actual changed files including a path
with spaces, and checks desktop/mobile layout. It refuses to invent a confirmation
or Git history when prerequisites are missing. Existing controlled unit fixtures
remain isolated software tests; live checks and research observations use actual
owned data.
