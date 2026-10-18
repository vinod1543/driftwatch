# Source-License Classification Audit

**Generated (UTC):** 2026-10-18T04:21:55Z  
**Scope:** Saved-evidence-only audit of all 128 existing repository classifications / 1,253 candidate paths.  
**Boundary:** No network/API calls and no new repository contents were retrieved. No original review classification was overwritten.

## Results

- Original categories: `LIKELY_COMPATIBLE` 51; `LICENSE_SCOPE_AMBIGUOUS` 60; `NO_APPLICABLE_LICENSE_FOUND` 4; `RESTRICTIVE_OR_NONSTANDARD_TERMS` 13; `REVIEW_FAILED` 0.
- Proposed categories, recorded separately: `LIKELY_COMPATIBLE` 52; `LICENSE_SCOPE_AMBIGUOUS` 60; `NO_APPLICABLE_LICENSE_FOUND` 4; `RESTRICTIVE_OR_NONSTANDARD_TERMS` 12; `REVIEW_FAILED` 0.
- Audit outcomes: `CONFIRMED_BY_RECORDED_EVIDENCE` 126; `POTENTIAL_MISCLASSIFICATION` 2; `INSUFFICIENT_RECORDED_EVIDENCE` 0.
- Repositories requiring closer review: **77** (enumerated and detailed per repository in the JSON).

### Proposed category changes

| Repository | Original | Proposed | Evidence-based reason |
|---|---|---|---|
| `architecture-decision-record/architecture-decision-record` | `RESTRICTIVE_OR_NONSTANDARD_TERMS` | `LICENSE_SCOPE_AMBIGUOUS` | CC BY-NC-SA terms are conditional on personally authored work; candidate authorship is not established in saved evidence. |
| `kalamdb/KalamDB` | `LICENSE_SCOPE_AMBIGUOUS` | `LIKELY_COMPATIBLE` | Saved REUSE `Files: *` / `Apache-2.0` declaration matches candidate paths and the retrieved root license is Apache-2.0; preliminary technical triage only. |

These are proposed audit adjustments only. The source review JSON/Markdown remain unchanged. Neither revised nor original labels establish legal permission.

## Semantic checks

| Risk | Result | Evidence-based conclusion |
|---|---|---|
| Input hashes | **PASS** | Input SHA-256 values match the saved review manifest and baseline. |
| Repository and status reconciliation | **PASS** | 128 repository rows reconcile to original review counts. |
| Candidate path mappings | **PASS** | All 1,253 candidate path records were checked; each recorded license-document mapping resolves to a saved document in recorded root/ancestor scope. |
| Notice and patents non grant | **PASS** | 11 NOTICE documents; 0 PATENTS documents in saved review. Neither type is treated as a permission grant. |
| Source available and nonstandard terms | **PASS** | BSL 1.1, Elastic 2.0, PolyForm Noncommercial, CC BY-NC-SA, noncommercial, proprietary, and no-grant evidence checked against candidate-associated docs; MIT/BSL conflict remains ambiguous. |
| Likely compatible candidate coverage | **PASS** | All original likely-compatible candidate paths have mapped license docs; the two explicit classification-change proposals are accounted for. |
| False restrictive notice flags | **PASS** | Notice-only signals excluded. GuavaCheck is independently restrictive based on candidate-associated proprietary LICENSE.md. |
| No applicable wording | **PASS** | Four labels mean no applicable grant found in the saved scoped scan only; not repository-wide absence. |
| Reuse nested scope | **PASS** | KalamDB Files:* maps Apache-2.0 to candidates; nebularis REUSE patterns do not match candidate ADR paths. |

## Concrete classification-logic findings

- **Conditional CC BY-NC-SA:** `architecture-decision-record/architecture-decision-record` was marked restrictive although saved terms condition coverage on work personally authored by a named contributor; the saved evidence does not establish that the candidate ADRs meet that condition. Proposed category: ambiguous.
- **REUSE scope underweighted:** `kalamdb/KalamDB` was marked ambiguous despite a parsed `.reuse/dep5` declaration matching candidate paths with `Apache-2.0`, corroborated by root `LICENSE.txt`. Proposed category: likely-compatible technical triage.
- **Conflicting license evidence preserved:** `sachinbhirud1998/Crystal` has candidate mappings to both MIT and BSL 1.1 texts. Its repository SPDX value of MIT does not erase the additional license text; the ambiguous classification is appropriate.
- **False NOTICE flag excluded:** `rolandperez007/guavacheck` has restrictive signals in `NOTICE.md`, but that file is supporting-notice evidence, not a grant. The restrictive triage category is independently supported by candidate-associated proprietary `LICENSE.md`.
- **No-applicable cases:** `brunowego/cookbook`, `DirectedEdges/specs`, `eacassecasse/jua-lang`, and `jonx/afsplus` remain scoped scan findings only; they are not described as unlicensed.

## Repositories requiring a closer look

All original ambiguous, no-applicable, and restrictive entries require candidate-specific scope/rights review; the two potential misclassifications above also require follow-up. The exhaustive list is provided as `repositories_requiring_closer_look` in the JSON; each repository has its evidence paths, candidate mappings, audit outcome, rationale, and recommended disposition. No repository is legally cleared.

## Limitations and project state

The source review retains excerpts and parsed signals rather than full license texts. This audit did not retrieve missing text and cannot replace legal or institutional review. File-path association is not a legal opinion, SPDX metadata does not prove document coverage, and absence from this scoped scan does not prove no license exists.

No ADR content, README, code, issue, pull request, or commit content was inspected. No final sample was selected; no CSV template was populated; no annotation started. The feasibility pilot remains **NOT STARTED**, preflight remains **6 PASS / 10 UNRESOLVED / 0 FAIL**, and full-content collection remains blocked by unresolved rights and data-handling gates.

## Integrity

- Source review JSON SHA-256: `fda32f7a14afe8981ef030113206cbb88050cf355b5dd008180205b3e49863b0`
- Source review Markdown SHA-256: `b5da99d845f05528768483fac131082c95f7ecdcb2819b39aa75a6c102a95c9c`
- Candidate-path verification JSON SHA-256: `270ee69a9bd374a8d974db099423bf7cc648c3eceb7165406a6a114717543342`
- Audit JSON SHA-256: `e49b05848daa8aa7b721198ec56f37a28b6996e5fc894c25f95b3ebb15b1f71c`
- Full input hashes and per-repository evidence are recorded in the companion JSON.
