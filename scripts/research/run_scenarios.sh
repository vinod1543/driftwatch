#!/usr/bin/env bash
# Record every scenario spec matching a pattern, sequentially, with idle gaps.
# Usage: bash scripts/research/run_scenarios.sh "tp-*" [repetitions]
set -euo pipefail
cd "$(dirname "$0")/../.."
pattern="${1:-tp-*}"; reps="${2:-1}"
PY=.venv/Scripts/python.exe; [ -x "$PY" ] || PY=python
for rep in $(seq 1 "$reps"); do
  for spec in testbed/scenarios/specs/$pattern.json; do
    echo "rep $rep: $spec"; sleep 90
    "$PY" testbed/scenarios/controller.py run "$spec"
  done
done
