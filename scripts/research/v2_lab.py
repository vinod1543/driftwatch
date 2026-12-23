"""Run v1, v2 and controls over development and new engineering inputs."""

import argparse
import json
import random
import statistics
import sys
import time
from collections import Counter
from copy import deepcopy
from pathlib import Path

from driftwatch.runtime.archive import Archive
from scripts.research.adaptive_lab import reference, series
from scripts.research.adaptive_v2 import run_v2
from scripts.research.compare_recovery import prepare
from scripts.research.range_lab import BUDGETS, ROOT, fixture, mirror
from scripts.research.recovery_experimental import run
from scripts.research.recovery_inference import check_evidence, require
from scripts.research.v2_capture import read, version

METHODS = ("adaptive", "adaptive_v2", "no_reserve", "fixed_size", "span", "selective_batch")


def variants(row, full, gaps):
    label = reference(row, full)
    yield "full", row, full, label
    for suffix, fields in (("pair_loss", ("values", "stamps")), ("stamp_loss", ("stamps",))):
        damaged = deepcopy(full)
        for i in gaps:
            for field in fields:
                damaged[field][i] = None
        yield suffix, row, damaged, label


def scenarios(base, capture):
    for group, row, full, label in series(base, base/"adaptive-queue-20261220.json"):
        yield "prior_"+group, row, full, label
    for row, full in read(capture):
        for kind, live, archive, label in variants(row, full, (3, 7)):
            yield "new_sqlite_"+kind, live, archive, label
    rng = random.Random(617023)
    for i in range(20):
        n = rng.choice((17, 21, 25))
        width = rng.choice((3, 4, 5))
        # Half the inputs stress a four-slot estimate, half have distributed gaps.
        if i % 2:
            start = rng.randrange(1, n-5)
            gaps = list(range(start, start+4)) + [n-1]
        else:
            gaps = sorted(rng.sample(range(1, n), 6))
        signs = ["C"]*n
        for j in range(n):
            if j in gaps or not "".join(signs[:j]).endswith("B"*(width-1)):
                signs[j] = rng.choice("BCC")
        hidden = "".join("?" if j in gaps else s for j, s in enumerate(signs))
        row, full = fixture(hidden, "".join(signs), width, (n-len(gaps)+4)/n)
        row["id"] = f"v2-grid-{i}"
        lost = rng.sample(gaps, 1 + int(i%3 == 0))
        for kind, live, archive, label in variants(row, full, lost):
            yield "new_grid_"+kind, live, archive, label


def attempt(row, url, log, method, calls, size):
    offset = len(log)
    client = Archive(url, max_calls=calls, max_bytes=size)
    start = time.perf_counter()
    if method in ("adaptive", "span", "selective_batch"):
        spec, frozen, _ = prepare(row)
        r = run(spec, frozen, client, method, exact_mirror=True)
    else:
        require(method in METHODS, "Unknown control")
        r = run_v2(row, client, exact_mirror=True, reserve=0 if method == "no_reserve" else 2,
                   slot_bytes=60 if method == "fixed_size" else None)
    elapsed = 1000*(time.perf_counter()-start)
    served = log[offset:]
    require(len(served) == client.calls == r["calls"] <= calls, "Call budget")
    require(r["body_bytes"] == client.bytes <= size, "Byte budget")
    require(client.bytes == min(size, sum(s[3] for s in served)), "Unexpected charge")
    for j, (field, left, right, _, _) in enumerate(served):
        q = r["requests"][j//2]
        require((left, right) == (q["start"], q["end"])
                and field == ("stamps" if j % 2 else "values"), "Request log mismatch")
    warranted = check_evidence(row, r)
    require(r["status"] in ("UNCERTAIN", warranted), "Unwarranted definite label")
    return dict(method=method, status=r["status"], warranted=warranted, stop=r["stop"],
                calls=client.calls, body_bytes=client.bytes, elapsed_ms=round(elapsed, 3),
                ranges=[[q["start"]-row["start"], q["end"]-row["start"]] for q in r["requests"]],
                decisions=r.get("decisions", []))


def compare(base, capture):
    attempts = []
    for i, (group, row, full, label) in enumerate(scenarios(base, capture)):
        original = deepcopy(row)
        with mirror(row, full) as (url, log):
            for j, budget in enumerate(BUDGETS):
                p = (i+j) % len(METHODS)
                for method in METHODS[p:]+METHODS[:p]:
                    r = attempt(row, url, log, method, *budget)
                    require(row == original, "Observation was mutated")
                    attempts.append(dict(group=group, window=row["id"], expected=label,
                                         budget=list(budget), **r))
    require(len(attempts) == 123*len(METHODS)*len(BUDGETS), "Incomplete comparison")
    summary = []
    for group in sorted({r["group"] for r in attempts}):
        for budget in BUDGETS:
            for method in METHODS:
                rows = [r for r in attempts if r["group"] == group and tuple(r["budget"]) == budget
                        and r["method"] == method]
                error = [abs(d["charged_bytes"]-d["forecast"]) for r in rows for d in r["decisions"]
                         if "charged_bytes" in d and r["stop"] != "BYTE_LIMIT"]
                summary.append(dict(group=group, budget=list(budget), method=method, windows=len(rows),
                                    correct=sum(r["status"] == r["expected"] for r in rows),
                                    wrong=sum(r["status"] not in (r["expected"], "UNCERTAIN")
                                              for r in rows),
                                    calls=sum(r["calls"] for r in rows),
                                    body_bytes=sum(r["body_bytes"] for r in rows),
                                    no_read=sum(r["calls"] == 0 for r in rows),
                                    median_absolute_error=statistics.median(error) if error else None,
                                    stops=dict(Counter(r["stop"] for r in rows))))
    return dict(attempts=attempts, summary=summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--base", type=Path, default=ROOT/"artifacts")
    parser.add_argument("--capture", type=Path)
    args = parser.parse_args()
    require(not args.output.exists(), "Choose a new output file")
    code = version()
    comparison = compare(args.base, args.capture or args.base/"v2-queue-20261220.json")
    require(code == version(), "Code changed during comparison")
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(dict(purpose="Engineering replay only", code=code, python=sys.version,
                       comparison=comparison), f, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
