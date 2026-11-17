import json
import csv
import os
import tempfile
import unittest
from unittest.mock import patch
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from driftwatch import (
    AGGREGATION_RULE_VERSION,
    AggregateStatus,
    Assumption,
    AssumptionAtomicity,
    AssumptionCheckability,
    AssumptionClassification,
    CutoffBasis,
    EvidenceArtifact,
    EvidenceBundle,
    EvidenceRelation,
    EvidenceRelationLabel,
    RetrievalOutcome,
    SearchOutcome,
    SourceType,
    TemporalBasis,
    TemporalEligibility,
    ValidationError,
    CsvContractError,
    TEMPLATE_CONTRACTS,
    evidence_relation_from_row,
    evidence_relation_to_row,
    aggregate_status,
    assess_csv_files,
    assess_csv_rows,
    search_outcome_from_row,
    search_outcome_to_row,
    validate_referential_integrity,
    validate_header,
    validate_row,
)


UTC = timezone.utc
SNAPSHOT = "a" * 40


def timestamp(hour: int) -> datetime:
    return datetime(2026, 1, 1, hour, tzinfo=UTC)


def assumption() -> Assumption:
    return Assumption(
        case_id="case-test-001",
        repository_id="repo-test-001",
        adr_id="adr-test-001",
        assumption_id="assumption-test-001",
        original_adr_span="TEST FIXTURE: original assumption span",
        normalized_assumption="TEST FIXTURE: service remains available",
        explicit_or_inferred=AssumptionClassification.EXPLICIT,
        atomicity=AssumptionAtomicity.ATOMIC,
        checkability=AssumptionCheckability.CHECKABLE,
        reviewer_id="reviewer-test",
        guideline_version="test-guidelines-1",
        source_provenance="TEST FIXTURE: ADR locator",
    )


def evidence() -> EvidenceArtifact:
    return EvidenceArtifact(
        evidence_id="evidence-test-001",
        search_id="search-test-001",
        source_type=SourceType.COMMIT,
        source_id="commit-test-001",
        url_or_path="TEST FIXTURE: commits/commit-test-001",
        revision_sha="b" * 40,
        created_time=timestamp(2),
        updated_time=None,
        event_time=timestamp(4),
        author_time=timestamp(1),
        committer_time=timestamp(4),
        merged_time=None,
        retrieved_time=timestamp(3),
        relevant_span="TEST FIXTURE: relevant span",
        temporal_basis=TemporalBasis.COMMITTER_TIME,
    )


def search(outcome: RetrievalOutcome, count: int | None) -> SearchOutcome:
    return SearchOutcome(
        search_id="search-test-001",
        case_id="case-test-001",
        assumption_id="assumption-test-001",
        evidence_bundle_id="bundle-test-001",
        cutoff_time=timestamp(0),
        cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
        snapshot_sha=SNAPSHOT,
        artifact_classes=(SourceType.COMMIT, SourceType.DOCUMENTATION),
        search_query_or_path="TEST FIXTURE: declared query",
        tool_version="TEST FIXTURE: tool-1",
        search_started_utc=timestamp(4),
        search_completed_utc=timestamp(5),
        retrieval_outcome=outcome,
        returned_count=count,
    )


def status_bundle(
    label: EvidenceRelationLabel,
    outcome: RetrievalOutcome = RetrievalOutcome.COMPLETED_WITH_RESULTS,
    eligibility: TemporalEligibility = TemporalEligibility.ELIGIBLE,
) -> EvidenceBundle:
    record = assumption()
    artifact = evidence()
    relation = EvidenceRelation(
        annotation_id="annotation-test-status",
        annotation_unit_id="unit-test-status",
        case_id=record.case_id,
        assumption_id=record.assumption_id,
        evidence_id=artifact.evidence_id,
        search_id=artifact.search_id,
        evidence_bundle_id="bundle-test-status",
        temporal_eligibility=eligibility,
        relation_label=label,
        rationale="TEST FIXTURE: status relation",
        annotator_id="annotator-test",
        guideline_version="test-guidelines-1",
    )
    count = 1 if outcome is RetrievalOutcome.COMPLETED_WITH_RESULTS else 0
    return EvidenceBundle(
        evidence_bundle_id="bundle-test-status",
        assumption=record,
        evidence=(artifact,),
        relations=(relation,),
        search_outcomes=(replace(
            search(outcome, count),
            evidence_bundle_id="bundle-test-status",
            cutoff_time=timestamp(3),
        ),),
        cutoff_time=timestamp(3),
        cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
        snapshot_sha=SNAPSHOT,
        rationale="TEST FIXTURE: status bundle",
        provenance="TEST FIXTURE: bundle provenance",
    )


def assumption_row() -> dict[str, str]:
    return {
        "case_id": "case-test-001",
        "repository_id": "repo-test-001",
        "adr_id": "adr-test-001",
        "assumption_id": "assumption-test-001",
        "original_adr_span": "TEST FIXTURE: original assumption span",
        "normalized_assumption": "TEST FIXTURE: service remains available",
        "explicit_or_inferred": "EXPLICIT",
        "atomicity": "ATOMIC",
        "checkability": "CHECKABLE",
        "observable_implication": "",
        "plausible_evidence_source": "",
        "screening_reason": "",
        "reviewer_id": "reviewer-test",
        "guideline_version": "test-guidelines-1",
    }


def provenance_row(artifact: EvidenceArtifact) -> dict[str, str]:
    return {
        "evidence_id": artifact.evidence_id,
        "search_id": artifact.search_id,
        "source_type": artifact.source_type.value,
        "source_id": artifact.source_id or "",
        "url_or_path": artifact.url_or_path,
        "revision_sha": artifact.revision_sha or "",
        "created_time": artifact.created_time.isoformat().replace("+00:00", "Z")
        if artifact.created_time else "",
        "updated_time": artifact.updated_time.isoformat().replace("+00:00", "Z")
        if artifact.updated_time else "",
        "event_time": artifact.event_time.isoformat().replace("+00:00", "Z")
        if artifact.event_time else "",
        "author_time": artifact.author_time.isoformat().replace("+00:00", "Z")
        if artifact.author_time else "",
        "committer_time": artifact.committer_time.isoformat().replace("+00:00", "Z")
        if artifact.committer_time else "",
        "merged_time": artifact.merged_time.isoformat().replace("+00:00", "Z")
        if artifact.merged_time else "",
        "retrieved_time": artifact.retrieved_time.isoformat().replace("+00:00", "Z")
        if artifact.retrieved_time else "",
        "relevant_span": artifact.relevant_span or "",
        "temporal_basis": artifact.temporal_basis.value,
        "version_uncertainty": artifact.version_uncertainty or "",
    }


class DomainContractTests(unittest.TestCase):
    def test_approved_template_headers_match_saved_files(self) -> None:
        template_dir = Path(__file__).parents[1] / "data" / "pilot" / "templates"
        for name, contract in TEMPLATE_CONTRACTS.items():
            with self.subTest(template=name):
                with (template_dir / name).open(newline="", encoding="utf-8") as stream:
                    header = next(csv.reader(stream))
                validate_header(name, header)
                self.assertEqual(tuple(header), contract.headers)

    def test_template_header_validation_rejects_drift(self) -> None:
        name = "assumption_assessment_template.csv"
        header = list(TEMPLATE_CONTRACTS[name].headers)
        with self.assertRaises(CsvContractError):
            validate_header(name, header[:-1])
        with self.assertRaises(CsvContractError):
            validate_header(name, header + ["unexpected"])
        with self.assertRaises(CsvContractError):
            validate_header(name, [header[1], header[0], *header[2:]])
        with self.assertRaises(CsvContractError):
            validate_header(name, [*header[:-1], header[-2]])

    def test_template_row_validation_only_enforces_documented_controls(self) -> None:
        name = "assumption_assessment_template.csv"
        row = {
            field: ("TEST FIXTURE: value" if field != "aggregate_status" else "UNCERTAIN")
            for field in TEMPLATE_CONTRACTS[name].headers
        }
        row["uncertainty_note"] = ""
        validate_row(name, row)
        row["aggregate_status"] = "NOT_A_STATUS"
        with self.assertRaises(CsvContractError):
            validate_row(name, row)
        row["aggregate_status"] = "UNCERTAIN"
        row["rationale"] = ""
        with self.assertRaises(CsvContractError):
            validate_row(name, row)

    def test_new_template_contracts_validate_documented_fields(self) -> None:
        repository = {
            field: "TEST FIXTURE: value"
            for field in TEMPLATE_CONTRACTS["repository_frame_template.csv"].headers
        }
        repository.update(
            {
                "discovery_source": "GITHUB_SEARCH",
                "discovery_date": "2026-10-18",
                "eligibility": "PENDING_REVIEW",
                "license_or_terms_review_status": "NOT_REVIEWED",
            }
        )
        validate_row("repository_frame_template.csv", repository)

        sampling = {
            field: "TEST FIXTURE: value"
            for field in TEMPLATE_CONTRACTS["adr_sampling_template.csv"].headers
        }
        sampling.update(
            {
                "decision_time_basis": "ADR_RECORD_TIME_PROXY",
                "proxy_relative": "TRUE",
                "selected_for_screening": "FALSE",
                "selection_method": "NOT_SELECTED",
                "first_introducing_commit_time": "2026-10-18T00:00:00Z",
                "decision_adoption_time": "",
                "selection_seed": "",
                "exclusion_reason": "",
            }
        )
        validate_row("adr_sampling_template.csv", sampling)

        adjudication = {
            field: ""
            for field in TEMPLATE_CONTRACTS["adjudication_template.csv"].headers
        }
        adjudication.update(
            {
                "adjudication_id": "TEST FIXTURE: adjudication",
                "annotation_unit_id": "TEST FIXTURE: unit",
                "annotation_unit_type": "EVIDENCE_PAIR",
                "adjudication_status": "UNRESOLVED",
                "independent_record_a_id": "TEST FIXTURE: annotation-a",
                "independent_record_b_id": "TEST FIXTURE: annotation-b",
                "adjudication_rationale": "TEST FIXTURE: unresolved rationale",
                "guideline_version": "TEST FIXTURE: v1",
            }
        )
        validate_row("adjudication_template.csv", adjudication)

        funnel = {
            field: "TEST FIXTURE: value"
            for field in TEMPLATE_CONTRACTS["pilot_funnel_template.csv"].headers
        }
        funnel.update(
            {
                "stage": "CHECKABLE_ASSUMPTIONS",
                "numerator": "2",
                "denominator": "4",
                "rate": "0.5",
                "repository_count": "2",
                "assumption_category": "EXPLICIT",
            }
        )
        validate_row("pilot_funnel_template.csv", funnel)

        invalid_cases = (
            ("repository_frame_template.csv", repository, "discovery_date", "not-a-date"),
            (
                "adr_sampling_template.csv",
                sampling,
                "first_introducing_commit_time",
                "2026-10-18T00:00:00",
            ),
            ("adjudication_template.csv", adjudication, "annotation_unit_type", "NOT_A_UNIT"),
            ("pilot_funnel_template.csv", funnel, "numerator", "-1"),
            ("pilot_funnel_template.csv", funnel, "rate", "1.1"),
        )
        for template_name, row, field, value in invalid_cases:
            with self.subTest(field=field):
                invalid = dict(row)
                invalid[field] = value
                with self.assertRaises(CsvContractError):
                    validate_row(template_name, invalid)

    def test_documented_csv_semantics_are_enforced(self) -> None:
        sampling = {
            field: "TEST FIXTURE: value"
            for field in TEMPLATE_CONTRACTS["adr_sampling_template.csv"].headers
        }
        sampling.update(
            {
                "decision_time_basis": "ADR_RECORD_TIME_PROXY",
                "proxy_relative": "TRUE",
                "selected_for_screening": "FALSE",
                "selection_method": "NOT_SELECTED",
                "first_introducing_commit_time": "2026-10-18T00:00:00Z",
                "decision_adoption_time": "",
            }
        )
        validate_row("adr_sampling_template.csv", sampling)
        for basis, proxy in (
            ("EVIDENCED_ADOPTION_TIME", "TRUE"),
            ("ADR_RECORD_TIME_PROXY", "FALSE"),
        ):
            invalid = dict(sampling)
            invalid["decision_time_basis"] = basis
            invalid["proxy_relative"] = proxy
            if basis == "EVIDENCED_ADOPTION_TIME":
                invalid["decision_adoption_time_evidence"] = "TEST FIXTURE: locator"
            with self.assertRaises(CsvContractError):
                validate_row("adr_sampling_template.csv", invalid)

        adjudication = {
            field: ""
            for field in TEMPLATE_CONTRACTS["adjudication_template.csv"].headers
        }
        adjudication.update(
            {
                "adjudication_id": "TEST FIXTURE: adjudication",
                "annotation_unit_id": "TEST FIXTURE: unit",
                "annotation_unit_type": "EVIDENCE_PAIR",
                "adjudication_status": "AGREED",
                "independent_record_a_id": "TEST FIXTURE: a",
                "independent_record_b_id": "TEST FIXTURE: b",
                "resolved_relation_label": "SUPPORTS",
                "guideline_version": "TEST FIXTURE: v1",
            }
        )
        validate_row("adjudication_template.csv", adjudication)
        for field in ("independent_record_a_id", "independent_record_b_id", "resolved_relation_label"):
            invalid = dict(adjudication)
            invalid[field] = ""
            with self.assertRaises(CsvContractError):
                validate_row("adjudication_template.csv", invalid)

        funnel = {
            field: "TEST FIXTURE: value"
            for field in TEMPLATE_CONTRACTS["pilot_funnel_template.csv"].headers
        }
        funnel.update(
            {
                "stage": "CHECKABLE_ASSUMPTIONS",
                "numerator": "2",
                "denominator": "4",
                "rate": "0.5",
                "repository_count": "2",
                "assumption_category": "EXPLICIT",
            }
        )
        validate_row("pilot_funnel_template.csv", funnel)
        for change in (
            {"numerator": "5"},
            {"rate": ""},
        ):
            invalid = dict(funnel)
            invalid.update(change)
            with self.assertRaises(CsvContractError):
                validate_row("pilot_funnel_template.csv", invalid)
        for rate in ("0.5", "0.333333", "0.666667"):
            repeating = dict(funnel)
            repeating.update(
                {
                    "numerator": "1" if rate == "0.333333" else "2" if rate == "0.666667" else "2",
                    "denominator": "3" if rate != "0.5" else "4",
                    "rate": rate,
                }
            )
            validate_row("pilot_funnel_template.csv", repeating)
        zero = dict(funnel)
        zero.update({"numerator": "0", "denominator": "0", "rate": ""})
        validate_row("pilot_funnel_template.csv", zero)

    def test_offline_workflow_connects_validation_integrity_and_assessment(self) -> None:
        record = assumption()
        artifact = evidence()
        search_record = replace(
            search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 1),
            evidence_bundle_id="bundle-test-workflow",
            cutoff_time=timestamp(3),
        )

        def relation_row(label: EvidenceRelationLabel, annotation_id: str) -> dict[str, str]:
            relation = EvidenceRelation(
                annotation_id=annotation_id,
                annotation_unit_id="unit-test-workflow",
                case_id=record.case_id,
                assumption_id=record.assumption_id,
                evidence_id=artifact.evidence_id,
                search_id=artifact.search_id,
                evidence_bundle_id="bundle-test-workflow",
                temporal_eligibility=TemporalEligibility.ELIGIBLE,
                relation_label=label,
                rationale="TEST FIXTURE: workflow relation",
                annotator_id="annotator-test",
                guideline_version="test-guidelines-1",
            )
            return evidence_relation_to_row(relation)

        search_rows = [search_outcome_to_row(search_record)]
        artifact_rows = [provenance_row(artifact)]
        original_inputs = (
            dict(assumption_row()),
            [dict(search_rows[0])],
            [dict(artifact_rows[0])],
        )
        support = assess_csv_rows(
            assumption_row(),
            search_rows,
            artifact_rows,
            [relation_row(EvidenceRelationLabel.SUPPORTS, "annotation-workflow-support")],
            rationale="TEST FIXTURE: workflow rationale",
            provenance="TEST FIXTURE: workflow provenance",
        )
        self.assertEqual(support.aggregate_status, AggregateStatus.SUPPORTED)
        self.assertEqual(support.assumption_id, record.assumption_id)
        self.assertEqual(support.aggregation_rule_version, AGGREGATION_RULE_VERSION)
        self.assertEqual(support.cutoff_basis, CutoffBasis.ADR_RECORD_TIME_PROXY)
        self.assertEqual(support.search_ids, (search_record.search_id,))
        self.assertEqual(support.evidence_ids, (artifact.evidence_id,))
        self.assertEqual(assumption_row(), original_inputs[0])
        self.assertEqual(search_rows, original_inputs[1])
        self.assertEqual(artifact_rows, original_inputs[2])

        contradiction = assess_csv_rows(
            assumption_row(),
            search_rows,
            artifact_rows,
            [relation_row(EvidenceRelationLabel.CONTRADICTS, "annotation-workflow-contradiction")],
            rationale="TEST FIXTURE: workflow rationale",
            provenance="TEST FIXTURE: workflow provenance",
        )
        self.assertEqual(contradiction.aggregate_status, AggregateStatus.CONTRADICTED)

        failed_search = search_outcome_to_row(
            replace(
                search_record,
                retrieval_outcome=RetrievalOutcome.RETRIEVAL_FAILED,
                returned_count=None,
            )
        )
        inconclusive = assess_csv_rows(
            assumption_row(),
            [failed_search],
            artifact_rows,
            [relation_row(EvidenceRelationLabel.SUPPORTS, "annotation-workflow-failed")],
            rationale="TEST FIXTURE: workflow rationale",
            provenance="TEST FIXTURE: workflow provenance",
        )
        self.assertEqual(inconclusive.aggregate_status, AggregateStatus.UNCERTAIN)

        late_artifact = replace(artifact, event_time=timestamp(4), committer_time=timestamp(4))
        late = assess_csv_rows(
            assumption_row(),
            search_rows,
            [provenance_row(late_artifact)],
            [relation_row(EvidenceRelationLabel.SUPPORTS, "annotation-workflow-late")],
            rationale="TEST FIXTURE: workflow rationale",
            provenance="TEST FIXTURE: workflow provenance",
        )
        self.assertEqual(late.aggregate_status, AggregateStatus.SUPPORTED)

        mixed_relation = relation_row(
            EvidenceRelationLabel.CONTRADICTS, "annotation-workflow-mixed"
        )
        mixed = assess_csv_rows(
            assumption_row(),
            search_rows,
            artifact_rows,
            [
                relation_row(EvidenceRelationLabel.SUPPORTS, "annotation-workflow-mixed-support"),
                mixed_relation,
            ],
            rationale="TEST FIXTURE: workflow rationale",
            provenance="TEST FIXTURE: workflow provenance",
        )
        self.assertEqual(mixed.aggregate_status, AggregateStatus.UNCERTAIN)

        with self.assertRaises(ValidationError):
            assess_csv_rows(
                assumption_row(),
                search_rows,
                [],
                [relation_row(EvidenceRelationLabel.SUPPORTS, "annotation-workflow-orphan")],
                rationale="TEST FIXTURE: workflow rationale",
                provenance="TEST FIXTURE: workflow provenance",
            )
        invalid_assumption = dict(assumption_row())
        invalid_assumption["checkability"] = "NOT_A_VALUE"
        with self.assertRaises(CsvContractError):
            assess_csv_rows(
                invalid_assumption,
                search_rows,
                artifact_rows,
                [relation_row(EvidenceRelationLabel.SUPPORTS, "annotation-workflow-invalid")],
                rationale="TEST FIXTURE: workflow rationale",
                provenance="TEST FIXTURE: workflow provenance",
            )

        empty = assess_csv_rows(
            assumption_row(),
            [],
            [],
            [],
            evidence_bundle_id="bundle-test-empty",
            snapshot_sha=SNAPSHOT,
            rationale="TEST FIXTURE: workflow rationale",
            provenance="TEST FIXTURE: workflow provenance",
        )
        self.assertEqual(empty.aggregate_status, AggregateStatus.UNCERTAIN)

    def test_file_workflow_reads_csvs_and_emits_deterministic_report(self) -> None:
        record = assumption()
        artifact = evidence()
        search_record = replace(
            search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 1),
            evidence_bundle_id="bundle-test-files",
            cutoff_time=timestamp(3),
        )
        relation = EvidenceRelation(
            annotation_id="annotation-test-files",
            annotation_unit_id="unit-test-files",
            case_id=record.case_id,
            assumption_id=record.assumption_id,
            evidence_id=artifact.evidence_id,
            search_id=artifact.search_id,
            evidence_bundle_id="bundle-test-files",
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.SUPPORTS,
            rationale="TEST FIXTURE: file workflow relation",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        rows = {
            "assumption": [assumption_row()],
            "search": [search_outcome_to_row(search_record)],
            "provenance": [provenance_row(artifact)],
            "relation": [evidence_relation_to_row(relation)],
        }
        templates = {
            "assumption": "assumption_screening_template.csv",
            "search": "evidence_search_outcome_template.csv",
            "provenance": "evidence_provenance_template.csv",
            "relation": "evidence_annotation_template.csv",
        }
        with tempfile.TemporaryDirectory() as directory:
            def write_csv(
                filename: str, template_name: str, records: list[dict[str, str]]
            ) -> Path:
                path = Path(directory) / filename
                with path.open("w", newline="", encoding="utf-8") as stream:
                    writer = csv.DictWriter(
                        stream, fieldnames=TEMPLATE_CONTRACTS[template_name].headers
                    )
                    writer.writeheader()
                    writer.writerows(records)
                return path

            paths: dict[str, Path] = {}
            for key, records in rows.items():
                paths[key] = write_csv(f"{key}.csv", templates[key], records)
            output = Path(directory) / "report.json"
            before = {path: path.read_bytes() for path in paths.values()}
            report = assess_csv_files(
                paths["assumption"],
                paths["search"],
                paths["provenance"],
                paths["relation"],
                rationale="TEST FIXTURE: file rationale",
                provenance="TEST FIXTURE: file provenance",
                output_path=output,
            )
            parsed = json.loads(report)
            self.assertEqual(parsed["aggregate_status"], "SUPPORTED")
            self.assertEqual(parsed["assumption_id"], record.assumption_id)
            self.assertEqual(parsed["evidence_bundle_id"], "bundle-test-files")
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), parsed)
            self.assertEqual(
                before, {path: path.read_bytes() for path in paths.values()}
            )

            contradiction_relation = EvidenceRelation(
                **{
                    **relation.__dict__,
                    "annotation_id": "annotation-test-files-contradiction",
                    "relation_label": EvidenceRelationLabel.CONTRADICTS,
                }
            )
            contradiction_path = write_csv(
                "relations-contradiction.csv",
                templates["relation"],
                [evidence_relation_to_row(contradiction_relation)],
            )
            contradiction_report = json.loads(
                assess_csv_files(
                    paths["assumption"],
                    paths["search"],
                    paths["provenance"],
                    contradiction_path,
                    rationale="TEST FIXTURE: file rationale",
                    provenance="TEST FIXTURE: file provenance",
                )
            )
            self.assertEqual(
                contradiction_report["aggregate_status"], "CONTRADICTED"
            )

            reversed_search = write_csv(
                "search-reversed.csv",
                templates["search"],
                list(reversed(rows["search"])),
            )
            reordered = assess_csv_files(
                paths["assumption"],
                reversed_search,
                paths["provenance"],
                paths["relation"],
                rationale="TEST FIXTURE: file rationale",
                provenance="TEST FIXTURE: file provenance",
            )
            self.assertEqual(json.loads(reordered), parsed)

            invalid_header = Path(directory) / "invalid.csv"
            invalid_header.write_text("wrong,header\nvalue,value\n", encoding="utf-8")
            with self.assertRaises(CsvContractError):
                assess_csv_files(
                    invalid_header,
                    paths["search"],
                    paths["provenance"],
                    paths["relation"],
                    rationale="TEST FIXTURE: file rationale",
                    provenance="TEST FIXTURE: file provenance",
                )

    def test_file_workflow_protects_output_paths_and_writes_atomically(self) -> None:
        record = assumption()
        artifact = evidence()
        search_record = replace(
            search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 1),
            evidence_bundle_id="bundle-test-safety",
            cutoff_time=timestamp(3),
        )
        relation = EvidenceRelation(
            annotation_id="annotation-test-safety",
            annotation_unit_id="unit-test-safety",
            case_id=record.case_id,
            assumption_id=record.assumption_id,
            evidence_id=artifact.evidence_id,
            search_id=artifact.search_id,
            evidence_bundle_id="bundle-test-safety",
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.SUPPORTS,
            rationale="TEST FIXTURE: safety relation",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        templates = {
            "assumption": "assumption_screening_template.csv",
            "search": "evidence_search_outcome_template.csv",
            "provenance": "evidence_provenance_template.csv",
            "relation": "evidence_annotation_template.csv",
        }
        rows = {
            "assumption": [assumption_row()],
            "search": [search_outcome_to_row(search_record)],
            "provenance": [provenance_row(artifact)],
            "relation": [evidence_relation_to_row(relation)],
        }
        with tempfile.TemporaryDirectory() as directory:
            def write_csv(
                key_or_filename: str,
                template_name: str | None = None,
                records: list[dict[str, str]] | None = None,
            ) -> Path:
                if template_name is None:
                    key = key_or_filename
                    filename = f"{key}.csv"
                    template_name = templates[key]
                    records = rows[key]
                else:
                    filename = key_or_filename
                path = Path(directory) / filename
                with path.open("w", newline="", encoding="utf-8") as stream:
                    writer = csv.DictWriter(
                        stream, fieldnames=TEMPLATE_CONTRACTS[template_name].headers
                    )
                    writer.writeheader()
                    writer.writerows(records or [])
                return path

            paths = {key: write_csv(key) for key in rows}
            kwargs = {
                "rationale": "TEST FIXTURE: safety rationale",
                "provenance": "TEST FIXTURE: safety provenance",
            }
            for unsafe in (
                paths["assumption"],
                Path(os.path.relpath(paths["assumption"], Path.cwd())),
                Path(__file__).parents[1] / "data" / "pilot",
                Path(__file__).parents[1]
                / "docs"
                / "planning"
                / "M0_DECISION_RECORD.md",
            ):
                with self.subTest(unsafe=unsafe), self.assertRaises(CsvContractError):
                    assess_csv_files(
                        paths["assumption"],
                        paths["search"],
                        paths["provenance"],
                        paths["relation"],
                        output_path=unsafe,
                        **kwargs,
                    )

            symlink = Path(directory) / "assumption-alias.csv"
            try:
                symlink.symlink_to(paths["assumption"])
            except (OSError, NotImplementedError):
                symlink = None
            if symlink is not None:
                with self.assertRaises(CsvContractError):
                    assess_csv_files(
                        paths["assumption"],
                        paths["search"],
                        paths["provenance"],
                        paths["relation"],
                        output_path=symlink,
                        **kwargs,
                    )

            output = Path(directory) / "ordinary-report.json"
            output.write_text("old report\n", encoding="utf-8")
            assess_csv_files(
                paths["assumption"],
                paths["search"],
                paths["provenance"],
                paths["relation"],
                output_path=output,
                **kwargs,
            )
            self.assertNotEqual(output.read_text(encoding="utf-8"), "old report\n")
            previous = output.read_bytes()
            with patch("driftwatch.workflow.os.replace", side_effect=OSError("simulated")):
                with self.assertRaises(CsvContractError):
                    assess_csv_files(
                        paths["assumption"],
                        paths["search"],
                        paths["provenance"],
                        paths["relation"],
                        output_path=output,
                        **kwargs,
                    )
            self.assertEqual(output.read_bytes(), previous)
            self.assertEqual(
                list(Path(directory).glob(f".{output.name}.*.tmp")), []
            )

            failed_search = write_csv(
                "search-failed.csv",
                templates["search"],
                [
                    search_outcome_to_row(
                        replace(
                            search_record,
                            retrieval_outcome=RetrievalOutcome.RETRIEVAL_FAILED,
                            returned_count=None,
                        )
                    )
                ],
            )
            uncertain = json.loads(
                assess_csv_files(
                    paths["assumption"],
                    failed_search,
                    paths["provenance"],
                    paths["relation"],
                    rationale="TEST FIXTURE: file rationale",
                    provenance="TEST FIXTURE: file provenance",
                )
            )
            self.assertEqual(uncertain["aggregate_status"], "UNCERTAIN")

            broken_provenance = write_csv(
                "provenance-empty.csv", templates["provenance"], []
            )
            with self.assertRaises(ValidationError):
                assess_csv_files(
                    paths["assumption"],
                    paths["search"],
                    broken_provenance,
                    paths["relation"],
                    rationale="TEST FIXTURE: file rationale",
                    provenance="TEST FIXTURE: file provenance",
                )

            late_artifact = replace(
                artifact, event_time=timestamp(4), committer_time=timestamp(4)
            )
            late_provenance = write_csv(
                "provenance-late.csv",
                templates["provenance"],
                [provenance_row(late_artifact)],
            )
            late = json.loads(
                assess_csv_files(
                    paths["assumption"],
                    paths["search"],
                    late_provenance,
                    paths["relation"],
                    rationale="TEST FIXTURE: file rationale",
                    provenance="TEST FIXTURE: file provenance",
                )
            )
            self.assertEqual(late["aggregate_status"], "SUPPORTED")

            mixed_relation = EvidenceRelation(
                **{
                    **relation.__dict__,
                    "annotation_id": "annotation-test-files-mixed",
                    "relation_label": EvidenceRelationLabel.CONTRADICTS,
                }
            )
            mixed_relations = write_csv(
                "relations-mixed.csv",
                templates["relation"],
                [rows["relation"][0], evidence_relation_to_row(mixed_relation)],
            )
            mixed = json.loads(
                assess_csv_files(
                    paths["assumption"],
                    paths["search"],
                    paths["provenance"],
                    mixed_relations,
                    rationale="TEST FIXTURE: file rationale",
                    provenance="TEST FIXTURE: file provenance",
                )
            )
            self.assertEqual(mixed["aggregate_status"], "UNCERTAIN")

            empty_search = write_csv("search-empty.csv", templates["search"], [])
            with self.assertRaises(ValidationError):
                assess_csv_files(
                    paths["assumption"],
                    empty_search,
                    write_csv("provenance-none.csv", templates["provenance"], []),
                    write_csv("relations-none.csv", templates["relation"], []),
                    rationale="TEST FIXTURE: file rationale",
                    provenance="TEST FIXTURE: file provenance",
                )

            malformed = Path(directory) / "malformed.csv"
            malformed.write_text(
                ",".join(TEMPLATE_CONTRACTS[templates["search"]].headers)
                + "\n"
                + ",".join(["bad"] * len(TEMPLATE_CONTRACTS[templates["search"]].headers))
                + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(CsvContractError):
                assess_csv_files(
                    paths["assumption"],
                    malformed,
                    paths["provenance"],
                    paths["relation"],
                    rationale="TEST FIXTURE: file rationale",
                    provenance="TEST FIXTURE: file provenance",
                )

            with self.assertRaises(CsvContractError):
                assess_csv_files(
                    paths["assumption"],
                    Path(directory) / "missing.csv",
                    paths["provenance"],
                    paths["relation"],
                    rationale="TEST FIXTURE: file rationale",
                    provenance="TEST FIXTURE: file provenance",
                )

    def test_controlled_vocabularies_match_protocol(self) -> None:
        self.assertEqual(
            {item.value for item in EvidenceRelationLabel},
            {"SUPPORTS", "CONTRADICTS", "IRRELEVANT", "INSUFFICIENT"},
        )
        self.assertEqual(
            {item.value for item in AggregateStatus},
            {"SUPPORTED", "CONTRADICTED", "UNCERTAIN"},
        )
        self.assertEqual(
            {item.value for item in RetrievalOutcome},
            {
                "COMPLETED_WITH_RESULTS",
                "NO_EVIDENCE_FOUND",
                "PARTIAL",
                "RETRIEVAL_FAILED",
                "NOT_ATTEMPTED",
            },
        )
        self.assertEqual(
            {item.value for item in TemporalEligibility},
            {"ELIGIBLE", "INELIGIBLE", "TEMPORALLY_UNCERTAIN"},
        )
        self.assertEqual(
            {item.value for item in AssumptionAtomicity},
            {"ATOMIC", "COMPOUND", "AMBIGUOUS"},
        )
        self.assertEqual(
            {item.value for item in AssumptionCheckability},
            {"CHECKABLE", "NOT_CHECKABLE", "UNCERTAIN"},
        )

    def test_valid_enum_strings_are_normalized_and_invariants_still_apply(self) -> None:
        result = SearchOutcome(
            **{
                **search(RetrievalOutcome.NO_EVIDENCE_FOUND, 0).__dict__,
                "cutoff_basis": "ADR_RECORD_TIME_PROXY",
                "retrieval_outcome": "NO_EVIDENCE_FOUND",
                "artifact_classes": ["COMMIT"],
            }
        )
        self.assertIsInstance(result.cutoff_basis, CutoffBasis)
        self.assertIsInstance(result.retrieval_outcome, RetrievalOutcome)
        self.assertEqual(result.artifact_classes, (SourceType.COMMIT,))
        with self.assertRaises(ValidationError):
            SearchOutcome(
                **{
                    **search(RetrievalOutcome.NO_EVIDENCE_FOUND, 0).__dict__,
                    "retrieval_outcome": "NO_EVIDENCE_FOUND",
                    "returned_count": 1,
                }
            )

    def test_valid_records_and_temporal_provenance(self) -> None:
        record = assumption()
        artifact = evidence()
        relation = EvidenceRelation(
            annotation_id="annotation-test-001",
            annotation_unit_id="unit-test-001",
            case_id=record.case_id,
            assumption_id=record.assumption_id,
            evidence_id=artifact.evidence_id,
            search_id=artifact.search_id,
            evidence_bundle_id="bundle-test-001",
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.SUPPORTS,
            rationale="TEST FIXTURE: scoped relation rationale",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        self.assertEqual(record.explicit_or_inferred, AssumptionClassification.EXPLICIT)
        self.assertEqual(artifact.temporal_basis, TemporalBasis.COMMITTER_TIME)
        self.assertEqual(relation.relation_label, EvidenceRelationLabel.SUPPORTS)

    def test_search_and_annotation_records_round_trip(self) -> None:
        outcome = search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 1)
        decoded_outcome = search_outcome_from_row(search_outcome_to_row(outcome))
        self.assertEqual(decoded_outcome, outcome)

        record = assumption()
        artifact = evidence()
        relation = EvidenceRelation(
            annotation_id="annotation-test-round-trip",
            annotation_unit_id="unit-test-round-trip",
            case_id=record.case_id,
            assumption_id=record.assumption_id,
            evidence_id=artifact.evidence_id,
            search_id=artifact.search_id,
            evidence_bundle_id="bundle-test-001",
            temporal_eligibility=TemporalEligibility.TEMPORALLY_UNCERTAIN,
            relation_label=EvidenceRelationLabel.INSUFFICIENT,
            rationale="TEST FIXTURE: unresolved temporal ordering",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
            relevant_source_span=None,
        )
        self.assertEqual(
            evidence_relation_from_row(evidence_relation_to_row(relation)),
            relation,
        )

    def test_csv_adapters_preserve_artifact_order_and_optional_blanks(self) -> None:
        outcome = search(RetrievalOutcome.PARTIAL, None)
        row = search_outcome_to_row(outcome)
        self.assertEqual(row["artifact_classes"], "COMMIT;DOCUMENTATION")
        self.assertEqual(row["returned_count"], "")
        self.assertIsNone(search_outcome_from_row(row).returned_count)

        record = assumption()
        artifact = evidence()
        relation = EvidenceRelation(
            annotation_id="annotation-test-adapter",
            annotation_unit_id="unit-test-adapter",
            case_id=record.case_id,
            assumption_id=record.assumption_id,
            evidence_id=artifact.evidence_id,
            search_id=artifact.search_id,
            evidence_bundle_id="bundle-test-001",
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.CONTRADICTS,
            rationale="TEST FIXTURE: explicit relation only",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        annotation_row = evidence_relation_to_row(relation)
        self.assertEqual(annotation_row["relevant_source_span"], "")
        self.assertIsNone(evidence_relation_from_row(annotation_row).relevant_source_span)

    def test_csv_adapters_reject_malformed_rows(self) -> None:
        row = search_outcome_to_row(search(RetrievalOutcome.NO_EVIDENCE_FOUND, 0))
        row["artifact_classes"] = "COMMIT; DOCUMENTATION"
        with self.assertRaises(CsvContractError):
            search_outcome_from_row(row)
        row = search_outcome_to_row(search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 1))
        row["returned_count"] = "not-an-integer"
        with self.assertRaises(CsvContractError):
            search_outcome_from_row(row)
        row = search_outcome_to_row(search(RetrievalOutcome.NO_EVIDENCE_FOUND, 0))
        del row["search_id"]
        with self.assertRaises(CsvContractError):
            search_outcome_from_row(row)

        record = assumption()
        artifact = evidence()
        relation = EvidenceRelation(
            annotation_id="annotation-test-invalid",
            annotation_unit_id="unit-test-invalid",
            case_id=record.case_id,
            assumption_id=record.assumption_id,
            evidence_id=artifact.evidence_id,
            search_id=artifact.search_id,
            evidence_bundle_id="bundle-test-001",
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.SUPPORTS,
            rationale="TEST FIXTURE: valid rationale",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        annotation_row = evidence_relation_to_row(relation)
        annotation_row["relation_label"] = "NOT_A_RELATION"
        with self.assertRaises(CsvContractError):
            evidence_relation_from_row(annotation_row)

    def test_csv_adapters_keep_retrieval_and_relation_labels_distinct(self) -> None:
        outcome = search_outcome_from_row(
            search_outcome_to_row(search(RetrievalOutcome.NO_EVIDENCE_FOUND, 0))
        )
        self.assertEqual(outcome.retrieval_outcome, RetrievalOutcome.NO_EVIDENCE_FOUND)
        self.assertNotEqual(outcome.retrieval_outcome.value, "CONTRADICTS")

    def test_referential_integrity_accepts_valid_one_to_many_relations(self) -> None:
        outcome = search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 1)
        record = assumption()
        artifact = evidence()
        relation = EvidenceRelation(
            annotation_id="annotation-test-integrity",
            annotation_unit_id="unit-test-integrity",
            case_id=record.case_id,
            assumption_id=record.assumption_id,
            evidence_id=artifact.evidence_id,
            search_id=outcome.search_id,
            evidence_bundle_id=outcome.evidence_bundle_id,
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.SUPPORTS,
            rationale="TEST FIXTURE: valid reference",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        second = EvidenceRelation(
            **{
                **relation.__dict__,
                "annotation_id": "annotation-test-integrity-2",
                "annotation_unit_id": "unit-test-integrity-2",
            }
        )
        self.assertEqual(
            validate_referential_integrity((outcome,), (relation, second)),
            (),
        )

    def test_referential_integrity_reports_missing_and_mismatched_joins(self) -> None:
        outcome = search(RetrievalOutcome.NO_EVIDENCE_FOUND, 0)
        record = assumption()
        artifact = evidence()
        relation = EvidenceRelation(
            annotation_id="annotation-test-broken",
            annotation_unit_id="unit-test-broken",
            case_id="case-test-wrong",
            assumption_id="assumption-test-wrong",
            evidence_id=artifact.evidence_id,
            search_id="search-test-missing",
            evidence_bundle_id="bundle-test-wrong",
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.CONTRADICTS,
            rationale="TEST FIXTURE: broken reference",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        issues = validate_referential_integrity((outcome,), (relation,))
        self.assertEqual(len(issues), 1)
        self.assertIn("does not reference a search outcome", issues[0])

        linked = EvidenceRelation(
            **{
                **relation.__dict__,
                "search_id": outcome.search_id,
            }
        )
        issues = validate_referential_integrity((outcome,), (linked,))
        self.assertEqual(len(issues), 3)
        self.assertTrue(all("annotation_id=" in issue for issue in issues))

    def test_referential_integrity_enforces_annotation_id_uniqueness_only(self) -> None:
        outcome = search(RetrievalOutcome.RETRIEVAL_FAILED, None)
        record = assumption()
        artifact = evidence()
        relation = EvidenceRelation(
            annotation_id="annotation-test-duplicate",
            annotation_unit_id="unit-test-shared",
            case_id=record.case_id,
            assumption_id=record.assumption_id,
            evidence_id=artifact.evidence_id,
            search_id=outcome.search_id,
            evidence_bundle_id=outcome.evidence_bundle_id,
            temporal_eligibility=TemporalEligibility.TEMPORALLY_UNCERTAIN,
            relation_label=EvidenceRelationLabel.INSUFFICIENT,
            rationale="TEST FIXTURE: duplicate identifier check",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        duplicate = EvidenceRelation(
            **{**relation.__dict__, "evidence_id": "evidence-test-other"}
        )
        issues = validate_referential_integrity((outcome,), (relation, duplicate))
        self.assertEqual(len(issues), 1)
        self.assertIn("duplicate immutable annotation ID", issues[0])

    def test_referential_integrity_validates_evidence_provenance_joins(self) -> None:
        outcome = search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 1)
        relation = EvidenceRelation(
            annotation_id="annotation-evidence-integrity",
            annotation_unit_id="unit-evidence-integrity",
            case_id=outcome.case_id,
            assumption_id=outcome.assumption_id,
            evidence_id="evidence-test-001",
            search_id=outcome.search_id,
            evidence_bundle_id=outcome.evidence_bundle_id,
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.SUPPORTS,
            rationale="TEST FIXTURE: evidence provenance join",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        self.assertEqual(
            validate_referential_integrity((outcome,), (relation,), (evidence(),)),
            (),
        )
        empty_provenance_issues = validate_referential_integrity(
            (outcome,),
            (relation,),
            (),
        )
        self.assertEqual(len(empty_provenance_issues), 1)
        self.assertIn("does not reference an evidence artifact", empty_provenance_issues[0])

        orphan_relation = replace(relation, evidence_id="missing-evidence")
        orphan_artifact = replace(evidence(), search_id="missing-search")
        issues = validate_referential_integrity(
            (outcome,),
            (orphan_relation,),
            (orphan_artifact,),
        )
        self.assertEqual(len(issues), 2)
        self.assertTrue(any("does not reference an evidence artifact" in issue for issue in issues))
        self.assertTrue(any("does not reference a search outcome" in issue for issue in issues))

        mismatched_artifact = replace(evidence(), search_id="other-search")
        issues = validate_referential_integrity(
            (outcome,),
            (relation,),
            (mismatched_artifact,),
        )
        self.assertEqual(len(issues), 2)
        self.assertTrue(any("does not reference a search outcome" in issue for issue in issues))
        self.assertTrue(any("does not match evidence" in issue for issue in issues))

    def test_referential_integrity_reports_duplicate_search_ids_and_allows_reused_evidence(
        self,
    ) -> None:
        outcome = search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 1)
        relation = EvidenceRelation(
            annotation_id="annotation-reused-evidence",
            annotation_unit_id="unit-reused-evidence",
            case_id=outcome.case_id,
            assumption_id=outcome.assumption_id,
            evidence_id=evidence().evidence_id,
            search_id=outcome.search_id,
            evidence_bundle_id=outcome.evidence_bundle_id,
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.INSUFFICIENT,
            rationale="TEST FIXTURE: reused evidence is permitted",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        reused = replace(
            relation,
            annotation_id="annotation-reused-evidence-2",
            annotation_unit_id="unit-reused-evidence-2",
        )
        self.assertEqual(
            validate_referential_integrity(
                (outcome,),
                (relation, reused),
                (evidence(),),
            ),
            (),
        )
        duplicate_search_issues = validate_referential_integrity(
            (outcome, outcome),
            (relation,),
            (evidence(),),
        )
        self.assertEqual(len(duplicate_search_issues), 1)
        self.assertIn("duplicate search identifier", duplicate_search_issues[0])

    def test_referential_integrity_is_order_independent_and_allows_empty_inputs(self) -> None:
        self.assertEqual(validate_referential_integrity((), ()), ())
        outcome = search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 1)
        record = assumption()
        artifact = evidence()
        relation = EvidenceRelation(
            annotation_id="annotation-test-order",
            annotation_unit_id="unit-test-order",
            case_id=record.case_id,
            assumption_id=record.assumption_id,
            evidence_id=artifact.evidence_id,
            search_id=outcome.search_id,
            evidence_bundle_id=outcome.evidence_bundle_id,
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.SUPPORTS,
            rationale="TEST FIXTURE: ordering check",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        second = EvidenceRelation(
            **{
                **relation.__dict__,
                "annotation_id": "annotation-test-order-2",
                "annotation_unit_id": "unit-test-order-2",
            }
        )
        forward = validate_referential_integrity(
            (outcome,),
            (relation, second),
        )
        reverse = validate_referential_integrity(
            (outcome,),
            (second, relation),
        )
        self.assertEqual(forward, reverse)

    def test_missing_fields_and_invalid_types_are_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            Assumption(
                case_id="",
                repository_id="repo",
                adr_id="adr",
                assumption_id="assumption",
                original_adr_span="span",
                normalized_assumption="claim",
                explicit_or_inferred=AssumptionClassification.EXPLICIT,
                atomicity=AssumptionAtomicity.ATOMIC,
                checkability=AssumptionCheckability.CHECKABLE,
                reviewer_id="reviewer",
                guideline_version="v1",
            )
        with self.assertRaises(ValidationError):
            EvidenceRelation(
                annotation_id="annotation",
                annotation_unit_id="unit",
                case_id="case",
                assumption_id="assumption",
                evidence_id="evidence",
                search_id="search",
                evidence_bundle_id="bundle",
                temporal_eligibility="NOT_A_STATE",
                relation_label=EvidenceRelationLabel.INSUFFICIENT,
                rationale="rationale",
                annotator_id="annotator",
                guideline_version="v1",
            )
        with self.assertRaises(ValidationError):
            SearchOutcome(
                search_id="search",
                case_id="case",
                assumption_id="assumption",
                evidence_bundle_id="bundle",
                cutoff_time=timestamp(0),
                cutoff_basis=CutoffBasis.UNKNOWN,
                snapshot_sha=SNAPSHOT,
                artifact_classes=(SourceType.OTHER,),
                search_query_or_path="query",
                tool_version="tool",
                search_started_utc=None,
                search_completed_utc=None,
                retrieval_outcome=RetrievalOutcome.NOT_ATTEMPTED,
                returned_count="not-an-integer",
            )

    def test_timestamp_requires_timezone_and_retrieval_time_is_not_event_time(self) -> None:
        with self.assertRaises(ValidationError):
            EvidenceArtifact(
                **{
                    **evidence().__dict__,
                    "created_time": datetime(2026, 1, 1, 2),
                }
            )
        unknown = EvidenceArtifact(
            **{
                **evidence().__dict__,
                "event_time": None,
                "temporal_basis": TemporalBasis.UNKNOWN,
            }
        )
        self.assertIsNone(unknown.event_time)
        self.assertIsNotNone(unknown.retrieved_time)

    def test_iso_timestamps_are_normalized_and_invalid_timestamps_rejected(self) -> None:
        decoded = EvidenceArtifact.from_dict(
            {
                **evidence().__dict__,
                "created_time": "2026-01-01T02:00:00+05:30",
                "event_time": "2026-01-01T02:00:00+05:30",
                "temporal_basis": "SOURCE_EVENT_TIME",
            }
        )
        self.assertIsInstance(decoded.event_time, datetime)
        self.assertEqual(
            decoded.event_time,
            datetime(2025, 12, 31, 20, 30, tzinfo=UTC),
        )
        with self.assertRaises(ValidationError):
            EvidenceArtifact.from_dict(
                {**evidence().__dict__, "event_time": "not-a-timestamp"}
            )

    def test_sha_and_deserialization_shape_validation(self) -> None:
        with self.assertRaises(ValidationError):
            search(RetrievalOutcome.NOT_ATTEMPTED, None).__class__(
                **{
                    **search(RetrievalOutcome.NOT_ATTEMPTED, None).__dict__,
                    "snapshot_sha": "abc",
                }
            )
        with self.assertRaises(ValidationError):
            EvidenceBundle.from_json("{")
        with self.assertRaises(ValidationError):
            EvidenceBundle.from_dict({"evidence_bundle_id": "bundle"})
        with self.assertRaises(ValidationError):
            EvidenceBundle.from_json("[]")

    def test_temporal_uncertainty_is_explicit(self) -> None:
        relation = EvidenceRelation(
            annotation_id="annotation-test-002",
            annotation_unit_id="unit-test-002",
            case_id=assumption().case_id,
            assumption_id=assumption().assumption_id,
            evidence_id=evidence().evidence_id,
            search_id=evidence().search_id,
            evidence_bundle_id="bundle-test-001",
            temporal_eligibility=TemporalEligibility.TEMPORALLY_UNCERTAIN,
            relation_label=EvidenceRelationLabel.INSUFFICIENT,
            rationale="TEST FIXTURE: timestamp ordering cannot be established",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        self.assertEqual(
            relation.temporal_eligibility,
            TemporalEligibility.TEMPORALLY_UNCERTAIN,
        )

    def test_retrieval_outcomes_remain_distinct(self) -> None:
        cases = [
            (RetrievalOutcome.COMPLETED_WITH_RESULTS, 1),
            (RetrievalOutcome.NO_EVIDENCE_FOUND, 0),
            (RetrievalOutcome.PARTIAL, None),
            (RetrievalOutcome.RETRIEVAL_FAILED, None),
            (RetrievalOutcome.NOT_ATTEMPTED, None),
        ]
        self.assertEqual(
            [search(outcome, count).retrieval_outcome for outcome, count in cases],
            [outcome for outcome, _ in cases],
        )
        with self.assertRaises(ValidationError):
            search(RetrievalOutcome.NO_EVIDENCE_FOUND, 1)
        with self.assertRaises(ValidationError):
            search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 0)

    def test_search_cutoff_and_execution_timestamp_boundaries(self) -> None:
        with self.assertRaises(ValidationError):
            SearchOutcome(
                **{
                    **search(RetrievalOutcome.NOT_ATTEMPTED, None).__dict__,
                    "cutoff_basis": CutoffBasis.EVIDENCED_ADOPTION_TIME,
                    "cutoff_time": None,
                }
            )
        with self.assertRaises(ValidationError):
            SearchOutcome(
                **{
                    **search(RetrievalOutcome.PARTIAL, None).__dict__,
                    "search_started_utc": timestamp(5),
                    "search_completed_utc": timestamp(4),
                }
            )
        unknown = SearchOutcome(
            **{
                **search(RetrievalOutcome.NOT_ATTEMPTED, None).__dict__,
                "cutoff_basis": CutoffBasis.UNKNOWN,
                "cutoff_time": None,
                "search_started_utc": None,
                "search_completed_utc": None,
            }
        )
        self.assertIsNone(unknown.cutoff_time)

    def test_bundle_requires_a_cutoff_for_known_basis_and_matching_search_cutoffs(self) -> None:
        record = assumption()
        artifact = evidence()
        relation = EvidenceRelation(
            annotation_id="annotation-cutoff-001",
            annotation_unit_id="unit-cutoff-001",
            case_id=record.case_id,
            assumption_id=record.assumption_id,
            evidence_id=artifact.evidence_id,
            search_id=artifact.search_id,
            evidence_bundle_id="bundle-cutoff-001",
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.SUPPORTS,
            rationale="TEST FIXTURE: cutoff invariant",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        base = {
            "evidence_bundle_id": "bundle-cutoff-001",
            "assumption": record,
            "evidence": (artifact,),
            "relations": (relation,),
            "search_outcomes": (
                replace(
                    search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 1),
                    evidence_bundle_id="bundle-cutoff-001",
                ),
            ),
            "cutoff_time": None,
            "cutoff_basis": CutoffBasis.ADR_RECORD_TIME_PROXY,
            "snapshot_sha": SNAPSHOT,
            "rationale": "TEST FIXTURE: cutoff invariant",
            "provenance": "TEST FIXTURE: provenance",
        }
        with self.assertRaises(ValidationError):
            EvidenceBundle(**base)
        with self.assertRaises(ValidationError):
            EvidenceBundle(**{**base, "search_outcomes": ()})
        with self.assertRaises(ValidationError):
            EvidenceBundle(
                **{
                    **base,
                    "cutoff_time": timestamp(0),
                    "search_outcomes": (
                        replace(
                            base["search_outcomes"][0],
                            cutoff_time=timestamp(1),
                        ),
                    ),
                }
            )

    def test_bundle_requires_traceable_relations_and_round_trips(self) -> None:
        record = assumption()
        artifact = evidence()
        relation = EvidenceRelation(
            annotation_id="annotation-test-003",
            annotation_unit_id="unit-test-003",
            case_id=record.case_id,
            assumption_id=record.assumption_id,
            evidence_id=artifact.evidence_id,
            search_id=artifact.search_id,
            evidence_bundle_id="bundle-test-001",
            temporal_eligibility=TemporalEligibility.INELIGIBLE,
            relation_label=EvidenceRelationLabel.CONTRADICTS,
            rationale="TEST FIXTURE: relation is retained without aggregation",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        bundle = EvidenceBundle(
            evidence_bundle_id="bundle-test-001",
            assumption=record,
            evidence=(artifact,),
            relations=(relation,),
            search_outcomes=(search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 1),),
            cutoff_time=timestamp(0),
            cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
            snapshot_sha=SNAPSHOT,
            rationale="TEST FIXTURE: aggregate status is not computed",
            provenance="TEST FIXTURE: bundle provenance",
        )
        encoded = bundle.to_json()
        decoded = EvidenceBundle.from_json(encoded)
        self.assertEqual(decoded.to_dict(), bundle.to_dict())
        self.assertIsNone(decoded.aggregate_status)
        self.assertEqual(json.loads(encoded)["evidence"][0]["source_type"], "COMMIT")

        with self.assertRaises(ValidationError):
            EvidenceBundle(
                **{
                    **bundle.__dict__,
                    "relations": (
                        EvidenceRelation(
                            **{
                                **relation.__dict__,
                                "evidence_id": "not-in-bundle",
                            }
                        ),
                    ),
                }
            )

    def test_bundle_rejects_wrong_member_types_and_mismatched_join_fields(self) -> None:
        record = assumption()
        artifact = evidence()
        relation = EvidenceRelation(
            annotation_id="annotation-test-004",
            annotation_unit_id="unit-test-004",
            case_id=record.case_id,
            assumption_id=record.assumption_id,
            evidence_id=artifact.evidence_id,
            search_id=artifact.search_id,
            evidence_bundle_id="bundle-test-001",
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.INSUFFICIENT,
            rationale="TEST FIXTURE: insufficient relation",
            annotator_id="annotator-test",
            guideline_version="test-guidelines-1",
        )
        with self.assertRaises(ValidationError):
            EvidenceBundle(
                evidence_bundle_id="bundle-test-001",
                assumption=record,
                evidence=(object(),),
                relations=(relation,),
                search_outcomes=(search(RetrievalOutcome.PARTIAL, None),),
                cutoff_time=timestamp(0),
                cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
                snapshot_sha=SNAPSHOT,
                rationale="TEST FIXTURE: rationale",
                provenance="TEST FIXTURE: provenance",
            )
        with self.assertRaises(ValidationError):
            EvidenceBundle(
                evidence_bundle_id="bundle-test-001",
                assumption=record,
                evidence=(artifact,),
                relations=(
                    EvidenceRelation(
                        **{
                            **relation.__dict__,
                            "search_id": "other-search",
                        }
                    ),
                ),
                search_outcomes=(search(RetrievalOutcome.PARTIAL, None),),
                cutoff_time=timestamp(0),
                cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
                snapshot_sha=SNAPSHOT,
                rationale="TEST FIXTURE: rationale",
                provenance="TEST FIXTURE: provenance",
            )
        with self.assertRaises(ValidationError):
            EvidenceBundle(
                evidence_bundle_id="bundle-test-001",
                assumption=record,
                evidence=(artifact,),
                relations=(
                    EvidenceRelation(
                        **{
                            **relation.__dict__,
                            "case_id": "other-case",
                        }
                    ),
                ),
                search_outcomes=(search(RetrievalOutcome.PARTIAL, None),),
                cutoff_time=timestamp(0),
                cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
                snapshot_sha=SNAPSHOT,
                rationale="TEST FIXTURE: rationale",
                provenance="TEST FIXTURE: provenance",
            )

    def test_aggregate_status_uses_conservative_unanimous_rule(self) -> None:
        self.assertEqual(AGGREGATION_RULE_VERSION, "conservative-unanimous-v1")
        self.assertEqual(
            aggregate_status(status_bundle(EvidenceRelationLabel.SUPPORTS)),
            AggregateStatus.SUPPORTED,
        )
        self.assertEqual(
            aggregate_status(status_bundle(EvidenceRelationLabel.CONTRADICTS)),
            AggregateStatus.CONTRADICTED,
        )

        supported = status_bundle(EvidenceRelationLabel.SUPPORTS)
        contradiction = replace(
            supported.relations[0],
            annotation_id="annotation-test-status-2",
            annotation_unit_id="unit-test-status-2",
            relation_label=EvidenceRelationLabel.CONTRADICTS,
        )
        mixed = replace(supported, relations=(supported.relations[0], contradiction))
        self.assertEqual(aggregate_status(mixed), AggregateStatus.UNCERTAIN)

        for outcome in (
            RetrievalOutcome.NO_EVIDENCE_FOUND,
            RetrievalOutcome.RETRIEVAL_FAILED,
            RetrievalOutcome.PARTIAL,
            RetrievalOutcome.NOT_ATTEMPTED,
        ):
            with self.subTest(outcome=outcome):
                self.assertEqual(
                    aggregate_status(
                        status_bundle(EvidenceRelationLabel.SUPPORTS, outcome)
                    ),
                    AggregateStatus.UNCERTAIN,
                )

        for label in (
            EvidenceRelationLabel.IRRELEVANT,
            EvidenceRelationLabel.INSUFFICIENT,
        ):
            with self.subTest(label=label):
                self.assertEqual(
                    aggregate_status(status_bundle(label)),
                    AggregateStatus.UNCERTAIN,
                )

        self.assertEqual(
            aggregate_status(
                status_bundle(
                    EvidenceRelationLabel.SUPPORTS,
                    eligibility=TemporalEligibility.TEMPORALLY_UNCERTAIN,
                )
            ),
            AggregateStatus.UNCERTAIN,
        )
        late_evidence = replace(
            status_bundle(EvidenceRelationLabel.SUPPORTS),
            evidence=(replace(evidence(), event_time=timestamp(2), committer_time=timestamp(2)),),
        )
        self.assertEqual(aggregate_status(late_evidence), AggregateStatus.UNCERTAIN)
        unknown_time = replace(
            status_bundle(EvidenceRelationLabel.SUPPORTS),
            evidence=(
                replace(
                    evidence(),
                    event_time=None,
                    temporal_basis=TemporalBasis.UNKNOWN,
                ),
            ),
        )
        self.assertEqual(aggregate_status(unknown_time), AggregateStatus.UNCERTAIN)
        unknown_cutoff = replace(
            status_bundle(EvidenceRelationLabel.SUPPORTS),
            cutoff_time=None,
            cutoff_basis=CutoffBasis.UNKNOWN,
            search_outcomes=(
                replace(
                    status_bundle(
                        EvidenceRelationLabel.SUPPORTS
                    ).search_outcomes[0],
                    cutoff_time=None,
                    cutoff_basis=CutoffBasis.UNKNOWN,
                ),
            ),
        )
        self.assertEqual(aggregate_status(unknown_cutoff), AggregateStatus.UNCERTAIN)
        empty = replace(status_bundle(EvidenceRelationLabel.SUPPORTS), relations=())
        self.assertEqual(aggregate_status(empty), AggregateStatus.UNCERTAIN)

    def test_aggregate_status_is_order_independent_and_does_not_mutate_labels(self) -> None:
        bundle = status_bundle(EvidenceRelationLabel.SUPPORTS)
        second = replace(
            bundle.relations[0],
            annotation_id="annotation-test-status-2",
            annotation_unit_id="unit-test-status-2",
        )
        reordered = replace(bundle, relations=(second, bundle.relations[0]))
        original = bundle.relations
        self.assertEqual(aggregate_status(reordered), AggregateStatus.SUPPORTED)
        self.assertEqual(bundle.relations, original)

    def test_csv_rows_adapt_into_valid_integrity_checked_records(self) -> None:
        search_record = search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 1)
        search_record = search_outcome_from_row(search_outcome_to_row(search_record))
        record = assumption()
        artifact = evidence()
        relations = []
        for suffix, label in (
            ("one", EvidenceRelationLabel.SUPPORTS),
            ("two", EvidenceRelationLabel.INSUFFICIENT),
        ):
            relation = EvidenceRelation(
                annotation_id=f"annotation-integration-{suffix}",
                annotation_unit_id=f"unit-integration-{suffix}",
                case_id=record.case_id,
                assumption_id=record.assumption_id,
                evidence_id=artifact.evidence_id,
                search_id=search_record.search_id,
                evidence_bundle_id=search_record.evidence_bundle_id,
                temporal_eligibility=TemporalEligibility.ELIGIBLE,
                relation_label=label,
                rationale="TEST FIXTURE: integration relation",
                annotator_id=f"annotator-{suffix}",
                guideline_version="test-guidelines-1",
            )
            relations.append(
                evidence_relation_from_row(evidence_relation_to_row(relation))
            )
        self.assertEqual(
            validate_referential_integrity((search_record,), tuple(relations)),
            (),
        )

    def test_csv_integration_reports_missing_and_mismatched_search_joins(self) -> None:
        search_record = search_outcome_from_row(
            search_outcome_to_row(search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 1))
        )
        record = assumption()
        artifact = evidence()
        relation = EvidenceRelation(
            annotation_id="annotation-integration-broken",
            annotation_unit_id="unit-integration-broken",
            case_id="wrong-case",
            assumption_id="wrong-assumption",
            evidence_id=artifact.evidence_id,
            search_id="missing-search",
            evidence_bundle_id="wrong-bundle",
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.SUPPORTS,
            rationale="TEST FIXTURE: broken integration reference",
            annotator_id="annotator-integration",
            guideline_version="test-guidelines-1",
        )
        relation_row = evidence_relation_to_row(relation)
        adapted_relation = evidence_relation_from_row(relation_row)
        missing_issues = validate_referential_integrity(
            (search_record,),
            (adapted_relation,),
        )
        self.assertEqual(len(missing_issues), 1)
        self.assertIn("does not reference a search outcome", missing_issues[0])

        relation_row["search_id"] = search_record.search_id
        adapted_relation = evidence_relation_from_row(relation_row)
        mismatch_issues = validate_referential_integrity(
            (search_record,),
            (adapted_relation,),
        )
        self.assertEqual(len(mismatch_issues), 3)
        self.assertTrue(all("annotation-integration-broken" in issue for issue in mismatch_issues))

    def test_csv_integration_rejects_malformed_rows_before_integrity(self) -> None:
        row = search_outcome_to_row(search(RetrievalOutcome.COMPLETED_WITH_RESULTS, 1))
        row["snapshot_sha"] = "not-a-sha"
        with self.assertRaises(CsvContractError):
            search_outcome_from_row(row)

        relation = EvidenceRelation(
            annotation_id="annotation-integration-malformed",
            annotation_unit_id="unit-integration-malformed",
            case_id="case-test-001",
            assumption_id="assumption-test-001",
            evidence_id="evidence-test-001",
            search_id="search-test-001",
            evidence_bundle_id="bundle-test-001",
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.SUPPORTS,
            rationale="TEST FIXTURE: malformed row check",
            annotator_id="annotator-integration",
            guideline_version="test-guidelines-1",
        )
        relation_row = evidence_relation_to_row(relation)
        del relation_row["search_id"]
        with self.assertRaises(CsvContractError):
            evidence_relation_from_row(relation_row)

    def test_csv_integration_preserves_optional_blanks_and_order_independent_issues(self) -> None:
        partial = search_outcome_from_row(
            search_outcome_to_row(search(RetrievalOutcome.PARTIAL, None))
        )
        self.assertIsNone(partial.returned_count)
        self.assertEqual(partial.artifact_classes, (SourceType.COMMIT, SourceType.DOCUMENTATION))

        record = assumption()
        artifact = evidence()
        relations = []
        for suffix in ("first", "second"):
            relation = EvidenceRelation(
                annotation_id=f"annotation-order-{suffix}",
                annotation_unit_id=f"unit-order-{suffix}",
                case_id="wrong-case",
                assumption_id=record.assumption_id,
                evidence_id=artifact.evidence_id,
                search_id=partial.search_id,
                evidence_bundle_id=partial.evidence_bundle_id,
                temporal_eligibility=TemporalEligibility.ELIGIBLE,
                relation_label=EvidenceRelationLabel.SUPPORTS,
                rationale="TEST FIXTURE: order-independent issue",
                annotator_id=f"annotator-{suffix}",
                guideline_version="test-guidelines-1",
            )
            relations.append(evidence_relation_from_row(evidence_relation_to_row(relation)))
        self.assertEqual(
            validate_referential_integrity((partial,), tuple(relations)),
            validate_referential_integrity((partial,), tuple(reversed(relations))),
        )

    def test_csv_integration_keeps_no_evidence_and_failure_separate_from_contradiction(self) -> None:
        for outcome in (
            RetrievalOutcome.NO_EVIDENCE_FOUND,
            RetrievalOutcome.RETRIEVAL_FAILED,
        ):
            count = 0 if outcome is RetrievalOutcome.NO_EVIDENCE_FOUND else None
            search_record = search_outcome_from_row(
                search_outcome_to_row(search(outcome, count))
            )
            self.assertEqual(search_record.retrieval_outcome, outcome)
            self.assertNotEqual(search_record.retrieval_outcome.value, "CONTRADICTS")

        relation = EvidenceRelation(
            annotation_id="annotation-integration-contradiction",
            annotation_unit_id="unit-integration-contradiction",
            case_id="case-test-001",
            assumption_id="assumption-test-001",
            evidence_id="evidence-test-001",
            search_id="search-test-001",
            evidence_bundle_id="bundle-test-001",
            temporal_eligibility=TemporalEligibility.ELIGIBLE,
            relation_label=EvidenceRelationLabel.CONTRADICTS,
            rationale="TEST FIXTURE: explicit relation label",
            annotator_id="annotator-integration",
            guideline_version="test-guidelines-1",
        )
        adapted_relation = evidence_relation_from_row(evidence_relation_to_row(relation))
        self.assertEqual(adapted_relation.relation_label, EvidenceRelationLabel.CONTRADICTS)


if __name__ == "__main__":
    unittest.main()
