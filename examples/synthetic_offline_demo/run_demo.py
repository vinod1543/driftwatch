"""Run the DriftWatch offline workflow over the accompanying synthetic CSVs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


DEMO_DIR = Path(__file__).resolve().parent
REPOSITORY_ROOT = DEMO_DIR.parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT / "src"))

from driftwatch import CsvContractError, ValidationError, assess_csv_files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        help="optional report path; the workflow applies its output-safety checks",
    )
    args = parser.parse_args()

    try:
        report = assess_csv_files(
            DEMO_DIR / "assumption_screening.csv",
            DEMO_DIR / "evidence_search_outcome.csv",
            DEMO_DIR / "evidence_provenance.csv",
            DEMO_DIR / "evidence_annotation.csv",
            rationale="TEST SYNTHETIC offline demonstration",
            provenance="TEST SYNTHETIC fixture files",
            output_path=args.output,
        )
    except (CsvContractError, ValidationError) as exc:
        print(f"DriftWatch demonstration failed: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(json.loads(report), sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
