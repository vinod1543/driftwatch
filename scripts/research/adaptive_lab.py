"""Reproducible lab comparison for the adaptive extension. No study inputs."""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from collections import Counter
from copy import deepcopy
from pathlib import Path

from scripts.research.adaptive_queue import fingerprint, read_capture
from scripts.research.compare_recovery import prepare
from scripts.research.range_lab import BUDGETS, METHODS, ROOT, fixture, mirror, recordings, trial
from scripts.research.recovery_inference import check_evidence, require

ALL = (*METHODS, "adaptive")


def reference(row, full):
    complete = {**row, **full}
    expected = check_evidence(complete, {"calls": 0})
    require(prepare(complete)[1]["status"] == expected != "UNCERTAIN", "Unclear fixture truth")
    return expected


def series(base, capture):
    for _, row, full, label in recordings(base):
        yield "historical", row, full, label
    for row, full in read_capture(capture):
        label = reference(row, full)
        yield "queue", row, full, label
        missing = deepcopy(full)
        for i in (4, 5, 12):
            missing["stamps"][i] = None
        yield "queue_missing_stamps", row, missing, label
        missing = deepcopy(full)
        for i in (2, 8):
            missing["stamps"][i] = missing["values"][i] = None
        yield "queue_missing_pairs", row, missing, label

    # Reproducible stress fixtures. Eligibility is determined before policy calls.
    rng = random.Random(20261220)
    for i in range(24):
        n = rng.choice((11, 15, 19))
        width = rng.choice((3, 4, 5))
        missing = set(rng.sample(range(1, n), 5))
        signs = ["C"]*n
        for j in range(1, n):
            if (j in missing or "B"*(width-1) != "".join(signs[max(0,j-width+1):j])):
                signs[j] = rng.choice("BBC")
        live = "".join("?" if j in missing else s for j, s in enumerate(signs))
        row, full = fixture(live, "".join(signs), width, 0.85)
        row["id"] = f"generated-{i}"
        yield "generated", row, full, reference(row, full)


def comparison(base, capture):
    attempts, summary = [], []
    for i, (group, row, full, label) in enumerate(series(base, capture)):
        case = prepare(row)
        require("_snapshot" in case[1], f"Unexpected eligibility for {row['id']}")
        with mirror(row, full) as (url, log):
            for j, (calls, size) in enumerate(BUDGETS):
                start = (i+j) % len(ALL)
                for method in ALL[start:]+ALL[:start]:
                    rec = trial(row, case, url, method, calls, size, log)
                    attempts.append(dict(group=group, window=row["id"], expected=label,
                                         budget=[calls, size], **rec))
    require(len(attempts) == 51*len(ALL)*len(BUDGETS), "Missing trial")
    for group in sorted({r["group"] for r in attempts}):
        for budget in BUDGETS:
            for method in ALL:
                rows = [r for r in attempts if r["method"] == method and r["group"] == group
                        and tuple(r["budget"]) == budget]
                summary.append(dict(group=group, method=method, budget=list(budget),
                                    opportunities=len(rows),
                                    correct=sum(r["status"] == r["expected"] for r in rows),
                                    wrong=sum(r["status"] not in ("UNCERTAIN", r["expected"])
                                              for r in rows),
                                    calls=sum(r["calls"] for r in rows),
                                    body_bytes=sum(r["body_bytes"] for r in rows),
                                    no_read=sum(r["calls"] == 0 for r in rows),
                                    stops=dict(Counter(r["stop"] for r in rows))))
    return dict(summary=summary, attempts=attempts)


def large():
    out = []
    for n in (1000, 2000, 4096):
        for shape in ("scattered", "central", "breach"):
            trace = "C?"*(n//2)
            complete = "C"*n
            if shape == "central":
                trace = "C"*(n//8)+"?"*(3*n//4)+"C"*(n//8)
            if shape == "breach":
                mid = n//2
                trace = trace[:mid]+"B?BB"+trace[mid+4:]
                complete = complete[:mid]+"BBBB"+complete[mid+4:]
            row, full = fixture(trace, complete)
            case, label = prepare(row), reference(row, full)
            with mirror(row, full) as (url, log):
                for method in ("adaptive", "range_fresh", "selective_batch", "span"):
                    for size in (4096, 1048576):
                        runs = [trial(row, case, url, method, 2, size, log) for _ in range(3)]
                        require(all(r["status"] in (label, "UNCERTAIN") for r in runs), "Wrong")
                        require(len({(r["status"], r["calls"], r["body_bytes"]) for r in runs})
                                == 1, "Inconsistent scale repetitions")
                        out.append(dict(n=n, shape=shape, method=method, expected=label,
                                        limit=size, median_ms=statistics.median(
                                            r["elapsed_ms"] for r in runs), runs=runs))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--base", type=Path, default=ROOT/"artifacts")
    parser.add_argument("--capture", type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Select a new output path")
    capture = args.capture or args.base/"adaptive-queue-20261220.json"
    policy = fingerprint()
    data = dict(purpose="Software validation only", code=policy, python=sys.version,
                comparison=comparison(args.base, capture))
    print("Comparison complete", flush=True)
    data["large"] = large()
    require(policy == fingerprint(), "Code changed during the test")
    with args.out.open("x", encoding="utf-8") as output:
        json.dump(data, output, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
