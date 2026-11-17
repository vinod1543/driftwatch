from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from driftwatch import (
    CutoffBasis,
    DiscoveryError,
    MaterializationStatus,
    discover_and_materialize_repository_evidence,
    discover_repository_evidence,
    materialize_repository_evidence,
)


UTC = timezone.utc


def _git(repository: Path, *arguments: str, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(
        ["git", *arguments],
        cwd=repository,
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    return result.stdout


def _commit(repository: Path, message: str, when: str, *, allow_empty: bool = False) -> str:
    env = os.environ.copy()
    env.update(
        {
            "GIT_AUTHOR_NAME": "Synthetic Test",
            "GIT_AUTHOR_EMAIL": "synthetic@example.invalid",
            "GIT_COMMITTER_NAME": "Synthetic Test",
            "GIT_COMMITTER_EMAIL": "synthetic@example.invalid",
            "GIT_AUTHOR_DATE": when,
            "GIT_COMMITTER_DATE": when,
        }
    )
    _git(repository, "add", ".")
    arguments = ["commit", "-m", message]
    if allow_empty:
        arguments.insert(1, "--allow-empty")
    _git(repository, *arguments, env=env)
    return _git(repository, "rev-parse", "HEAD").strip()


class MaterializationTests(unittest.TestCase):
    def _repository(self) -> tuple[tempfile.TemporaryDirectory[str], Path, Path]:
        temporary = tempfile.TemporaryDirectory()
        repository = Path(temporary.name) / "synthetic repository"
        repository.mkdir()
        _git(repository, "init", "-q")
        _git(repository, "config", "user.name", "Synthetic Test")
        _git(repository, "config", "user.email", "synthetic@example.invalid")
        adr = repository / "docs" / "architecture decision.md"
        adr.parent.mkdir()
        adr.write_text(
            "# Decision\n\n## Assumptions\n\n"
            "- [availability] The service remains available during upgrades.\n"
            "- [traceability] Changes remain traceable.\n",
            encoding="utf-8",
        )
        _commit(repository, "record synthetic ADR", "2026-01-01T00:00:00+00:00")
        return temporary, repository, adr

    def _discover(self, repository: Path, adr: Path):
        return discover_repository_evidence(
            repository,
            adr,
            cutoff_time=datetime(2026, 1, 1, 12, tzinfo=UTC),
            cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
        )

    def test_materializes_text_changes_per_path_with_traceable_hunks(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        (repository / "src").mkdir()
        (repository / "src" / "service.py").write_text("available = True\n", encoding="utf-8")
        (repository / "docs" / "notes.md").write_text("traceable\n", encoding="utf-8")
        commit_sha = _commit(
            repository,
            "preserve service availability",
            "2026-01-02T00:00:00+00:00",
        )
        discovery = self._discover(repository, adr)
        selected = tuple(
            candidate for candidate in discovery.candidates if candidate.commit_sha == commit_sha
        )
        artifacts = materialize_repository_evidence(discovery, selected)
        self.assertEqual(
            {artifact.relative_path for artifact in artifacts},
            {"docs/notes.md", "src/service.py"},
        )
        self.assertTrue(all(artifact.status is MaterializationStatus.MATERIALIZED for artifact in artifacts))
        self.assertTrue(all(artifact.patch_content for artifact in artifacts))
        self.assertTrue(all(artifact.hunk_headers for artifact in artifacts))
        self.assertTrue(all(artifact.snapshot_sha == discovery.snapshot_sha for artifact in artifacts))
        self.assertTrue(all(artifact.commit_sha == commit_sha for artifact in artifacts))
        self.assertTrue(all(artifact.committer_time == datetime(2026, 1, 2, tzinfo=UTC) for artifact in artifacts))

    def test_added_modified_deleted_and_binary_changes_are_explicit(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        (repository / "modified.txt").write_text("before\n", encoding="utf-8")
        (repository / "deleted.txt").write_text("remove me\n", encoding="utf-8")
        _commit(repository, "add files", "2026-01-02T00:00:00+00:00")
        (repository / "modified.txt").write_text("after\n", encoding="utf-8")
        (repository / "deleted.txt").unlink()
        (repository / "added.txt").write_text("new\n", encoding="utf-8")
        (repository / "image.bin").write_bytes(b"\x00\x01\x02\xff\x00")
        commit_sha = _commit(repository, "change files", "2026-01-03T00:00:00+00:00")
        discovery = self._discover(repository, adr)
        selected = tuple(item for item in discovery.candidates if item.commit_sha == commit_sha)
        artifacts = materialize_repository_evidence(discovery, selected)
        statuses = {artifact.relative_path: artifact.status for artifact in artifacts}
        self.assertEqual(statuses["added.txt"], MaterializationStatus.MATERIALIZED)
        self.assertEqual(statuses["modified.txt"], MaterializationStatus.MATERIALIZED)
        self.assertEqual(statuses["deleted.txt"], MaterializationStatus.MATERIALIZED)
        self.assertEqual(statuses["image.bin"], MaterializationStatus.BINARY_UNAVAILABLE)
        self.assertIsNone(next(item for item in artifacts if item.relative_path == "image.bin").patch_content)

    def test_cutoff_and_empty_commits_are_not_materialized(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        before_sha = _commit(repository, "before cutoff", "2026-01-01T12:00:00+00:00", allow_empty=True)
        after_sha = _commit(repository, "empty after cutoff", "2026-01-02T00:00:00+00:00", allow_empty=True)
        discovery = self._discover(repository, adr)
        artifacts = materialize_repository_evidence(discovery)
        self.assertEqual(artifacts, ())
        self.assertIn(before_sha, {item.commit_sha for item in discovery.candidates})
        self.assertIn(after_sha, {item.commit_sha for item in discovery.candidates})
        self.assertTrue(all(item.relative_path != "<no recorded paths>" for item in artifacts))

    def test_ids_and_hashes_are_stable_and_pipeline_is_integrated(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        path = repository / "service availability.txt"
        path.write_text("available\n", encoding="utf-8")
        commit_sha = _commit(repository, "trace service availability", "2026-01-02T00:00:00+00:00")
        first = discover_and_materialize_repository_evidence(
            repository,
            adr,
            cutoff_time=datetime(2026, 1, 1, 12, tzinfo=UTC),
            cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
            selected_commit_shas=[commit_sha],
        )
        second = discover_and_materialize_repository_evidence(
            repository,
            adr,
            cutoff_time=datetime(2026, 1, 1, 12, tzinfo=UTC),
            cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
            selected_commit_shas=[commit_sha],
        )
        self.assertEqual(first.to_dict(), second.to_dict())
        artifact = first.artifacts[0]
        self.assertEqual(
            artifact.content_fingerprint,
            hashlib.sha256(artifact.patch_content.encode("utf-8")).hexdigest(),
        )
        self.assertEqual(first.assumptions, first.discovery.assumptions)
        self.assertEqual(first.candidates, first.discovery.candidates)

    def test_large_patch_is_not_silently_truncated(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        (repository / "large.txt").write_text("x\n" * 100, encoding="utf-8")
        commit_sha = _commit(repository, "large change", "2026-01-02T00:00:00+00:00")
        discovery = self._discover(repository, adr)
        selected = tuple(item for item in discovery.candidates if item.commit_sha == commit_sha)
        artifacts = materialize_repository_evidence(discovery, selected, max_patch_bytes=10)
        artifact = next(item for item in artifacts if item.relative_path == "large.txt")
        self.assertEqual(artifact.status, MaterializationStatus.SIZE_LIMIT_EXCEEDED)
        self.assertIsNone(artifact.patch_content)
        self.assertIn("not silently truncated", artifact.failure_or_exclusion_reason or "")
        self.assertIsNotNone(artifact.content_fingerprint)

    def test_identity_failure_and_repository_state_are_explicit(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        (repository / "file.txt").write_text("content\n", encoding="utf-8")
        commit_sha = _commit(repository, "content change", "2026-01-02T00:00:00+00:00")
        discovery = self._discover(repository, adr)
        before_status = _git(repository, "status", "--porcelain")
        selected = tuple(item for item in discovery.candidates if item.commit_sha == commit_sha)
        materialize_repository_evidence(discovery, selected)
        self.assertEqual(_git(repository, "status", "--porcelain"), before_status)
        self.assertEqual(_git(repository, "rev-parse", "HEAD").strip(), discovery.snapshot_sha)
        with self.assertRaises(DiscoveryError):
            materialize_repository_evidence(
                discovery,
                selected,
                max_patch_bytes=0,
            )

    def test_git_subprocess_failure_is_reported(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        (repository / "file.txt").write_text("content\n", encoding="utf-8")
        commit_sha = _commit(repository, "content change", "2026-01-02T00:00:00+00:00")
        discovery = self._discover(repository, adr)
        selected = tuple(item for item in discovery.candidates if item.commit_sha == commit_sha)
        git_directory = repository / ".git"
        hidden_git_directory = repository / ".git-hidden"
        git_directory.rename(hidden_git_directory)
        self.addCleanup(lambda: hidden_git_directory.rename(git_directory))
        with self.assertRaises(DiscoveryError):
            materialize_repository_evidence(discovery, selected)
