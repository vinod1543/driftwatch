#!/usr/bin/env bash
# Record the confirmatory repetitions (protocol: 3 per scenario) into testbed/runs/official/.
# Fails fast: the controller exits non-zero if k6 does not complete, which stops the batch.
set -euo pipefail
cd "$(dirname "$0")/../.."
export DW_RUNS_DIR="$PWD/testbed/runs/official"
mkdir -p "$DW_RUNS_DIR"
reps="${1:-3}"
for family in tp er; do
  bash scripts/research/run_scenarios.sh "$family-*" "$reps"
done
.venv/Scripts/python.exe testbed/scenarios/ledger.py "$DW_RUNS_DIR"/* >/dev/null
echo "official repetitions done at $(date)"
