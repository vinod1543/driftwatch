from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from driftwatch import (
    CANDIDATE_BUNDLE_FORMAT_VERSION,
    CutoffBasis,
    CandidateEvidenceBundle,
    MaterializationStatus,
    ValidationError,
    build_candidate_bundle_from_repository,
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


class CandidateBridgeTests(unittest.TestCase):
    def _repository(self) -> tuple[tempfile.TemporaryDirectory[str], Path, Path]:
        temporary = tempfile.TemporaryDirectory()
        repository = Path(temporary.name) / "bridge repository with spaces"
        repository.mkdir()
        _git(repository, "init", "-q")
        _git(repository, "config", "user.name", "Synthetic Test")
        _git(repository, "config", "user.email", "synthetic@example.invalid")
        adr = repository / "docs" / "architecture decision.md"
        adr.parent.mkdir()
        adr.write_text(
            "# Decision\n\n## Assumptions\n\n"
            "- [availability] The service remains available.\n"
            "- [traceability] Changes remain traceable.\n",
            encoding="utf-8",
        )
        _commit(repository, "record synthetic ADR", "2026-01-01T00:00:00+00:00")
        return temporary, repository, adr

    def _build(self, repository: Path, adr: Path, **kwargs):
        return build_candidate_bundle_from_repository(
            repository,
            adr,
            cutoff_time=datetime(2026, 1, 1, 12, tzinfo=UTC),
            cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
            **kwargs,
        )

    def test_public_pipeline_exports_and_reloads_complete_provenance(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        (repository / "src").mkdir()
        (repository / "src" / "service file.py").write_text("available = True\n", encoding="utf-8")
        eligible_sha = _commit(
            repository,
            "preserve service availability",
            "2026-01-02T00:00:00+00:00",
        )
        excluded_sha = _commit(
            repository,
            "later commit is after snapshot cutoff",
            "2026-01-03T00:00:00+00:00",
            allow_empty=True,
        )
        bundle = self._build(repository, adr)
        self.assertEqual(bundle.format_version, CANDIDATE_BUNDLE_FORMAT_VERSION)
        self.assertTrue(bundle.search_id.startswith("git-search-"))
        self.assertTrue(bundle.bundle_id.startswith("git-candidate-bundle-"))
        self.assertEqual(
            {item.assumption_id for item in bundle.assumptions},
            {"availability", "traceability"},
        )
        candidate_by_sha = {item.commit_sha: item for item in bundle.candidates}
        self.assertTrue(candidate_by_sha[eligible_sha].evidence_ids)
        self.assertEqual(candidate_by_sha[excluded_sha].evidence_ids, ())
        self.assertTrue(all(
            item.snapshot_sha == bundle.snapshot_sha for item in bundle.candidates
        ))
        self.assertTrue(all(
            artifact.relative_path == "src/service file.py"
            for artifact in bundle.artifacts
        ))
        self.assertEqual(
            CandidateEvidenceBundle.from_json(bundle.to_json()).to_dict(),
            bundle.to_dict(),
        )

    def test_serialization_is_deterministic_and_keeps_failure_statuses(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        (repository / "binary.bin").write_bytes(b"\x00\x01\xff")
        commit_sha = _commit(repository, "trace binary", "2026-01-02T00:00:00+00:00")
        first = self._build(repository, adr, selected_commit_shas=[commit_sha], max_patch_bytes=1)
        second = self._build(repository, adr, selected_commit_shas=[commit_sha], max_patch_bytes=1)
        self.assertEqual(first.to_json(), second.to_json())
        self.assertEqual(len(first.artifacts), 1)
        self.assertEqual(first.artifacts[0].status, MaterializationStatus.SIZE_LIMIT_EXCEEDED)
        self.assertNotIn("relation_label", first.to_dict())
        self.assertNotIn("aggregate_status", first.to_dict())
        output = Path(temporary.name) / "candidate bundle.json"
        first.write_json(output)
        self.assertEqual(CandidateEvidenceBundle.read_json(output).to_json(), first.to_json())

    def test_corrupt_fingerprint_and_manifest_references_are_rejected(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        (repository / "file.txt").write_text("content\n", encoding="utf-8")
        commit_sha = _commit(repository, "trace content", "2026-01-02T00:00:00+00:00")
        bundle = self._build(repository, adr, selected_commit_shas=[commit_sha])
        corrupted = json.loads(bundle.to_json())
        corrupted["artifacts"][0]["content_fingerprint"] = "0" * 64
        with self.assertRaises(ValidationError):
            CandidateEvidenceBundle.from_dict(corrupted)
        broken = json.loads(bundle.to_json())
        broken["candidates"][0]["evidence_ids"] = ["missing-evidence"]
        with self.assertRaises(ValidationError):
            CandidateEvidenceBundle.from_dict(broken)
        mismatched_snapshot = json.loads(bundle.to_json())
        mismatched_snapshot["artifacts"][0]["snapshot_sha"] = "f" * 40
        with self.assertRaises(ValidationError):
            CandidateEvidenceBundle.from_dict(mismatched_snapshot)
        mismatched_commit = json.loads(bundle.to_json())
        mismatched_commit["artifacts"][0]["commit_sha"] = "e" * 40
        with self.assertRaises(ValidationError):
            CandidateEvidenceBundle.from_dict(mismatched_commit)
        unsupported = json.loads(bundle.to_json())
        unsupported["format_version"] = "future-v9"
        with self.assertRaises(ValidationError):
            CandidateEvidenceBundle.from_dict(unsupported)

    def test_post_cutoff_candidate_stays_excluded_and_output_protection_applies(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        late_sha = _commit(
            repository,
            "late change",
            "2026-01-01T00:00:00+00:00",
            allow_empty=True,
        )
        bundle = self._build(repository, adr)
        late = next(item for item in bundle.candidates if item.commit_sha == late_sha)
        self.assertNotEqual(late.temporal_eligibility.value, "ELIGIBLE")
        self.assertEqual(late.evidence_ids, ())
        with self.assertRaises(ValidationError):
            bundle.write_json(repository / "data" / "pilot" / "candidate.json")
        with self.assertRaises(ValidationError):
            bundle.write_json(repository / "M0_DECISION_RECORD.md")
