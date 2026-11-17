"""Provenance-preserving materialization of local Git evidence candidates."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
import hashlib
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
from typing import Any, Iterable, Sequence

from .discovery import (
    CommitEvidenceCandidate,
    DiscoveryError,
    ExtractedAssumption,
    RepositoryDiscoveryResult,
    discover_repository_evidence,
)
from .domain import CutoffBasis, TemporalEligibility, ValidationError


class MaterializationStatus(str, Enum):
    MATERIALIZED = "MATERIALIZED"
    BINARY_UNAVAILABLE = "BINARY_UNAVAILABLE"
    EMPTY_CHANGE = "EMPTY_CHANGE"
    SIZE_LIMIT_EXCEEDED = "SIZE_LIMIT_EXCEEDED"
    MATERIALIZATION_FAILED = "MATERIALIZATION_FAILED"
    IDENTITY_UNVERIFIED = "IDENTITY_UNVERIFIED"


@dataclass(frozen=True)
class MaterializedEvidenceArtifact:
    """One per-file, unlabeled artifact derived from one eligible commit."""

    evidence_id: str
    snapshot_sha: str
    commit_sha: str
    commit_message: str
    committer_time: datetime | None
    timestamp_basis: str
    relative_path: str
    change_type: str
    hunk_headers: tuple[str, ...]
    patch_content: str | None
    content_fingerprint: str | None
    source_reference: str
    status: MaterializationStatus
    failure_or_exclusion_reason: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.status, MaterializationStatus):
            try:
                object.__setattr__(self, "status", MaterializationStatus(self.status))
            except (TypeError, ValueError) as exc:
                raise ValidationError("status has an unsupported value") from exc
        if not isinstance(self.evidence_id, str) or not self.evidence_id.strip():
            raise ValidationError("evidence_id must be a non-empty string")
        if not isinstance(self.source_reference, str) or not self.source_reference.strip():
            raise ValidationError("source_reference must be a non-empty string")
        if not re.fullmatch(r"[0-9a-fA-F]{40}", self.snapshot_sha):
            raise ValidationError("snapshot_sha must be a 40-character hexadecimal SHA")
        if not re.fullmatch(r"[0-9a-fA-F]{40}", self.commit_sha):
            raise ValidationError("commit_sha must be a 40-character hexadecimal SHA")
        if self.timestamp_basis != "COMMITTER_TIME":
            raise ValidationError("timestamp_basis must be COMMITTER_TIME")
        if self.committer_time is not None and self.committer_time.tzinfo is None:
            raise ValidationError("committer_time must include a timezone")
        _validate_relative_path(self.relative_path)
        if self.content_fingerprint is not None and not re.fullmatch(
            r"[0-9a-fA-F]{64}", self.content_fingerprint
        ):
            raise ValidationError("content_fingerprint must be a 64-character SHA-256")
        if self.status is MaterializationStatus.MATERIALIZED and self.patch_content is None:
            raise ValidationError("materialized artifacts require patch_content")
        if self.patch_content is not None and self.content_fingerprint is None:
            raise ValidationError("patch_content requires content_fingerprint")
        if self.status is MaterializationStatus.MATERIALIZED and self.failure_or_exclusion_reason:
            raise ValidationError("materialized artifacts cannot have a failure reason")

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "snapshot_sha": self.snapshot_sha,
            "commit_sha": self.commit_sha,
            "commit_message": self.commit_message,
            "committer_time": _timestamp_to_dict(self.committer_time),
            "timestamp_basis": self.timestamp_basis,
            "relative_path": self.relative_path,
            "change_type": self.change_type,
            "hunk_headers": list(self.hunk_headers),
            "patch_content": self.patch_content,
            "content_fingerprint": self.content_fingerprint,
            "source_reference": self.source_reference,
            "status": self.status.value,
            "failure_or_exclusion_reason": self.failure_or_exclusion_reason,
        }


@dataclass(frozen=True)
class RepositoryEvidenceResult:
    """Combined discovery and materialization output."""

    discovery: RepositoryDiscoveryResult
    artifacts: tuple[MaterializedEvidenceArtifact, ...]

    @property
    def assumptions(self) -> tuple[ExtractedAssumption, ...]:
        return self.discovery.assumptions

    @property
    def candidates(self) -> tuple[CommitEvidenceCandidate, ...]:
        return self.discovery.candidates

    def to_dict(self) -> dict[str, Any]:
        result = self.discovery.to_dict()
        result["materialized_artifacts"] = [artifact.to_dict() for artifact in self.artifacts]
        return result


def _timestamp_to_dict(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _validate_relative_path(value: str) -> None:
    if not isinstance(value, str) or not value or value.startswith("/"):
        raise ValidationError("relative_path must be repository-relative")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or "\\" in value:
        raise ValidationError("relative_path must not contain traversal or backslashes")


def _run_git_text(repository: Path, arguments: list[str]) -> str:
    try:
        completed = subprocess.run(
            ["git", *arguments],
            cwd=repository,
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = getattr(exc, "stderr", None) or str(exc)
        raise DiscoveryError(
            f"Git command failed: {' '.join(arguments)}: {detail.strip()}"
        ) from exc
    return completed.stdout


def _parse_commit_metadata(repository: Path, candidate: CommitEvidenceCandidate) -> tuple[str, datetime, str]:
    metadata = _run_git_text(
        repository,
        ["show", "-s", "--format=%H%x1f%ct%x1f%s", candidate.commit_sha],
    ).rstrip("\n")
    parts = metadata.split("\x1f", 2)
    if len(parts) != 3 or parts[0].lower() != candidate.commit_sha.lower():
        raise DiscoveryError(f"commit identity could not be verified for {candidate.commit_sha}")
    try:
        commit_time = datetime.fromtimestamp(int(parts[1]), tz=timezone.utc)
    except (TypeError, ValueError, OverflowError) as exc:
        raise DiscoveryError(f"invalid committer timestamp for {candidate.commit_sha}") from exc
    if candidate.commit_time is None or commit_time != candidate.commit_time.astimezone(timezone.utc):
        raise DiscoveryError(f"commit timestamp could not be verified for {candidate.commit_sha}")
    return parts[0], commit_time, parts[2]


def _changed_file_types(repository: Path, commit_sha: str) -> dict[str, str]:
    output = _run_git_text(
        repository,
        [
            "diff-tree",
            "--root",
            "--no-commit-id",
            "--name-status",
            "-z",
            "-r",
            "--find-renames",
            commit_sha,
        ],
    )
    fields = output.split("\x00")
    result: dict[str, str] = {}
    index = 0
    while index < len(fields) and fields[index]:
        status = fields[index]
        index += 1
        if not status:
            break
        code = status[0]
        if code in {"R", "C"}:
            if index + 1 >= len(fields):
                raise DiscoveryError(f"malformed changed-path metadata for {commit_sha}")
            index += 1
            path = fields[index]
            index += 1
        else:
            if index >= len(fields):
                raise DiscoveryError(f"malformed changed-path metadata for {commit_sha}")
            path = fields[index]
            index += 1
        if path:
            result[path] = {
                "A": "ADDED",
                "D": "DELETED",
                "M": "MODIFIED",
                "R": "RENAMED",
                "C": "COPIED",
            }.get(code, "CHANGED")
    return result


def _write_patch_to_tempfile(
    repository: Path,
    commit_sha: str,
    relative_path: str,
) -> tuple[Path, int]:
    temporary = tempfile.NamedTemporaryFile(prefix="driftwatch-patch-", delete=False)
    temporary_path = Path(temporary.name)
    temporary.close()
    try:
        _run_git_text(
            repository,
            [
                "show",
                "--format=",
                "--no-ext-diff",
                "--no-textconv",
                "--full-index",
                "--binary",
                "-U3",
                "--find-renames",
                f"--output={temporary_path}",
                commit_sha,
                "--",
                relative_path,
            ],
        )
        return temporary_path, temporary_path.stat().st_size
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise


def _artifact_id(snapshot_sha: str, commit_sha: str, relative_path: str) -> str:
    value = "\0".join((snapshot_sha.lower(), commit_sha.lower(), relative_path))
    return f"git-evidence-{hashlib.sha256(value.encode('utf-8')).hexdigest()}"


def _fingerprint(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _materialize_path(
    repository: Path,
    discovery: RepositoryDiscoveryResult,
    candidate: CommitEvidenceCandidate,
    relative_path: str,
    *,
    change_type: str,
    max_patch_bytes: int,
) -> MaterializedEvidenceArtifact:
    evidence_id = _artifact_id(discovery.snapshot_sha, candidate.commit_sha, relative_path)
    source_reference = f"{candidate.source_reference}:{relative_path}"
    base = {
        "evidence_id": evidence_id,
        "snapshot_sha": discovery.snapshot_sha,
        "commit_sha": candidate.commit_sha,
        "commit_message": candidate.commit_message,
        "committer_time": candidate.commit_time,
        "timestamp_basis": candidate.timestamp_basis,
        "relative_path": relative_path,
        "change_type": change_type,
        "hunk_headers": (),
        "patch_content": None,
        "content_fingerprint": None,
        "source_reference": source_reference,
    }
    patch_path: Path | None = None
    try:
        patch_path, patch_size = _write_patch_to_tempfile(
            repository, candidate.commit_sha, relative_path
        )
        fingerprint = _fingerprint(patch_path)
        base["content_fingerprint"] = fingerprint
        if patch_size == 0:
            base["status"] = MaterializationStatus.EMPTY_CHANGE
            base["failure_or_exclusion_reason"] = "commit has no materializable patch for this path"
            return MaterializedEvidenceArtifact(**base)
        if patch_size > max_patch_bytes:
            base["status"] = MaterializationStatus.SIZE_LIMIT_EXCEEDED
            base["failure_or_exclusion_reason"] = (
                f"patch size {patch_size} exceeds limit {max_patch_bytes}; "
                "content was not silently truncated"
            )
            return MaterializedEvidenceArtifact(**base)
        patch_bytes = patch_path.read_bytes()
        if b"Binary files " in patch_bytes or b"GIT binary patch" in patch_bytes:
            base["status"] = MaterializationStatus.BINARY_UNAVAILABLE
            base["failure_or_exclusion_reason"] = (
                "binary content is not decoded into a text evidence excerpt"
            )
            return MaterializedEvidenceArtifact(**base)
        try:
            patch_content = patch_bytes.decode("utf-8")
        except UnicodeDecodeError:
            base["status"] = MaterializationStatus.BINARY_UNAVAILABLE
            base["failure_or_exclusion_reason"] = (
                "non-UTF-8 content is not decoded into a text evidence excerpt"
            )
            return MaterializedEvidenceArtifact(**base)
        base["patch_content"] = patch_content
        base["hunk_headers"] = tuple(
            line for line in patch_content.splitlines() if line.startswith("@@")
        )
        base["status"] = MaterializationStatus.MATERIALIZED
        base["failure_or_exclusion_reason"] = None
        return MaterializedEvidenceArtifact(**base)
    except (OSError, DiscoveryError) as exc:
        base["status"] = MaterializationStatus.MATERIALIZATION_FAILED
        base["failure_or_exclusion_reason"] = str(exc)
        return MaterializedEvidenceArtifact(**base)
    finally:
        if patch_path is not None:
            patch_path.unlink(missing_ok=True)


def materialize_repository_evidence(
    discovery: RepositoryDiscoveryResult,
    selected_candidates: Sequence[CommitEvidenceCandidate] | None = None,
    *,
    max_patch_bytes: int = 1024 * 1024,
) -> tuple[MaterializedEvidenceArtifact, ...]:
    """Materialize selected eligible discovery candidates as per-file artifacts."""

    if not isinstance(max_patch_bytes, int) or isinstance(max_patch_bytes, bool) or max_patch_bytes < 1:
        raise DiscoveryError("max_patch_bytes must be a positive integer")
    repository = Path(discovery.repository_path)
    if not repository.is_dir():
        raise DiscoveryError(f"repository path is not a directory: {repository}")
    current_snapshot = _run_git_text(repository, ["rev-parse", "HEAD"]).strip()
    if current_snapshot.lower() != discovery.snapshot_sha.lower():
        raise DiscoveryError(
            "repository HEAD changed since discovery; source identity cannot be verified"
        )
    known = {candidate.commit_sha: candidate for candidate in discovery.candidates}
    selected = (
        tuple(candidate for candidate in discovery.candidates
              if candidate.temporal_eligibility is TemporalEligibility.ELIGIBLE)
        if selected_candidates is None
        else tuple(selected_candidates)
    )
    artifacts: list[MaterializedEvidenceArtifact] = []
    seen: set[tuple[str, str]] = set()
    for candidate in selected:
        known_candidate = known.get(candidate.commit_sha)
        if known_candidate != candidate:
            raise DiscoveryError(
                f"selected candidate is not the exact discovery result for {candidate.commit_sha}"
            )
        if candidate.temporal_eligibility is not TemporalEligibility.ELIGIBLE:
            continue
        _parse_commit_metadata(repository, candidate)
        path_types = _changed_file_types(repository, candidate.commit_sha)
        for relative_path in candidate.changed_paths:
            if relative_path == "<no recorded paths>" or (candidate.commit_sha, relative_path) in seen:
                continue
            seen.add((candidate.commit_sha, relative_path))
            artifacts.append(
                _materialize_path(
                    repository,
                    discovery,
                    candidate,
                    relative_path,
                    change_type=path_types.get(relative_path, "CHANGED"),
                    max_patch_bytes=max_patch_bytes,
                )
            )
    return tuple(artifacts)


def discover_and_materialize_repository_evidence(
    repository_path: str | Path,
    adr_path: str | Path,
    *,
    cutoff_time: datetime,
    cutoff_basis: CutoffBasis,
    selected_commit_shas: Iterable[str] | None = None,
    max_patch_bytes: int = 1024 * 1024,
) -> RepositoryEvidenceResult:
    """Run existing discovery, then materialize selected eligible candidates."""

    discovery = discover_repository_evidence(
        repository_path,
        adr_path,
        cutoff_time=cutoff_time,
        cutoff_basis=cutoff_basis,
    )
    if selected_commit_shas is None:
        selected = None
    else:
        by_sha = {candidate.commit_sha: candidate for candidate in discovery.candidates}
        selected = tuple(
            by_sha[sha]
            for sha in selected_commit_shas
            if sha in by_sha
        )
    artifacts = materialize_repository_evidence(
        discovery,
        selected,
        max_patch_bytes=max_patch_bytes,
    )
    return RepositoryEvidenceResult(discovery=discovery, artifacts=artifacts)
