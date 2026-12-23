"""Post-hoc one-spare sensitivity check on the fresh subset. Writes CSV to stdout."""

import csv
import sys

from driftwatch.runtime.archive import Archive
from scripts.research.adaptive_v2 import run_v2
from scripts.research.range_lab import ROOT, mirror
from scripts.research.recovery_inference import check_evidence, require
from scripts.research.v2_lab import scenarios


def main():
    base = ROOT/"artifacts"
    table = csv.writer(sys.stdout, lineterminator="\n")
    table.writerow(["group", "window", "expected", "status", "calls", "body_bytes"])
    for group, row, full, label in scenarios(base, base/"v2-queue-20261220.json"):
        if not group.startswith("new_"):
            continue
        with mirror(row, full) as (url, log):
            result = run_v2(row, Archive(url, max_calls=2, max_bytes=4096),
                            exact_mirror=True, reserve=1)
            require(result["calls"] == len(log) <= 2 and result["body_bytes"] <= 4096, "Budget")
            require(result["status"] in ("UNCERTAIN", check_evidence(row, result)), "Evidence")
            require(result["status"] in ("UNCERTAIN", label), "Reference")
            table.writerow([group, row["id"], label, result["status"],
                            result["calls"], result["body_bytes"]])


if __name__ == "__main__":
    main()
