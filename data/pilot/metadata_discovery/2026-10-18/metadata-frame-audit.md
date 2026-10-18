# Metadata Candidate-Frame Audit

**Audit date:** 2026-10-18  
**Scope:** Existing metadata under this directory only. No GitHub searches/API requests or source-content retrieval were performed for this audit. The raw query results and the existing merged frame/repository metadata were read and checked against the manifest.

## Integrity and count reconciliation

SHA-256 verification passed for all seven retained query-result files; each actual digest matched the manifest. Raw output sums to **6,926 rows**. Recalculation yields **5,531 unique repository/path candidates** across **3,179 repositories**, matching the manifest's **6,926 / 5,531 / 3,179** counts. The existing merged candidate set matches the recomputed raw-result union. The q06 raw result and the preserved q06-only exports also match their recorded hashes.

## Query-level candidate counts and overlap

"Unique candidates" below means distinct normalized repository + path pairs within that query; raw result rows can repeat those pairs.

| ID | Exact query | Raw rows | Unique candidates | Repeated rows within query | Coverage note |
|---|---|---:|---:|---:|---|
| q01 | `adr in:path path:docs/adr extension:md` | 1,000 | 853 | 147 | Partial (1,000 cap) |
| q02 | `adr in:path path:doc/adr extension:md` | 1,000 | 660 | 340 | Partial (1,000 cap) |
| q03 | `adr in:path path:adr extension:md` | 1,000 | 887 | 113 | Partial (1,000 cap) |
| q04 | `adr in:path path:docs/architecture/decisions extension:md` | 1,000 | 945 | 55 | Partial (1,000 cap) |
| q05 | `adr in:path path:architecture/decisions extension:md` | 926 | 827 | 99 | Below cap; completeness not established |
| q06 | `filename:adr.md` | 1,000 | 618 | 382 | Partial (1,000 cap) |
| q07 | `filename:adr-001.md` | 1,000 | 756 | 244 | Partial (1,000 cap) |

The queries yield **5,546** per-query unique candidate appearances; **5,516** candidates occur in one query and **15** in multiple queries (all appeared in exactly two). Nonzero pairwise overlaps:

| Query A | Query B | Shared unique candidates |
|---|---|---:|
| q01 | q06 | 3 |
| q02 | q06 | 3 |
| q03 | q06 | 3 |
| q03 | q07 | 2 |
| q04 | q07 | 3 |
| q05 | q07 | 1 |

Only q05 returned fewer than 1,000 results; being below the CLI limit does not establish completeness. Six queries reached the 1,000-result limit and are partial.

## Lexical path indicators (not ADR verification)

Paths were normalized to NFC with `/` separators and matched case-insensitively. Classification is mutually exclusive, with filename match taking precedence:

- **Strong filename indicator (3,141):** basename fully matches `(?i)^adr(?:[-_ ]\d{1,5}(?:[-_ ][a-z0-9][a-z0-9._-]*)?|[-_][a-z0-9][a-z0-9._-]*)?\.md$`.
- **Strong directory indicator (2,121):** a parent segment is exactly `adr` or `adrs`, or adjacent parent segments are exactly `architecture/decisions`, unless the strong filename rule already matched.
- **Ambiguous substring (269):** neither strong rule matched, but `adr` occurs anywhere in the path (including as part of a larger token).
- **No substring indicator (0):** none of the above.

Strong indicators total **5,262**. Even these may identify templates, tooling, examples, unrelated acronyms, or non-ADR documents. No file was opened, and none is asserted to be an ADR based on path alone.

## Repository metadata and candidate concentration

Of **3,179** repository metadata records, **3,159** resolved and **20** were unresolved. An SPDX identifier was returned for **1,795** resolved repositories; none was returned for **1,364**. Missing SPDX metadata is not proof that no license exists, and repository-level license metadata does not establish that a license covers the matched ADR text.

Among resolved repositories, archived status was `false` for **3,159** and `true` for **0**; fork status was `false` for **3,159** and `true` for **0**. For the **20** unresolved lookups, both properties remain unknown. These are metadata snapshots, not durable source verification.

Candidate paths per repository: median **1**, mean **1.74**, 90th percentile **3**, maximum **93**. **210** repositories have at least four candidate paths; **51** have at least ten. The ten highest-count repositories account for **507** paths (9.2% of candidates). Top five by lexical candidate count:

| Repository | Candidate paths |
|---|---:|
| `myungjoo/hil-claw` | 93 |
| `ayeo-io/compass` | 70 |
| `metel-lang/metel-docs` | 63 |
| `nats-io/nats-architecture-and-design` | 54 |
| `openkubes/openkubes` | 48 |

Counts are available for every repository in [`metadata-frame-audit.json`](metadata-frame-audit.json); they are candidate path counts, not eligible ADR counts.

## Bias, feasibility, and recommendation

The frame is affected by (1) six searches truncated at the 1,000-result CLI ceiling; (2) `gh search code`'s legacy engine, whose results may differ from GitHub's current web search; (3) overlapping query patterns, although observed overlap is low (15 multi-query candidates); and (4) search paths not verified against captured default-branch trees. Search index coverage and syntax may also omit or return irrelevant files. Thus neither candidate absence nor candidate presence establishes repository/file eligibility.

**Volume feasibility:** The observed volume appears sufficient to justify moving to a separately authorized source-eligibility review: 210 repositories have at least four lexical candidate paths, well above the pilot's approximate 10-repository target. This is a preliminary volume signal only. It does **not** establish that 40 genuine ADRs exist across 10 eligible repositories, nor does it resolve source rights, terms, ethics, privacy/security, or the unresolved preflight gate. No final sample was selected; the feasibility pilot remains **NOT STARTED**.

**Recommendation:** Proceed to a separately authorized source-eligibility review, subject to resolving applicable rights/terms and data-handling gates before any ADR content is opened; do not treat this metadata frame as an eligible sample.
