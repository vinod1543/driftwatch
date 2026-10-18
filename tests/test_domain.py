import json
import csv
import unittest
from datetime import datetime, timezone
from pathlib import Path

from driftwatch import (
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
        event_time=timestamp(2),
        author_time=timestamp(1),
        committer_time=timestamp(2),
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
