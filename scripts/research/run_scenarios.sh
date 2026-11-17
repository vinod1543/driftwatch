#!/usr/bin/env bash
# Record every scenario spec matching a pattern until each has <reps> COMPLETE runs.
# Resumable: complete runs (manifest with k6 exit codes all 0) are counted and skipped;
# incomplete runs (interrupted, no manifest) are deleted before recording again.
# Usage: bash scripts/research/run_scenarios.sh "tp-*" [repetitions]
set -euo pipefail
cd "$(dirname "$0")/../.."
pattern="${1:-tp-*}"; reps="${2:-1}"
PY=.venv/Scripts/python.exe; [ -x "$PY" ] || PY=python
out="${DW_RUNS_DIR:-testbed/runs}"
complete() {  # number of complete runs for a scenario id
  "$PY" - "$out" "$1" <<'PYEOF'
import json, sys
from pathlib import Path
n = 0
for d in Path(sys.argv[1]).glob(sys.argv[2] + "-2*"):
    m = d / "manifest.json"
    if not m.exists():
        continue
    codes = json.loads(m.read_text(encoding="utf-8")).get("k6_exit_codes") or {}
    n += bool(codes) and all(c == 0 for c in codes.values())
print(n)
PYEOF
}
for d in "$out"/*/; do [ -d "$d" ] && [ ! -f "$d/manifest.json" ] && { echo "removing incomplete $d"; rm -rf "$d"; }; done
for rep in $(seq 1 "$reps"); do
  for spec in testbed/scenarios/specs/$pattern.json; do
    id=$(basename "$spec" .json)
    [ "$(complete "$id")" -ge "$rep" ] && continue
    echo "rep $rep: $spec"; sleep 90
    "$PY" testbed/scenarios/controller.py run "$spec"
  done
done
