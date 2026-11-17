"""Deterministic local ADR assumption extraction and Git evidence discovery.

This module produces candidate evidence only. It does not assign evidence
relation labels or infer an aggregate assumption status.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
import hashlib
import re
import subprocess
from pathlib import Path
from typing import Any, Iterable

from .domain import CutoffBasis, TemporalEligibility, ValidationError


class DiscoveryError(ValidationError):
    """Raised when ADR extraction or local Git inspection cannot proceed."""


@dataclass(frozen=True)
class ExtractedAssumption:
    assumption_id: str
    adr_id: str
    adr_path: str
    text: str
    source_section: str
    start_line: int
    end_line: int
    explicit: bool = True

    def __post_init__(self) -> None:
        for field in (
            "assumption_id",
            "adr_id",
            "adr_path",
            "text",
            "source_section",
        ):
            if not isinstance(getattr(self, field), str) or not getattr(self, field).strip():
                raise ValidationError(f"{field} must be a non-empty string")
        if self.start_line < 1 or self.end_line < self.start_line:
            raise ValidationError("assumption source line range is invalid")
        if not self.explicit:
            raise ValidationError("only explicit assumptions are supported")

    def to_dict(self) -> dict[str, Any]:
        return {
            "assumption_id": self.assumption_id,
            "adr_id": self.adr_id,
            "adr_path": self.adr_path,
            "text": self.text,
            "source_section": self.source_section,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "explicit": self.explicit,
        }


@dataclass(frozen=True)
class CommitEvidenceCandidate:
    commit_sha: str
    commit_time: datetime | None
    timestamp_basis: str
    commit_message: str
    changed_paths: tuple[str, ...]
    source_reference: str
    temporal_eligibility: TemporalEligibility
    exclusion_reason: str | None = None
    relevance_score: int = 0
    matched_terms: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[0-9a-fA-F]{40}", self.commit_sha):
            raise ValidationError("commit_sha must be a 40-character hexadecimal SHA")
        if self.timestamp_basis != "COMMITTER_TIME":
            raise ValidationError("timestamp_basis must be COMMITTER_TIME")
        if not self.changed_paths:
            raise ValidationError("changed_paths must not be empty")
        if any(not path.strip() for path in self.changed_paths):
            raise ValidationError("changed_paths must contain non-empty paths")
        if self.temporal_eligibility is TemporalEligibility.ELIGIBLE and self.exclusion_reason:
            raise ValidationError("eligible candidates cannot have an exclusion reason")
        if self.temporal_eligibility is not TemporalEligibility.ELIGIBLE and not self.exclusion_reason:
            raise ValidationError("excluded candidates require an exclusion reason")
        if self.relevance_score < 0:
            raise ValidationError("relevance_score must be non-negative")

    def to_dict(self) -> dict[str, Any]:
        return {
            "commit_sha": self.commit_sha,
            "commit_time": (
                None
                if self.commit_time is None
                else self.commit_time.isoformat().replace("+00:00", "Z")
            ),
            "timestamp_basis": self.timestamp_basis,
            "commit_message": self.commit_message,
            "changed_paths": list(self.changed_paths),
            "source_reference": self.source_reference,
            "temporal_eligibility": self.temporal_eligibility.value,
            "exclusion_reason": self.exclusion_reason,
            "relevance_score": self.relevance_score,
            "matched_terms": list(self.matched_terms),
        }


@dataclass(frozen=True)
class RepositoryDiscoveryResult:
    repository_path: str
    snapshot_sha: str
    cutoff_basis: CutoffBasis
    cutoff_time: datetime
    adr: ExtractedAssumption
    assumptions: tuple[ExtractedAssumption, ...]
    candidates: tuple[CommitEvidenceCandidate, ...]

    def __post_init__(self) -> None:
        if not self.assumptions:
            raise ValidationError("assumptions must not be empty")
        if not self.cutoff_time.tzinfo:
            raise ValidationError("cutoff_time must include a timezone")

    def to_dict(self) -> dict[str, Any]:
        return {
            "repository_path": self.repository_path,
            "snapshot_sha": self.snapshot_sha,
            "cutoff_basis": self.cutoff_basis.value,
            "cutoff_time": self.cutoff_time.isoformat().replace("+00:00", "Z"),
            "adr": self.adr.to_dict(),
            "assumptions": [item.to_dict() for item in self.assumptions],
            "candidates": [item.to_dict() for item in self.candidates],
        }


_ASSUMPTION_SECTION = re.compile(r"^(#{2})\s+Assumptions\s*$", re.IGNORECASE)
_NEXT_SECTION = re.compile(r"^#{1,6}\s+")
_ASSUMPTION_ENTRY = re.compile(r"^\s*-\s+\[([A-Za-z0-9][A-Za-z0-9._-]*)\]\s+(.+?)\s*$")
_WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
_STOP_WORDS = frozenset(
    {
        "about",
        "after",
        "against",
        "agreed",
        "and",
        "are",
        "below",
        "bounded",
        "during",
        "for",
        "from",
        "into",
        "keeps",
        "limit",
        "must",
        "remains",
        "stays",
        "that",
        "the",
        "this",
        "will",
        "with",
    }
)


def extract_explicit_assumptions(
    adr_text: str,
    *,
    adr_path: str,
    adr_id: str | None = None,
) -> tuple[ExtractedAssumption, ...]:
    """Extract entries from the exact ``## Assumptions`` Markdown section.

    Each entry must be ``- [stable-id] assumption text``. Other prose is not
    interpreted as an assumption.
    """

    if not isinstance(adr_text, str) or not adr_text.strip():
        raise DiscoveryError("ADR text must be a non-empty string")
    if not isinstance(adr_path, str) or not adr_path.strip():
        raise DiscoveryError("adr_path must be a non-empty string")
    normalized_path = Path(adr_path).as_posix()
    identifier = adr_id or Path(normalized_path).with_suffix("").as_posix()
    lines = adr_text.splitlines()
    section_start = next(
        (index for index, line in enumerate(lines) if _ASSUMPTION_SECTION.fullmatch(line)),
        None,
    )
    if section_start is None:
        raise DiscoveryError("ADR is missing the exact '## Assumptions' section")

    entries: list[ExtractedAssumption] = []
    seen: set[str] = set()
    for index in range(section_start + 1, len(lines)):
        line = lines[index]
        if _NEXT_SECTION.match(line):
            break
        if not line.strip():
            continue
        match = _ASSUMPTION_ENTRY.fullmatch(line)
        if match is None:
            raise DiscoveryError(
                f"malformed assumption entry at {normalized_path}:{index + 1}; "
                "expected '- [stable-id] text'"
            )
        assumption_id, text = match.groups()
        if assumption_id in seen:
            raise DiscoveryError(f"duplicate assumption id {assumption_id!r}")
        seen.add(assumption_id)
        entries.append(
            ExtractedAssumption(
                assumption_id=assumption_id,
                adr_id=identifier,
                adr_path=normalized_path,
                text=text,
                source_section="Assumptions",
                start_line=index + 1,
                end_line=index + 1,
            )
        )
    if not entries:
        raise DiscoveryError("the Assumptions section contains no entries")
    return tuple(entries)


def _run_git(repository: Path, arguments: list[str]) -> str:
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
        raise DiscoveryError(f"Git command failed: {' '.join(arguments)}: {detail.strip()}") from exc
    return completed.stdout


def _repository_root(repository_path: str | Path) -> Path:
    path = Path(repository_path).expanduser().resolve()
    if not path.is_dir():
        raise DiscoveryError(f"repository path is not a directory: {repository_path}")
    root_text = _run_git(path, ["rev-parse", "--show-toplevel"]).strip()
    if not root_text:
        raise DiscoveryError(f"not a Git repository: {repository_path}")
    return Path(root_text).resolve()


def _parse_commit_time(value: str, sha: str) -> datetime:
    try:
        return datetime.fromtimestamp(int(value), tz=timezone.utc)
    except (TypeError, ValueError, OverflowError) as exc:
        raise DiscoveryError(f"invalid committer timestamp for {sha}") from exc


def _commit_records(repository: Path) -> tuple[CommitEvidenceCandidate, ...]:
    hashes = _run_git(repository, ["log", "--format=%H", "HEAD"]).splitlines()
    records: list[CommitEvidenceCandidate] = []
    for sha in hashes:
        metadata = _run_git(repository, ["show", "-s", "--format=%H%x1f%ct%x1f%s", sha])
        parts = metadata.rstrip("\n").split("\x1f", 2)
        if len(parts) != 3:
            raise DiscoveryError(f"malformed Git metadata for commit {sha}")
        commit_sha, timestamp, message = parts
        changed_output = _run_git(
            repository,
            ["diff-tree", "--root", "--no-commit-id", "--name-only", "-r", sha],
        )
        changed_paths = tuple(sorted(path for path in changed_output.splitlines() if path))
        if not changed_paths:
            changed_paths = ("<no recorded paths>",)
        records.append(
            CommitEvidenceCandidate(
                commit_sha=commit_sha,
                commit_time=_parse_commit_time(timestamp, commit_sha),
                timestamp_basis="COMMITTER_TIME",
                commit_message=message,
                changed_paths=changed_paths,
                source_reference=f"git:{commit_sha}",
                temporal_eligibility=TemporalEligibility.ELIGIBLE,
            )
        )
    return tuple(records)


def _terms(text: str) -> tuple[str, ...]:
    return tuple(
        sorted(
            {
                token.lower()
                for token in _WORD.findall(text)
                if len(token) > 2 and token.lower() not in _STOP_WORDS
            }
        )
    )


def _rank_candidate(candidate: CommitEvidenceCandidate, terms: tuple[str, ...]) -> CommitEvidenceCandidate:
    message = candidate.commit_message.lower()
    paths = " ".join(candidate.changed_paths).lower()
    matched = tuple(term for term in terms if term in message or term in paths)
    score = sum((2 if term in message else 0) + (1 if term in paths else 0) for term in matched)
    return replace(
        candidate,
        relevance_score=score,
        matched_terms=matched,
    )


def discover_repository_evidence(
    repository_path: str | Path,
    adr_path: str | Path,
    *,
    cutoff_time: datetime,
    cutoff_basis: CutoffBasis,
) -> RepositoryDiscoveryResult:
    """Extract assumptions and rank local Git commits after ``cutoff_time``.

    Commits at or before the cutoff are returned with ``INELIGIBLE`` and an
    exclusion reason. Eligible commits are ranked by lexical term matches:
    two points for a term in the commit subject and one point for a changed
    path. Results sort by descending score, then commit time, then SHA.
    """

    if not isinstance(cutoff_time, datetime) or cutoff_time.tzinfo is None:
        raise DiscoveryError("cutoff_time must be a timezone-aware datetime")
    if not isinstance(cutoff_basis, CutoffBasis):
        try:
            cutoff_basis = CutoffBasis(cutoff_basis)
        except (TypeError, ValueError) as exc:
            raise DiscoveryError("cutoff_basis is invalid") from exc
    root = _repository_root(repository_path)
    adr_file = Path(adr_path)
    if not adr_file.is_absolute():
        adr_file = root / adr_file
    adr_file = adr_file.resolve()
    try:
        relative_adr = adr_file.relative_to(root).as_posix()
    except ValueError as exc:
        raise DiscoveryError("adr_path must be inside the repository") from exc
    if not adr_file.is_file():
        raise DiscoveryError(f"ADR path does not exist: {relative_adr}")
    try:
        adr_text = adr_file.read_text(encoding="utf-8")
    except OSError as exc:
        raise DiscoveryError(f"could not read ADR path {relative_adr}: {exc}") from exc

    assumptions = extract_explicit_assumptions(adr_text, adr_path=relative_adr)
    records = _commit_records(root)
    terms = _terms(" ".join(item.text for item in assumptions))
    ranked: list[CommitEvidenceCandidate] = []
    for candidate in records:
        if candidate.commit_time is None:
            ranked.append(
                replace(
                    candidate,
                    temporal_eligibility=TemporalEligibility.TEMPORALLY_UNCERTAIN,
                    exclusion_reason="committer timestamp is unavailable",
                )
            )
        elif candidate.commit_time <= cutoff_time.astimezone(timezone.utc):
            ranked.append(
                replace(
                    candidate,
                    temporal_eligibility=TemporalEligibility.INELIGIBLE,
                    exclusion_reason="commit is not after the cutoff",
                )
            )
        else:
            ranked.append(_rank_candidate(candidate, terms))
    ranked.sort(
        key=lambda item: (
            item.temporal_eligibility is not TemporalEligibility.ELIGIBLE,
            -item.relevance_score if item.temporal_eligibility is TemporalEligibility.ELIGIBLE else 0,
            item.commit_time or datetime.min.replace(tzinfo=timezone.utc),
            item.commit_sha,
        )
    )
    snapshot_sha = _run_git(root, ["rev-parse", "HEAD"]).strip()
    return RepositoryDiscoveryResult(
        repository_path=str(root),
        snapshot_sha=snapshot_sha,
        cutoff_basis=cutoff_basis,
        cutoff_time=cutoff_time.astimezone(timezone.utc),
        adr=assumptions[0],
        assumptions=assumptions,
        candidates=tuple(ranked),
    )
