# Synthetic offline assessment demonstration

This directory contains a small, synthetic-only demonstration of the complete
offline DriftWatch workflow. The four CSV files use the approved screening,
search-outcome, evidence-provenance, and evidence-annotation headers, but every
value is explicitly marked `TEST SYNTHETIC`. They are not research observations
or pilot annotations.

## Run from the repository root

```powershell
python examples\synthetic_offline_demo\run_demo.py
```

The script resolves its fixture directory relative to its own file, so it does
not depend on the current working directory. It uses only the Python standard
library and the local `src/driftwatch` package.

To write a report to an ordinary destination, pass an explicit output path:

```powershell
python examples\synthetic_offline_demo\run_demo.py --output .\synthetic-report.json
```

The workflow rejects unsafe output destinations, including input files and
protected project data. It does not create missing output directories.

## Expected report

The script prints the JSON returned by the public `assess_csv_files(...)` API.
The fixture contains one completed search, one eligible supporting relation, and
evidence with an event time after the `ADR_RECORD_TIME_PROXY` cutoff. Under the
`conservative-unanimous-v1` rule, the generated report should contain:

- `aggregate_status`: `SUPPORTED`
- `aggregation_rule_version`: `conservative-unanimous-v1`
- `assumption_id`: `TEST SYNTHETIC ASSUMPTION`
- `evidence_bundle_id`: `TEST SYNTHETIC BUNDLE`
- `cutoff_basis`: `ADR_RECORD_TIME_PROXY`
- `cutoff_time`: `2026-01-01T03:00:00Z`
- `search_ids`: `["TEST SYNTHETIC SEARCH"]`
- `evidence_ids`: `["TEST SYNTHETIC EVIDENCE"]`
- `annotation_ids`: `["TEST SYNTHETIC ANNOTATION"]`

The status is produced by the real evaluator; it is not hardcoded by the
demonstration. This example verifies software execution and traceability only.
It does not establish calibration, scientific validity, research effectiveness,
or pilot readiness.

## Optional execution from another directory

```powershell
Set-Location $env:TEMP
python C:\Users\LENOVO\OneDrive\Dokumen\dritwatch\examples\synthetic_offline_demo\run_demo.py
```
