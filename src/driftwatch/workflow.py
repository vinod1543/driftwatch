"""Offline orchestration for one traceable evidence assessment."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from collections.abc import Mapping, Sequence
import csv
import json
import os
import tempfile
from os import PathLike
from pathlib import Path
from typing import Any

from .assessment import AGGREGATION_RULE_VERSION, aggregate_status
from .csv_adapters import (
    assumption_from_row,
    evidence_artifact_from_row,
    evidence_relation_from_row,
    search_outcome_from_row,
)
from .csv_contracts import CsvContractError, validate_header, validate_row
from .domain import (
    AggregateStatus,
    CutoffBasis,
    EvidenceBundle,
    EvidenceRelation,
    SearchOutcome,
    ValidationError,
)
from .integrity import validate_referential_integrity


@dataclass(frozen=True)
class OfflineAssessmentResult:
    assumption_id: str
    aggregate_status: AggregateStatus
    aggregation_rule_version: str
    evidence_bundle_id: str
    cutoff_basis: CutoffBasis
    cutoff_time: datetime | None
    search_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    annotation_ids: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "assumption_id": self.assumption_id,
            "aggregate_status": self.aggregate_status.value,
            "aggregation_rule_version": self.aggregation_rule_version,
            "evidence_bundle_id": self.evidence_bundle_id,
            "cutoff_basis": self.cutoff_basis.value,
            "cutoff_time": (
                None
                if self.cutoff_time is None
                else self.cutoff_time.isoformat().replace("+00:00", "Z")
            ),
            "search_ids": sorted(self.search_ids),
            "evidence_ids": sorted(self.evidence_ids),
            "annotation_ids": sorted(self.annotation_ids),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))


def assess_csv_rows(
    assumption_row: Mapping[str, str],
    search_rows: Sequence[Mapping[str, str]],
    provenance_rows: Sequence[Mapping[str, str]],
    relation_rows: Sequence[Mapping[str, str]],
    *,
    evidence_bundle_id: str | None = None,
    rationale: str,
    provenance: str,
    snapshot_sha: str | None = None,
) -> OfflineAssessmentResult:
    """Validate CSV-shaped records and return one conservative assessment.

    Empty search input is valid but cannot establish a cutoff; it therefore
    produces ``UNCERTAIN``. Broken joins and malformed rows raise validation
    errors before aggregation.
    """

    assumption = assumption_from_row(assumption_row)
    searches = tuple(search_outcome_from_row(row) for row in search_rows)
    artifacts = tuple(evidence_artifact_from_row(row) for row in provenance_rows)
    relations = tuple(evidence_relation_from_row(row) for row in relation_rows)

    issues = validate_referential_integrity(searches, relations, artifacts)
    if issues:
        raise ValidationError("referential integrity failed: " + "; ".join(issues))

    bundle_id = evidence_bundle_id or _bundle_id(searches, relations)
    if bundle_id is None:
        raise ValidationError(
            "evidence_bundle_id is required when searches and relations are empty"
        )
    if searches:
        cutoff_time = searches[0].cutoff_time
        cutoff_basis = searches[0].cutoff_basis
        bundle_snapshot_sha = searches[0].snapshot_sha
    else:
        cutoff_time = None
        cutoff_basis = CutoffBasis.UNKNOWN
        if snapshot_sha is None:
            raise ValidationError(
                "snapshot_sha is required when search outcomes are empty"
            )
        bundle_snapshot_sha = snapshot_sha

    bundle = EvidenceBundle(
        evidence_bundle_id=bundle_id,
        assumption=assumption,
        evidence=artifacts,
        relations=relations,
        search_outcomes=searches,
        cutoff_time=cutoff_time,
        cutoff_basis=cutoff_basis,
        snapshot_sha=bundle_snapshot_sha,
        rationale=rationale,
        provenance=provenance,
    )
    status = aggregate_status(bundle)
    return OfflineAssessmentResult(
        assumption_id=assumption.assumption_id,
        aggregate_status=status,
        aggregation_rule_version=AGGREGATION_RULE_VERSION,
        evidence_bundle_id=bundle.evidence_bundle_id,
        cutoff_basis=bundle.cutoff_basis,
        cutoff_time=bundle.cutoff_time,
        search_ids=tuple(item.search_id for item in bundle.search_outcomes),
        evidence_ids=tuple(item.evidence_id for item in bundle.evidence),
        annotation_ids=tuple(item.annotation_id for item in bundle.relations),
    )


def assess_csv_files(
    assumption_path: str | PathLike[str],
    search_path: str | PathLike[str],
    provenance_path: str | PathLike[str],
    relation_path: str | PathLike[str],
    *,
    evidence_bundle_id: str | None = None,
    rationale: str,
    provenance: str,
    snapshot_sha: str | None = None,
    output_path: str | PathLike[str] | None = None,
) -> str:
    """Run the offline workflow over four CSV files and return JSON output.

    ``output_path`` is optional; when supplied, the deterministic report is
    written there. Input files and approved research templates are never
    modified.
    """

    input_paths = (
        Path(assumption_path),
        Path(search_path),
        Path(provenance_path),
        Path(relation_path),
    )
    destination = (
        None if output_path is None else _validate_output_path(output_path, input_paths)
    )

    assumption_rows = _read_csv_rows(
        assumption_path, "assumption_screening_template.csv"
    )
    search_rows = _read_csv_rows(
        search_path, "evidence_search_outcome_template.csv"
    )
    provenance_rows = _read_csv_rows(
        provenance_path, "evidence_provenance_template.csv"
    )
    relation_rows = _read_csv_rows(
        relation_path, "evidence_annotation_template.csv"
    )
    if len(assumption_rows) != 1:
        raise CsvContractError(
            f"{Path(assumption_path)}: expected exactly one assumption row, "
            f"found {len(assumption_rows)}"
        )

    result = assess_csv_rows(
        assumption_rows[0],
        search_rows,
        provenance_rows,
        relation_rows,
        evidence_bundle_id=evidence_bundle_id,
        rationale=rationale,
        provenance=provenance,
        snapshot_sha=snapshot_sha,
    )
    report = result.to_json()
    if destination is not None:
        _write_report(destination, report + "\n")
    return report


def _repository_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _validate_output_path(
    output_path: str | PathLike[str], input_paths: Sequence[Path]
) -> Path:
    destination = Path(output_path).expanduser().resolve(strict=False)
    resolved_inputs = tuple(path.expanduser().resolve(strict=False) for path in input_paths)
    if destination in resolved_inputs:
        raise CsvContractError(
            f"unsafe output path {output_path!r}: it collides with an input CSV"
        )

    existing_inputs = tuple(path for path in input_paths if path.exists())
    if destination.exists():
        for input_path in existing_inputs:
            try:
                if os.path.samefile(destination, input_path):
                    raise CsvContractError(
                        f"unsafe output path {output_path!r}: it identifies an input CSV"
                    )
            except FileNotFoundError:
                continue

    root = _repository_root()
    protected_tree = (root / "data" / "pilot").resolve(strict=False)
    protected_m0 = (root / "docs" / "planning" / "M0_DECISION_RECORD.md").resolve(
        strict=False
    )
    if _is_within(destination, protected_tree) or destination == protected_m0:
        raise CsvContractError(
            f"unsafe output path {output_path!r}: protected project data cannot be overwritten"
        )
    if destination.exists() and destination.is_dir():
        raise CsvContractError(
            f"unsafe output path {output_path!r}: destination is a directory"
        )
    if not destination.parent.exists():
        raise CsvContractError(
            f"output directory does not exist: {destination.parent}"
        )
    if not destination.parent.is_dir():
        raise CsvContractError(
            f"output parent is not a directory: {destination.parent}"
        )
    return destination


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
    except ValueError:
        return False
    return True


def _write_report(destination: Path, report: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(report)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_path, destination)
        temporary_path = None
    except OSError as exc:
        raise CsvContractError(
            f"could not write assessment report to {destination}: {exc}"
        ) from exc
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass


def _read_csv_rows(
    path_value: str | PathLike[str], template_name: str
) -> list[dict[str, str]]:
    path = Path(path_value)
    try:
        with path.open("r", newline="", encoding="utf-8") as stream:
            reader = csv.reader(stream, strict=True)
            try:
                header = next(reader)
            except StopIteration as exc:
                raise CsvContractError(
                    f"{path}: missing CSV header for {template_name}"
                ) from exc
            try:
                validate_header(template_name, header)
            except CsvContractError as exc:
                raise CsvContractError(f"{path}: {exc}") from exc

            rows: list[dict[str, str]] = []
            for row_number, values in enumerate(reader, start=2):
                if len(values) != len(header):
                    raise CsvContractError(
                        f"{path}: row {row_number} has {len(values)} fields; "
                        f"expected {len(header)}"
                    )
                row = dict(zip(header, values))
                try:
                    validate_row(template_name, row)
                except CsvContractError as exc:
                    raise CsvContractError(
                        f"{path}: row {row_number}: {exc}"
                    ) from exc
                rows.append(row)
            return rows
    except FileNotFoundError as exc:
        raise CsvContractError(f"{path}: input file does not exist") from exc
    except UnicodeDecodeError as exc:
        raise CsvContractError(f"{path}: input is not valid UTF-8") from exc
    except csv.Error as exc:
        raise CsvContractError(f"{path}: malformed CSV: {exc}") from exc
    except OSError as exc:
        raise CsvContractError(f"{path}: could not read input file: {exc}") from exc


def _bundle_id(
    searches: Sequence[SearchOutcome], relations: Sequence[EvidenceRelation]
) -> str | None:
    if searches:
        return searches[0].evidence_bundle_id
    if relations:
        return relations[0].evidence_bundle_id
    return None
