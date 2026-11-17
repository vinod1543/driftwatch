# Archived planning and review history

These documents were removed from the active planning folders during the 3 November 2026 cleanup. They preserve earlier decisions and provenance; they are not current product instructions. Start with the [current master plan](../../planning/MASTER_PLAN.md).

## What was retained here

- `project/`: the earlier project overview and mixed old/new PRD.
- `architecture/`: the earlier repository-only architecture and conceptual data model.
- `planning/`: the earlier conditional implementation plan, risk register and [full historical decision log](planning/DECISION_LOG_HISTORY.md).
- `research/`: the earlier research specification/experiment plan/feasibility memo and dated literature, methodology and preflight review memos.
- [Historical project-status snapshot](PROJECT_STATUS_HISTORY.md): the earlier long status file, including obsolete intermediate descriptions and recorded verification history.

The current [status](../../../PROJECT_STATUS.md) and [decision log](../../planning/DECISION_LOG.md) are concise summaries. The approved [M0 record](../../planning/M0_DECISION_RECORD.md), active pilot contracts and raw research artifacts remain in their original locations. Archiving a methodology memo does not retroactively revoke or expand its original study decisions.

## Preservation and verification

[CLEANUP_MANIFEST.json](CLEANUP_MANIFEST.json) records original/current paths and content hashes for 17 archived documents, one normalized filename and two historical snapshots. It also records hashes of source, tests, examples, pilot data and M0, which were preserved unchanged.

Clickable relative Markdown links were rebased for the archive location. Historical prose and embedded code/path examples retain their original context; use the manifest to locate a document by its former path. The current related-work matrix was renamed from `RELATED_WORK_MATRIX (1).md` to [RELATED_WORK_MATRIX.md](../../research/RELATED_WORK_MATRIX.md); it was not discarded.

Only generated Python bytecode/cache directories are eligible for deletion in this cleanup. Raw `initial`, retry, metadata, license-review and annotation records are retained because they carry research provenance. No recorded result is promoted to current verification simply because its document was retained.
