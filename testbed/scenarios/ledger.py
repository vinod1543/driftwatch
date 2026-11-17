"""Per-request ledger from raw k6 output (``ledger-v1``), for latency/error truth.

Reads every ``k6-<load>.json.gz`` in a run directory and writes
``ledger-<load>.csv.gz`` with one row per completed request:
``unix_ms,duration_ms,status`` (status 0 = no HTTP response, e.g. timeout).

Source: k6 ``http_req_duration`` points, which carry the request's status tag.
Usage: python testbed/scenarios/ledger.py testbed/runs/<run-dir> [...]
"""

from __future__ import annotations

import gzip
import json
import sys
from datetime import datetime
from pathlib import Path


def build(raw: Path) -> Path:
    name = raw.name.removeprefix("k6-").removesuffix(".json.gz")
    out = raw.with_name(f"ledger-{name}.csv.gz")
    rows = []
    with gzip.open(raw, "rt", encoding="utf-8") as handle:
        for line in handle:
            if '"http_req_duration"' not in line or '"Point"' not in line:
                continue
            record = json.loads(line)
            if record.get("metric") != "http_req_duration":
                continue
            data = record["data"]
            stamp = datetime.fromisoformat(data["time"].replace("Z", "+00:00"))
            status = int(data.get("tags", {}).get("status") or 0)
            rows.append((int(stamp.timestamp() * 1000), float(data["value"]), status))
    rows.sort()
    with gzip.open(out, "wt", encoding="utf-8") as handle:
        handle.write("unix_ms,duration_ms,status\n")
        handle.writelines(f"{t},{d:.3f},{s}\n" for t, d, s in rows)
    return out


def main(argv: list[str]) -> int:
    for run_dir in map(Path, argv):
        for raw in sorted(run_dir.glob("k6-*.json.gz")):
            print(build(raw))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
