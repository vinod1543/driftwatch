#!/usr/bin/env bash
# Wait for the error pilot batch (7 runs + ledgers), file it under pilot/, then record
# the confirmatory throughput repetitions into testbed/runs/official/ and build ledgers.
set -uo pipefail
cd "$(dirname "$0")/../.."
PY=.venv/Scripts/python.exe
until [ "$(ls testbed/runs/er-*/ledger-*.csv.gz 2>/dev/null | wc -l)" -ge 8 ]; do sleep 60; done
sleep 30
mv testbed/runs/er-* testbed/runs/pilot/
echo "error pilot filed at $(date)"
export DW_RUNS_DIR=testbed/runs/official
mkdir -p "$DW_RUNS_DIR"
bash scripts/research/run_scenarios.sh "tp-*" 3
"$PY" testbed/scenarios/ledger.py "$DW_RUNS_DIR"/tp-* >/dev/null
echo "official throughput repetitions done at $(date)"
