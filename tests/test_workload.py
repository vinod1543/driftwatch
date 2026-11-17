from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from driftwatch import (
    ANNOTATION_WORKLOAD_FORMAT_VERSION,
    CutoffBasis,
    MaterializationStatus,
    ValidationError,
    AnnotationWorkload,
    build_candidate_bundle_from_repository,
    prepare_annotation_workload,
    prepare_annotation_workload_from_json,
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


class WorkloadTests(unittest.TestCase):
    def _repository(self) -> tuple[tempfile.TemporaryDirectory[str], Path, Path]:
        temporary = tempfile.TemporaryDirectory()
        repository = Path(temporary.name) / "workload repository"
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

    def test_public_pipeline_creates_one_task_per_assumption_evidence_pair(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        (repository / "service.txt").write_text("available\n", encoding="utf-8")
        commit_sha = _commit(repository, "preserve service availability", "2026-01-02T00:00:00+00:00")
        workload = prepare_annotation_workload(
            self._build(repository, adr, selected_commit_shas=[commit_sha])
        )
        self.assertEqual(workload.format_version, ANNOTATION_WORKLOAD_FORMAT_VERSION)
        self.assertEqual(len(workload.tasks), 2)
        self.assertEqual({task.assumption_id for task in workload.tasks}, {"availability", "traceability"})
        self.assertEqual({task.commit_sha for task in workload.tasks}, {commit_sha})
        self.assertTrue(all(task.patch_content for task in workload.tasks))
        self.assertTrue(all(task.event_time > task.cutoff_time for task in workload.tasks))
        self.assertFalse(any(
            key in workload.to_dict()
            for key in ("relation_label", "aggregate_status", "annotator_id")
        ))

    def test_workload_serialization_is_stable_and_round_trips(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        (repository / "service.txt").write_text("available\n", encoding="utf-8")
        _commit(repository, "preserve service availability", "2026-01-02T00:00:00+00:00")
        first = prepare_annotation_workload(self._build(repository, adr))
        second = prepare_annotation_workload(self._build(repository, adr))
        self.assertEqual(first.to_json(), second.to_json())
        self.assertEqual(AnnotationWorkload.from_json(first.to_json()).to_dict(), first.to_dict())
        output = Path(temporary.name) / "annotation workload.json"
        first.write_json(output)
        self.assertEqual(AnnotationWorkload.read_json(output).to_json(), first.to_json())

    def test_exclusions_preserve_cutoff_and_materialization_reasons(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        (repository / "binary.bin").write_bytes(b"\x00\x01\xff")
        (repository / "large.txt").write_text("x\n" * 50, encoding="utf-8")
        _commit(repository, "binary and large changes", "2026-01-02T00:00:00+00:00")
        _commit(repository, "empty before cutoff", "2026-01-01T00:00:00+00:00", allow_empty=True)
        workload = prepare_annotation_workload(self._build(repository, adr, max_patch_bytes=10))
        statuses = {item.materialization_status for item in workload.exclusions}
        self.assertIn(MaterializationStatus.SIZE_LIMIT_EXCEEDED, statuses)
        self.assertTrue(any("not materialized" in item.reason or "exceeds limit" in item.reason for item in workload.exclusions))
        self.assertTrue(any(item.temporal_eligibility.value == "INELIGIBLE" for item in workload.exclusions))
        self.assertEqual(workload.tasks, ())
        binary_workload = prepare_annotation_workload(self._build(repository, adr))
        self.assertTrue(any(
            item.materialization_status is MaterializationStatus.BINARY_UNAVAILABLE
            for item in binary_workload.exclusions
        ))

    def test_corrupt_workload_and_protected_output_are_rejected(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        (repository / "service.txt").write_text("available\n", encoding="utf-8")
        _commit(repository, "preserve service availability", "2026-01-02T00:00:00+00:00")
        workload = prepare_annotation_workload(self._build(repository, adr))
        corrupted = json.loads(workload.to_json())
        corrupted["tasks"][0]["content_fingerprint"] = "0" * 64
        with self.assertRaises(ValidationError):
            AnnotationWorkload.from_dict(corrupted)
        duplicate = json.loads(workload.to_json())
        duplicate["tasks"].append(duplicate["tasks"][0])
        with self.assertRaises(ValidationError):
            AnnotationWorkload.from_dict(duplicate)
        with self.assertRaises(ValidationError):
            workload.write_json(repository / "data" / "pilot" / "workload.json")
        with self.assertRaises(ValidationError):
            workload.write_json(repository / "M0_DECISION_RECORD.md")
