from datetime import datetime, timezone
import csv
from pathlib import Path
import os
import subprocess
import tempfile
import unittest

from driftwatch import (
    Assumption,
    AssumptionAtomicity,
    AssumptionCheckability,
    AssumptionClassification,
    CutoffBasis,
    RetrievalOutcome,
    SearchOutcome,
    SourceType,
    assess_finalized_relations,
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
        "GIT_AUTHOR_NAME": "Synthetic Test",
        "GIT_AUTHOR_EMAIL": "synthetic@example.invalid",
        "GIT_COMMITTER_NAME": "Synthetic Test",
        "GIT_COMMITTER_EMAIL": "synthetic@example.invalid",
        "GIT_AUTHOR_DATE": when,
        "GIT_COMMITTER_DATE": when,
    })
    _git(repository, "add", ".")
    _git(repository, "commit", "-m", message, env=env)
    return _git(repository, "rev-parse", "HEAD").strip()


class FinalizedAssessmentTests(unittest.TestCase):
    def _pipeline(self):
        temporary = tempfile.TemporaryDirectory()
        repository = Path(temporary.name) / "synthetic repository"
        repository.mkdir()
        _git(repository, "init", "-q")
        _git(repository, "config", "user.name", "Synthetic Test")
        _git(repository, "config", "user.email", "synthetic@example.invalid")
        adr = repository / "docs" / "decision.md"
        adr.parent.mkdir()
        adr.write_text(
            "## Assumptions\n\n"
            "- [availability] The service remains available.\n",
            encoding="utf-8",
        )
        _commit(repository, "record ADR", "2026-01-01T00:00:00+00:00")
        (repository / "service.txt").write_text("available\n", encoding="utf-8")
        _commit(repository, "preserve availability", "2026-01-02T00:00:00+00:00")
        candidate_bundle = build_candidate_bundle_from_repository(
            repository,
            adr,
            cutoff_time=datetime(2026, 1, 1, 12, tzinfo=UTC),
            cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
        )
        workload = prepare_annotation_workload(candidate_bundle)
        assumption = Assumption(
            case_id="case-availability",
            repository_id="synthetic-repository",
            adr_id="decision",
            assumption_id="availability",
            original_adr_span="- [availability] The service remains available.",
            normalized_assumption="The service remains available.",
            explicit_or_inferred=AssumptionClassification.EXPLICIT,
            atomicity=AssumptionAtomicity.ATOMIC,
            checkability=AssumptionCheckability.CHECKABLE,
            reviewer_id="screening-reviewer",
            guideline_version="draft-v0.1",
        )
        search = SearchOutcome(
            search_id=candidate_bundle.search_id,
            case_id=assumption.case_id,
            assumption_id=assumption.assumption_id,
            evidence_bundle_id=candidate_bundle.bundle_id,
            cutoff_time=candidate_bundle.cutoff_time,
            cutoff_basis=candidate_bundle.cutoff_basis,
            snapshot_sha=candidate_bundle.snapshot_sha,
            artifact_classes=(SourceType.COMMIT,),
            search_query_or_path="synthetic Git history",
            tool_version="synthetic-test-v1",
            search_started_utc=datetime(2026, 1, 2, tzinfo=UTC),
            search_completed_utc=datetime(2026, 1, 2, 0, 0, 1, tzinfo=UTC),
            retrieval_outcome=RetrievalOutcome.COMPLETED_WITH_RESULTS,
            returned_count=1,
        )
        return temporary, candidate_bundle, workload, assumption, search

    def _write_annotations(self, path: Path, workload, reviewer: str, label: str):
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=ANNOTATION_HEADERS)
            writer.writeheader()
            for task in workload.tasks:
                writer.writerow({
                    "annotation_id": f"{reviewer}-{task.task_id[-12:]}",
                    "annotation_unit_id": task.task_id,
                    "case_id": "case-availability",
                    "assumption_id": task.assumption_id,
                    "evidence_id": task.evidence_id,
                    "search_id": workload.search_id,
                    "evidence_bundle_id": workload.bundle_id,
                    "temporal_eligibility": "ELIGIBLE",
                    "relevant_source_span": "@@ synthetic",
                    "relation_label": label,
                    "rationale": f"{reviewer} rationale",
                    "annotator_id": reviewer,
                    "guideline_version": "draft-v0.1",
                })

    def _finalized(self, temporary, workload, label):
        first = Path(temporary.name) / "reviewer-a.csv"
        second = Path(temporary.name) / "reviewer-b.csv"
        self._write_annotations(first, workload, "reviewer-a", label)
        self._write_annotations(second, workload, "reviewer-b", label)
        imported = import_annotation_submissions(workload, [first, second])
        comparison = imported.comparisons[0]
        adjudication = Path(temporary.name) / "adjudication.csv"
        with adjudication.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=ADJUDICATION_HEADERS)
            writer.writeheader()
            writer.writerow({
                "adjudication_id": "agreement-1",
                "annotation_unit_id": comparison.task_id,
                "annotation_unit_type": "EVIDENCE_PAIR",
                "adjudication_status": "AGREED",
                "independent_record_a_id": comparison.annotation_ids[0],
                "independent_record_b_id": comparison.annotation_ids[1],
                "adjudicator_id": "",
                "resolved_relation_label": label,
                "resolved_aggregate_status": "",
                "adjudication_rationale": "",
                "guideline_version": "draft-v0.1",
            })
        return apply_adjudication_records(imported, adjudication)

    def test_supporting_finalized_relation_enters_conservative_assessment(self):
        temporary, candidate_bundle, workload, assumption, search = self._pipeline()
        self.addCleanup(temporary.cleanup)
        imported = self._finalized(temporary, workload, "SUPPORTS")
        result = assess_finalized_relations(
            imported, workload, candidate_bundle, assumption, search
        )
        self.assertEqual(result.aggregate_status.value, "SUPPORTED")
        self.assertEqual(result.aggregation_rule_version, "conservative-unanimous-v1")
        self.assertEqual(len(result.original_annotations), 2)
        self.assertEqual(result.resolution_statuses, ("AGREED",))
        self.assertEqual(result.adjudication_ids, ("agreement-1",))
        self.assertEqual(result.to_json(), assess_finalized_relations(
            imported, workload, candidate_bundle, assumption, search
        ).to_json())

    def test_missing_finalization_cannot_enter_assessment(self):
        temporary, candidate_bundle, workload, assumption, search = self._pipeline()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "reviewer.csv"
        self._write_annotations(path, workload, "reviewer-a", "SUPPORTS")
        imported = import_annotation_submissions(workload, [path])
        with self.assertRaises(ValueError):
            assess_finalized_relations(
                imported, workload, candidate_bundle, assumption, search
            )

