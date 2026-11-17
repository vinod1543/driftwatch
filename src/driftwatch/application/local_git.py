"""Read immutable objects from an explicitly allowed local Git repository.

No checkout, remote fetch, repository config, hooks, diff drivers or code execution.
An isolated bare object view reads the allowlisted repository's object database.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from pydantic import BaseModel, ConfigDict, Field

from driftwatch.discovery import DiscoveryError, extract_explicit_assumptions
from driftwatch.domain import ValidationError

POLICY = "local-git-inventory-v2"
SHA = re.compile(r"^[0-9a-f]{40}$")
SECRET = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{24,}|AKIA[A-Z0-9]{16})|(?:api[_-]?key|password|secret|token)\s*[:=]\s*[\"']?[A-Za-z0-9/+_-]{24,}",
    re.I,
)


class LocalRepositoryError(ValidationError):
    """A safe diagnostic; never includes subprocess output or credentials."""


class ImportBudgetExceeded(LocalRepositoryError):
    pass


class RepositoryImport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: str = Field(default=POLICY, pattern="^local-git-inventory-v2$")
    input_kind: str = Field(default="REAL_LOCAL_GIT", pattern="^REAL_LOCAL_GIT$")
    repository_id: str = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    snapshot_sha: str = Field(pattern=r"^[0-9a-f]{40}$")

    def fingerprint(self):
        return hashlib.sha256(
            json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()


def registry(settings):
    # This is operator configuration, never a path accepted from an HTTP request.
    try:
        values = json.loads(settings.local_repositories)
    except (ValueError, TypeError):
        raise LocalRepositoryError("Local repository configuration is invalid") from None
    if not isinstance(values, dict) or len(values) > 10:
        raise LocalRepositoryError("Configure at most ten local repository IDs")
    for name, path in values.items():
        if (
            not isinstance(name, str)
            or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", name)
            or not isinstance(path, str)
            or not Path(path).is_absolute()
        ):
            raise LocalRepositoryError(
                "Local repository IDs require absolute operator-configured paths"
            )
    return {name: Path(path).resolve() for name, path in values.items()}


def bounded_file(path, limit=1048576):
    if path.is_symlink() or not path.is_file():
        raise LocalRepositoryError("Unsupported Git metadata file")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise LocalRepositoryError("Git metadata exceeds the supported bound")
    return data


def git_directory(root):
    path = root / ".git"
    if path.is_symlink() or not path.is_dir() or not path.resolve().is_relative_to(root):
        raise LocalRepositoryError(
            "Only a regular local .git directory is supported; linked worktrees are not yet supported"
        )
    objects = path / "objects"
    if (
        not objects.is_dir()
        or objects.is_symlink()
        or not objects.resolve().is_relative_to(path.resolve())
    ):
        raise LocalRepositoryError("Git object directory is not local to the approved repository")
    for relative in ("objects/info/alternates", "info/grafts", "shallow"):
        p = path / relative
        if p.exists() and bounded_file(p).strip():
            raise LocalRepositoryError(
                "Alternate, grafted or shallow histories are not supported in this phase"
            )
    return path


def resolve_head(root):
    git = git_directory(root)
    value = bounded_file(git / "HEAD", 4096).decode("ascii").strip()
    for _ in range(6):
        if SHA.fullmatch(value):
            return value
        if not value.startswith("ref: refs/"):
            break
        ref = value[5:]
        parts = PurePosixPath(ref).parts
        if any(p in {".", ".."} for p in parts) or any(
            c in ref for c in ("\\", "\x00", "\n", "\r")
        ):
            break
        path = git.joinpath(*parts)
        if not path.resolve().is_relative_to(git.resolve()):
            break
        if path.is_file():
            value = bounded_file(path, 4096).decode("ascii").strip()
            continue
        packed = git / "packed-refs"
        if packed.exists():
            for line in bounded_file(packed).decode("ascii").splitlines():
                if line.endswith(" " + ref) and SHA.fullmatch(line.split(" ")[0]):
                    return line.split(" ")[0]
        break
    raise LocalRepositoryError("HEAD does not resolve to a supported immutable commit")


@contextmanager
def object_view(root, snapshot):
    if not SHA.fullmatch(snapshot):
        raise LocalRepositoryError("An immutable 40-character commit ID is required")
    original = git_directory(root)
    git = shutil.which("git")
    if not git:
        raise LocalRepositoryError("Git is not installed on this execution host")
    with tempfile.TemporaryDirectory(prefix="driftwatch-git-") as temp:
        view = Path(temp)
        (view / "objects/info").mkdir(parents=True)
        (view / "refs").mkdir()
        (view / "HEAD").write_text(snapshot + "\n", encoding="ascii")
        (view / "config").write_text(
            "[core]\nrepositoryformatversion = 0\nbare = true\n", encoding="ascii"
        )
        target = (original / "objects").resolve().as_posix()
        if any(c in target for c in ("\n", "\r", "\x00")):
            raise LocalRepositoryError("Unsupported object path")
        (view / "objects/info/alternates").write_bytes(target.encode("utf-8") + b"\n")
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        env.update(
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_TERMINAL_PROMPT="0",
            GIT_NO_LAZY_FETCH="1",
            GIT_NO_REPLACE_OBJECTS="1",
        )
        deadline = time.monotonic() + 60

        def run(*arguments, limit=1048576):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ImportBudgetExceeded("Local Git import exceeded its 60-second read budget")
            with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as error:
                process = subprocess.Popen(
                    [
                        git,
                        "--literal-pathspecs",
                        "--git-dir=" + str(view),
                        "-c",
                        "protocol.allow=never",
                        *arguments,
                    ],
                    env=env,
                    stdout=output,
                    stderr=error,
                    stdin=subprocess.DEVNULL,
                )
                try:
                    process.wait(timeout=min(20, remaining))
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
                    raise LocalRepositoryError("Local Git read timed out") from None
                output.seek(0)
                data = output.read(limit + 1)
                if process.returncode or len(data) > limit:
                    raise LocalRepositoryError("Local Git read failed or exceeded its output bound")
                return data

        verified = run("rev-parse", "--verify", snapshot + "^{commit}").decode().strip()
        if verified != snapshot:
            raise LocalRepositoryError("Snapshot does not identify a commit")
        yield run


def excluded_path(path, mode):
    parts = PurePosixPath(path).parts
    name = parts[-1].lower()
    if mode not in {"100644", "100755"}:
        return "SYMLINK_OR_SUBMODULE"
    if any(p in {".", ".."} for p in parts) or any(c in path for c in ("\\", "\x00", "\r", "\n")):
        return "UNSAFE_PATH"
    if (
        name.startswith(".env")
        or name.endswith((".pem", ".key", ".p12", ".pfx", ".jks"))
        or any(p.lower() in {".ssh", ".aws", "secrets", "credentials"} for p in parts)
    ):
        return "SENSITIVE_PATH"
    if any(
        p.lower()
        in {
            "tests",
            "test",
            "fixtures",
            "examples",
            "synthetic_offline_demo",
            "data",
            "node_modules",
            ".venv",
        }
        for p in parts
    ):
        return "TEST_OR_DATA_CONTENT_NOT_PRODUCT_EVIDENCE"
    return None


def read_snapshot(settings, request):
    roots = registry(settings)
    if request.repository_id not in roots:
        raise LocalRepositoryError("Repository ID is not approved on this server")
    root = roots[request.repository_id]
    files, documents, patches = [], [], []
    total = 0
    with object_view(root, request.snapshot_sha) as run:
        raw = run("ls-tree", "-r", "-z", "-l", request.snapshot_sha, limit=2097152)
        records = [r for r in raw.split(b"\x00") if r]
        if len(records) > 5000:
            raise LocalRepositoryError(
                "Snapshot exceeds the 5,000-file import limit; no partial snapshot was accepted"
            )
        for record in records:
            meta, path_bytes = record.split(b"\t", 1)
            mode, kind, oid, size = meta.decode("ascii").split()
            path = path_bytes.decode("utf-8", errors="strict")
            reason = excluded_path(path, mode)
            item = {
                "path": path,
                "mode": mode,
                "git_object_id": oid,
                "size_bytes": None if size == "-" else int(size),
                "exclusion_reason": reason,
            }
            files.append(item)
            if reason or not path.lower().endswith(".md"):
                continue
            is_decision = (
                bool(re.search(r"(?:^|/)(?:adr|adrs|decisions|architecture)(?:/|$)", path, re.I))
                or "decision" in PurePosixPath(path).name.lower()
            )
            if not is_decision:
                continue
            if int(size) > 131072 or len(documents) >= 100 or total + int(size) > 2097152:
                item["exclusion_reason"] = "DOCUMENT_SIZE_OR_COUNT_LIMIT"
                continue
            content = run("cat-file", "blob", oid, limit=131072)
            expected = hashlib.sha1(
                b"blob " + str(len(content)).encode() + b"\x00" + content
            ).hexdigest()
            if expected != oid:
                raise LocalRepositoryError("Git blob identity verification failed")
            try:
                text = content.decode("utf-8")
            except UnicodeDecodeError:
                item["exclusion_reason"] = "NON_UTF8_CONTENT"
                continue
            if "\x00" in text or SECRET.search(text):
                item["exclusion_reason"] = "BINARY_OR_POTENTIAL_SECRET_CONTENT"
                continue
            total += len(content)
            assumptions, interpretation = [], "NO_SUPPORTED_EXPLICIT_ASSUMPTIONS"
            try:
                assumptions = [
                    a.to_dict() for a in extract_explicit_assumptions(text, adr_path=path)
                ]
                interpretation = "EXPLICIT_CANDIDATES_REQUIRE_HUMAN_REVIEW"
            except DiscoveryError:
                pass  # Preserve verbatim source; do not invent structured assumptions.
            documents.append(
                {
                    "path": path,
                    "git_object_id": oid,
                    "sha256": hashlib.sha256(content).hexdigest(),
                    "text": text,
                    "start_line": 1,
                    "end_line": len(text.splitlines()),
                    "source_reference": "git:" + request.snapshot_sha + ":" + path,
                    "interpretation": interpretation,
                    "assumptions": assumptions,
                }
            )
        lines = (
            run("log", "--max-count=101", "--format=%H%x09%ct%x09%s", request.snapshot_sha)
            .decode("utf-8")
            .splitlines()
        )
        commits = []
        patch_bytes, patch_budget_exhausted = 0, False
        for line in lines[:100]:
            sha, timestamp, subject = line.split("\t", 2)
            commits.append(
                {
                    "sha": sha,
                    "committer_time": datetime.fromtimestamp(int(timestamp), UTC).isoformat(),
                    "timestamp_basis": "COMMITTER_TIME_NOT_DECISION_ADOPTION",
                    "subject": "[WITHHELD: potential credential]"
                    if SECRET.search(subject)
                    else subject,
                }
            )
            changes = run(
                "diff-tree",
                "--root",
                "--no-commit-id",
                "--name-status",
                "-r",
                "-z",
                "--no-renames",
                "--diff-merges=first-parent",
                sha,
            ).split(b"\x00")
            for index in range(0, len(changes) - 1, 2):
                change, raw_path = changes[index : index + 2]
                if not change:
                    continue
                path = raw_path.decode("utf-8")
                reason = excluded_path(path, "100644")
                artifact = {
                    "commit_sha": sha,
                    "path": path,
                    "change_type": change.decode("ascii"),
                    "source_reference": "git:" + sha + ":" + path,
                    "patch": None,
                    "sha256": None,
                    "relation_label": None,
                    "temporal_eligibility": "NOT_EVALUATED",
                    "patch_basis": "FIRST_PARENT_OR_ROOT",
                    "exclusion_reason": reason,
                }
                if len(patches) >= 500:
                    patch_budget_exhausted = True
                    break
                patches.append(artifact)
                if reason:
                    continue
                if PurePosixPath(path).suffix.lower() not in {
                    ".py",
                    ".ts",
                    ".tsx",
                    ".md",
                    ".yaml",
                    ".yml",
                    ".toml",
                    ".json",
                    ".sql",
                }:
                    artifact["exclusion_reason"] = "UNSUPPORTED_PATCH_FILE_TYPE"
                    continue
                if patch_bytes >= 2097152:
                    artifact["exclusion_reason"] = "TOTAL_PATCH_BUDGET"
                    continue
                try:
                    raw_patch = run(
                        "show",
                        "--format=",
                        "--root",
                        "--no-ext-diff",
                        "--no-textconv",
                        "--no-renames",
                        "--unified=3",
                        "--diff-merges=first-parent",
                        sha,
                        "--",
                        path,
                        limit=65536,
                    )
                    text = raw_patch.decode("utf-8")
                except ImportBudgetExceeded:
                    raise
                except (LocalRepositoryError, UnicodeError):
                    artifact["exclusion_reason"] = "PATCH_READ_SIZE_OR_ENCODING_LIMIT"
                    continue
                if (
                    SECRET.search(text)
                    or "\x00" in text
                    or "Binary files " in text
                    or re.search(
                        r"(?:file mode|old mode|new mode) (?:120000|160000)|Subproject commit", text
                    )
                ):
                    artifact["exclusion_reason"] = "BINARY_OR_POTENTIAL_SECRET_CONTENT"
                    continue
                if patch_bytes + len(raw_patch) > 2097152:
                    artifact["exclusion_reason"] = "TOTAL_PATCH_BUDGET"
                    continue
                patch_bytes += len(raw_patch)
                artifact["patch"] = text
                artifact["sha256"] = hashlib.sha256(raw_patch).hexdigest()
    return {
        "schema_version": POLICY,
        "input_kind": "REAL_LOCAL_GIT",
        "repository_id": request.repository_id,
        "snapshot_sha": request.snapshot_sha,
        "observed_at": datetime.now(UTC).isoformat(),
        "source_scope": "COMMITTED_OBJECTS_ONLY",
        "files": files,
        "documents": documents,
        "commits": commits,
        "patches": patches,
        "patch_inventory_truncated": patch_budget_exhausted,
        "history_truncated": len(lines) > 100,
        "review_state": "NOT_REVIEWED",
        "aggregate_status": None,
        "coverage": "DOCUMENTS_AND_UNREVIEWED_PATCHES; REVIEW_AND_ASSESSMENT_ARE_SEPARATE_VERSIONED_RECORDS",
        "external_transmission": False,
    }
