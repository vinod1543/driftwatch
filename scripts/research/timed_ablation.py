"""Exploratory removal of the duration constraint. No estimated HTTP byte counts."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from scripts.research.recovery_inference import check_evidence, require
from scripts.research.timed_lab import ROOT, prepare
from scripts.research.timed_public import REV, windows
from scripts.research.timed_report import read


def compare(local, public):
    # Use the measured logs to fix eligibility and the production choice.
    actual = {r["window"]: r for folder in (local, public) for r in read(folder/"attempts.csv")
              if r["cap"] == "16384" and r["source"] == "prometheus" and r["method"] == "timed_range"}
    cases = [(d["group"], d["row"], d["archive"]) for d in json.loads((local/"inputs.json").read_text())
             if "excluded" not in d]
    files = []
    for _, row, full, gaps in windows(ROOT/"artifacts"/("nab-"+REV), files, []):
        if row["id"] in actual:
            for k in full:
                row[k] = [None if i in gaps else v for i, v in enumerate(full[k])]
            i = int(row["id"].split("-")[-1])
            cases.append((("scattered", "block", "periodic")[i % 3], row, full))
    require([r["sha256"] for r in files] == [r["sha256"] for r in read(public/"files.csv")],
            "Public files changed")
    require(len(cases) == len(actual), "Incomplete comparison")
    for group, row, full in cases:
        record = actual[row["id"]]
        spec, frozen, _ = prepare(row)
        gaps = [i for i, x in enumerate(row["values"]) if x is None]
        n = len(row["values"])
        need = next(i for i in range(1, len(gaps)+1)
                    if (n-len(gaps)+i)/n >= spec.min_coverage)
        # Identical newest-first tie break and stale handling to the tested method.
        _, neg_end, start = min((y-x+1, -y, x) for j, x in enumerate(gaps)
                                for y in gaps[j+need-1:] if not frozen["stale"] or y == gaps[-1])
        timed = json.loads(record["ranges"])[0]
        result = dict(group=group, window=row["id"], truth=record["truth"])
        for method, (a, b) in (("coverage", (start, -neg_end)), ("timed", timed)):
            subset = {k: [full[k][j] if a <= j <= b else v for j, v in enumerate(row[k])]
                      for k in full}
            decided = check_evidence(dict(row, **subset), {"calls": 0})
            require(decided in (record["truth"], "UNCERTAIN"), "Reference conflict")
            result[method] = decided
            result[method+"_length"] = int(b-a+1)
        require(result["timed"] == record["status"], "Production log mismatch")
        yield result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("local", "public", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    results = list(compare(args.local, args.public))
    with args.output.open("x", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    groups = defaultdict(list)
    for r in results:
        groups[r["group"]].append(r)
    for g, rec in groups.items():
        print(g, len(rec), "coverage-only resolved", sum(r["coverage"] == r["truth"] for r in rec),
              "breaches", sum(r["coverage"] == "CONTRADICTED" for r in rec), "of",
              sum(r["truth"] == "CONTRADICTED" for r in rec), "slots, coverage/timed",
              sum(r["coverage_length"] for r in rec), sum(r["timed_length"] for r in rec))
