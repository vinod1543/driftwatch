# Candidate-Path Verification Against Recorded Trees

**Verification date:** 2026-10-18  
**Scope:** Metadata-only checks against the `current_tree_sha` values already recorded in `repositories.json`. No candidate source files, blobs, README files, or license files were fetched or opened.

## Method

The preliminary review group was selected from `metadata-frame-audit.json`: repositories with at least four candidate paths, successful repository metadata retrieval, and a returned SPDX identifier. This yielded **128 repositories** and **1,253 unique candidate paths**. This filter defines a review group only; it is not a final sample or an eligibility determination.

Before tree requests, the GitHub core API quota was checked. It showed 4,999 requests remaining. Trees were then requested sequentially in batches of 16 using each repository's recorded `current_tree_sha`. Quota was checked before each batch. Four responses initially could not be decoded because the local Python process used the Windows default code page for UTF-8 JSON; those four lookups were retried sequentially with UTF-8 decoding after a quota check showing 4,871 requests remaining. All retries succeeded. Total tree requests were 132 (128 initial lookups plus four retries); no API failures remained.

For each lookup, the returned root tree SHA was compared with the recorded tree SHA. Candidate paths were matched exactly and case-sensitively against tree entry paths. Only path, object type, and object SHA were processed. Full API tree responses were not retained. The JSON contains a SHA-256 manifest of the input files and each reduced tree-metadata projection; the canonical projection contains the root tree SHA, truncation flag, and sorted `path`/`type`/`sha` entries.

## Results

| Candidate-path status | Count |
|---|---:|
| `PRESENT_IN_RECORDED_TREE` | 1,253 |
| `NOT_PRESENT_IN_COMPLETE_TREE` | 0 |
| `UNVERIFIABLE_TREE_TRUNCATED` | 0 |
| `UNVERIFIABLE_API_FAILURE` | 0 |
| `UNVERIFIABLE_MISSING_SNAPSHOT_METADATA` | 0 |

All **128/128** tree responses matched the recorded tree SHA and reported `truncated: false`. All **1,253/1,253** candidate paths in this preliminary group were present in their repository's recorded tree. The JSON records each candidate ID, path, originating query IDs, status, tree object type/SHA, and repository snapshot metadata.

The verification output JSON SHA-256 is:

`270ee69a9bd374a8d974db099423bf7cc648c3eceb7165406a6a114717543342`

See [`candidate-path-verification.json`](candidate-path-verification.json) for per-repository results, timestamps, rate-limit checks, retry history, errors, input hashes, and per-tree metadata hashes.

## Interpretation and limits

Presence establishes only that the exact path appeared in the complete tree listing for the **recorded tree SHA**. It does not establish that the path contains an ADR, that the file's content is unchanged from the earlier search result, or that the file is eligible for collection, annotation, quotation, storage, or publication. A returned repository-level SPDX identifier does not establish that the identifier covers a particular ADR file. No repository or ADR was selected as a pilot sample.

The discovery frame remains partial because six code searches reached the 1,000-result CLI limit and `gh search code` uses GitHub's legacy code-search engine. This check does not remedy those frame limitations. Rights/terms, ethics, privacy/security, and other preflight blockers remain unresolved; the feasibility pilot remains **NOT STARTED** and preflight remains **6 PASS / 10 UNRESOLVED / 0 FAIL**.

**Recommendation:** The verified metadata supports proceeding to a separately authorized source-eligibility step, subject to resolving applicable rights/terms and data-handling gates before any source content is opened. It does not authorize source-content collection or start the feasibility pilot.
