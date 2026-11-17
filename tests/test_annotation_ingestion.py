from datetime import datetime, timezone
import csv
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from driftwatch import (
    ANNOTATION_IMPORT_FORMAT_VERSION,
    CutoffBasis,
    ComparisonState,
    ValidationError,
    apply_adjudication_records,
    build_candidate_bundle_from_repository,
    import_annotation_submissions,
    prepare_annotation_workload,
)


UTC = timezone.utc
ANNOTATION_HEADERS = (
    "annotation_id", "annotation_unit_id", "case_id", "assumption_id",
    "evidence_id", "search_id", "evidence_bundle_id", "temporal_eligibility",
    "relevant_source_span", "relation_label", "rationale", "annotator_id",
    "guideline_version",
)
ADJUDICATION_HEADERS = (
    "adjudication_id", "annotation_unit_id", "annotation_unit_type",
    "adjudication_status", "independent_record_a_id", "independent_record_b_id",
    "adjudicator_id", "resolved_relation_label", "resolved_aggregate_status",
    "adjudication_rationale", "guideline_version",
)


def _git(repository: Path, *arguments: str, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(
        ["git", *arguments], cwd=repository, check=True, capture_output=True,
        text=True, env=env,
    )
    return result.stdout


def _commit(repository: Path, message: str, when: str) -> str:
    env = os.environ.copy()
    env.update({
        "GIT_AUTHOR_NAME": "Synthetic Test", "GIT_AUTHOR_EMAIL": "synthetic@example.invalid",
        "GIT_COMMITTER_NAME": "Synthetic Test", "GIT_COMMITTER_EMAIL": "synthetic@example.invalid",
        "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when,
    })
    _git(repository, "add", ".")
    _git(repository, "commit", "-m", message, env=env)
    return _git(repository, "rev-parse", "HEAD").strip()


class AnnotationIngestionTests(unittest.TestCase):
    def _workload(self):
        temporary = tempfile.TemporaryDirectory()
        repository = Path(temporary.name) / "annotation repository"
        repository.mkdir()
        _git(repository, "init", "-q")
        _git(repository, "config", "user.name", "Synthetic Test")
        _git(repository, "config", "user.email", "synthetic@example.invalid")
        adr = repository / "docs" / "decision.md"
        adr.parent.mkdir()
        adr.write_text(
            "## Assumptions\n\n"
            "- [availability] The service remains available.\n"
            "- [traceability] Changes remain traceable.\n",
            encoding="utf-8",
        )
        _commit(repository, "record ADR", "2026-01-01T00:00:00+00:00")
        (repository / "service.txt").write_text("available\n", encoding="utf-8")
        _commit(repository, "preserve availability", "2026-01-02T00:00:00+00:00")
        from driftwatch import build_candidate_bundle_from_repository
        bundle = build_candidate_bundle_from_repository(
            repository, adr, cutoff_time=datetime(2026, 1, 1, 12, tzinfo=UTC),
            cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
        )
        return temporary, repository, prepare_annotation_workload(bundle)

    def _write_annotations(
        self,
        path: Path,
        workload,
        reviewer: str,
        labels: dict[str, str],
        task_ids: set[str] | None = None,
    ):
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=ANNOTATION_HEADERS)
            writer.writeheader()
            for task in workload.tasks:
                if task_ids is not None and task.task_id not in task_ids:
                    continue
                writer.writerow({
                    "annotation_id": f"{reviewer}-{task.task_id[-12:]}",
                    "annotation_unit_id": task.task_id,
                    "case_id": f"case-{task.assumption_id}",
                    "assumption_id": task.assumption_id,
                    "evidence_id": task.evidence_id,
                    "search_id": workload.search_id,
                    "evidence_bundle_id": workload.bundle_id,
                    "temporal_eligibility": "ELIGIBLE",
                    "relevant_source_span": "@@ synthetic",
                    "relation_label": labels.get(task.task_id, "IRRELEVANT"),
                    "rationale": f"synthetic review by {reviewer}",
                    "annotator_id": reviewer,
                    "guideline_version": "draft-v0.1",
                })

    def test_imports_independent_files_and_compares_agreement(self) -> None:
        temporary, repository, workload = self._workload()
        self.addCleanup(temporary.cleanup)
        first_path = Path(temporary.name) / "reviewer-a.csv"
        second_path = Path(temporary.name) / "reviewer-b.csv"
        labels = {task.task_id: "SUPPORTS" for task in workload.tasks}
        self._write_annotations(first_path, workload, "reviewer-a", labels)
        self._write_annotations(second_path, workload, "reviewer-b", labels)
        result = import_annotation_submissions(workload, [first_path, second_path])
        self.assertEqual(result.format_version, ANNOTATION_IMPORT_FORMAT_VERSION)
        self.assertEqual(len(result.annotations), 4)
        self.assertTrue(all(item.state is ComparisonState.AGREED for item in result.comparisons))
        self.assertEqual(result.adjudication_queue, ())
        self.assertEqual(len(result.imported_files), 2)
        self.assertEqual(
            result.imported_files[0].content_fingerprint,
            hashlib.sha256(first_path.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            import_annotation_submissions(workload, [first_path, second_path]).to_json(),
            result.to_json(),
        )

    def test_disagreement_missing_and_duplicate_reviews_are_not_resolved(self) -> None:
        temporary, repository, workload = self._workload()
        self.addCleanup(temporary.cleanup)
        first_path = Path(temporary.name) / "reviewer-a.csv"
        second_path = Path(temporary.name) / "reviewer-b.csv"
        self._write_annotations(first_path, workload, "reviewer-a", {})
        self._write_annotations(
            second_path, workload, "reviewer-b",
            {workload.tasks[0].task_id: "CONTRADICTS"},
            task_ids={workload.tasks[0].task_id},
        )
        result = import_annotation_submissions(workload, [first_path, second_path])
        self.assertIn(ComparisonState.DISAGREEMENT, {item.state for item in result.comparisons})
        self.assertIn(workload.tasks[1].task_id, result.adjudication_queue)
        duplicate_path = Path(temporary.name) / "duplicate.csv"
        self._write_annotations(duplicate_path, workload, "reviewer-a", {})
        with self.assertRaises(ValidationError):
            import_annotation_submissions(workload, [first_path, duplicate_path])

    def test_unknown_task_invalid_label_and_provenance_are_rejected(self) -> None:
        temporary, repository, workload = self._workload()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "invalid.csv"
        self._write_annotations(path, workload, "reviewer-a", {})
        text = path.read_text(encoding="utf-8")
        text = text.replace(workload.tasks[0].task_id, "unknown-task", 1)
        path.write_text(text, encoding="utf-8")
        with self.assertRaises(ValidationError):
            import_annotation_submissions(workload, [path])
        self._write_annotations(path, workload, "reviewer-a", {})
        text = path.read_text(encoding="utf-8").replace(",IRRELEVANT,", ",NOT_A_LABEL,", 1)
        path.write_text(text, encoding="utf-8")
        with self.assertRaises(Exception):
            import_annotation_submissions(workload, [path])

    def test_valid_adjudication_finalizes_only_explicitly_resolved_pair(self) -> None:
        temporary, repository, workload = self._workload()
        self.addCleanup(temporary.cleanup)
        first_path = Path(temporary.name) / "reviewer-a.csv"
        second_path = Path(temporary.name) / "reviewer-b.csv"
        self._write_annotations(first_path, workload, "reviewer-a", {})
        self._write_annotations(
            second_path, workload, "reviewer-b",
            {workload.tasks[0].task_id: "CONTRADICTS"},
        )
        result = import_annotation_submissions(workload, [first_path, second_path])
        first_id = result.comparisons[0].annotation_ids[0]
        second_id = result.comparisons[0].annotation_ids[1]
        adjudication_path = Path(temporary.name) / "adjudication.csv"
        with adjudication_path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=ADJUDICATION_HEADERS)
            writer.writeheader()
            writer.writerow({
                "adjudication_id": "adj-1",
                "annotation_unit_id": workload.tasks[0].task_id,
                "annotation_unit_type": "EVIDENCE_PAIR",
                "adjudication_status": "RESOLVED_BY_ADJUDICATION",
                "independent_record_a_id": first_id,
                "independent_record_b_id": second_id,
                "adjudicator_id": "adjudicator-synthetic",
                "resolved_relation_label": "INSUFFICIENT",
                "resolved_aggregate_status": "",
                "adjudication_rationale": "synthetic explicit resolution",
                "guideline_version": "draft-v0.1",
            })
        finalized = apply_adjudication_records(result, adjudication_path)
        self.assertEqual(len(finalized.finalized_relations), 1)
        self.assertEqual(finalized.finalized_relations[0].relation_label.value, "INSUFFICIENT")
        self.assertNotIn(workload.tasks[0].task_id, finalized.adjudication_queue)

    def test_invalid_adjudication_and_serialized_result_rejected(self) -> None:
        temporary, repository, workload = self._workload()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "reviewer.csv"
        self._write_annotations(path, workload, "reviewer-a", {})
        result = import_annotation_submissions(workload, [path])
        self.assertEqual(result.to_json(), type(result).from_json(result.to_json()).to_json())
        adjudication = Path(temporary.name) / "invalid-adjudication.csv"
        with adjudication.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=ADJUDICATION_HEADERS)
            writer.writeheader()
            writer.writerow({
                "adjudication_id": "adj-invalid",
                "annotation_unit_id": workload.tasks[0].task_id,
                "annotation_unit_type": "EVIDENCE_PAIR",
                "adjudication_status": "RESOLVED_BY_ADJUDICATION",
                "independent_record_a_id": "",
                "independent_record_b_id": "",
                "adjudicator_id": "",
                "resolved_relation_label": "SUPPORTS",
                "resolved_aggregate_status": "",
                "adjudication_rationale": "",
                "guideline_version": "draft-v0.1",
            })
        with self.assertRaises(Exception):
            apply_adjudication_records(result, adjudication)
