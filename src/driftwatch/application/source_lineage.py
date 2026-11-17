"""Immutable imported-file version comparisons, never automatic label carry-over."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .local_git import LocalRepositoryError, object_view, registry
from .reviews import ReviewInvalid, Reviews, digest


class LineageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    previous_import_id: UUID


class LineageInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["local-source-lineage-v1"] = "local-source-lineage-v1"
    input_kind: Literal["REAL_LOCAL_GIT"] = "REAL_LOCAL_GIT"
    previous_import_id: UUID
    target_import_id: UUID
    previous_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    target_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    def fingerprint(self):
        return digest(self.model_dump(mode="json"))


def prepare_lineage(store, previous_id, target_id):
    reviews = Reviews(store)
    with Session(store.engine) as session:
        previous, target = reviews._job(session, previous_id), reviews._job(session, target_id)
        if previous is None or target is None:
            return None
        if previous.result["repository_id"] != target.result["repository_id"]:
            raise ReviewInvalid("Source versions must belong to the same approved repository")
        return LineageInput(
            previous_import_id=previous.id,
            target_import_id=target.id,
            previous_digest=digest(previous.result),
            target_digest=digest(target.result),
        )


def compare_files(previous, target):
    """Exact-object renames only; ambiguous copies remain additions/deletions."""
    before = {f["path"]: f for f in previous["files"]}
    after = {f["path"]: f for f in target["files"]}
    removed, added = set(before) - set(after), set(after) - set(before)
    rows, consumed = [], set()
    old_objects, new_objects = {}, {}
    for path, item in before.items():
        old_objects.setdefault((item["git_object_id"], item["mode"]), []).append(path)
    for path, item in after.items():
        new_objects.setdefault((item["git_object_id"], item["mode"]), []).append(path)
    for path in sorted(set(before) & set(after)):
        old, new = before[path], after[path]
        state = (
            "UNCHANGED"
            if (old["git_object_id"], old["mode"]) == (new["git_object_id"], new["mode"])
            else "MODIFIED"
        )
        rows.append(version_row(path, path, old, new, state))
    for old_path in sorted(removed):
        old = before[old_path]
        identity = (old["git_object_id"], old["mode"])
        matches = new_objects.get(identity, [])
        inverse = old_objects[identity]
        if len(matches) == len(inverse) == 1 and matches[0] in added:
            new_path = matches[0]
            rows.append(
                version_row(old_path, new_path, old, after[new_path], "RENAMED_EXACT_OBJECT")
            )
            consumed.add(new_path)
        else:
            rows.append(version_row(old_path, None, old, None, "DELETED"))
    for path in sorted(added - consumed):
        rows.append(version_row(None, path, None, after[path], "ADDED"))
    return rows


def version_row(old_path, new_path, old, new, state):
    return {
        "previous_path": old_path,
        "target_path": new_path,
        "state": state,
        "previous_object_id": old["git_object_id"] if old else None,
        "target_object_id": new["git_object_id"] if new else None,
        "previous_exclusion": old.get("exclusion_reason") if old else None,
        "target_exclusion": new.get("exclusion_reason") if new else None,
        "review_transfer": "NOT_TRANSFERRED; RECONFIRM_AGAINST_TARGET_SNAPSHOT",
    }


def execute_lineage(store, envelope):
    reviews = Reviews(store)
    with Session(store.engine) as session:
        previous = reviews._job(session, str(envelope.previous_import_id))
        target = reviews._job(session, str(envelope.target_import_id))
        if previous is None or target is None:
            raise ReviewInvalid("Source version is unavailable in this workspace")
        if (
            digest(previous.result) != envelope.previous_digest
            or digest(target.result) != envelope.target_digest
        ):
            raise ReviewInvalid("Source version content no longer matches the queued fingerprint")
        old, new = previous.result, target.result
        if old["repository_id"] != new["repository_id"]:
            raise ReviewInvalid("Source versions belong to different repositories")
    root = registry(store.settings).get(new["repository_id"])
    if root is None:
        raise LocalRepositoryError("Repository is no longer approved for source inspection")
    relation = "SAME_COMMIT"
    if old["snapshot_sha"] != new["snapshot_sha"]:
        with object_view(root, new["snapshot_sha"]) as run:
            bases = (
                run("merge-base", "--all", old["snapshot_sha"], new["snapshot_sha"])
                .decode()
                .splitlines()
            )
        relation = (
            "PREVIOUS_IS_ANCESTOR"
            if old["snapshot_sha"] in bases
            else "TARGET_IS_ANCESTOR"
            if new["snapshot_sha"] in bases
            else "DIVERGED"
        )
    changes = compare_files(old, new)
    return {
        "schema_version": "local-source-lineage-v1",
        "input_kind": "REAL_LOCAL_GIT",
        "repository_id": new["repository_id"],
        "descriptor": envelope.model_dump(mode="json"),
        "previous_snapshot_sha": old["snapshot_sha"],
        "target_snapshot_sha": new["snapshot_sha"],
        "history_relation": relation,
        "files": changes,
        "counts": {
            state: sum(r["state"] == state for r in changes)
            for state in ("UNCHANGED", "MODIFIED", "ADDED", "DELETED", "RENAMED_EXACT_OBJECT")
        },
        "labels_transferred": False,
        "previous_import_policy": old.get("schema_version"),
        "target_import_policy": new.get("schema_version"),
        "assumption_identity_inferred": False,
        "rename_policy": "EXACT_UNIQUE_GIT_OBJECT_ONLY; MODIFIED_RENAMES_REQUIRE_REVIEW",
    }
