"""Repeatability (protocol-v13, claim C/ii): verdict-flip rate across k repeated runs.

Each directory is an independent run_benchmark output on the same items and runs
(fresh model calls each time). For each (method, assumption, run) case present in all
directories, the case "flips" if the verdicts differ. Spec-based methods can only flip
through the one-off translation; llm-direct can flip on every assessment.

Make the seeded subset first:  python scripts/research/repeatability.py --subset <items-test.jsonl> <out.jsonl>
Then compare:                  python scripts/research/repeatability.py <dir1> <dir2> <dir3>
"""

from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from pathlib import Path

SEED, SUBSET = 20261117, 10


def subset(src: Path, dst: Path) -> None:
    items = [json.loads(x) for x in src.open(encoding="utf-8") if x.strip()]
    chosen = random.Random(SEED).sample(sorted(items, key=lambda i: i["assumption_id"]), min(SUBSET, len(items)))
    dst.write_text("".join(json.dumps(i) + "\n" for i in chosen), encoding="utf-8")
    print(f"{len(chosen)} items -> {dst}")


def compare(dirs: list[Path]) -> None:
    verdicts: dict[tuple, list[str]] = defaultdict(list)
    for d in dirs:
        for line in (d / "results.jsonl").open(encoding="utf-8"):
            row = json.loads(line)
            verdicts[(row["method"], row["assumption_id"], row["run_id"])].append(row["status"])
    per_method = defaultdict(lambda: [0, 0])
    for (method, _, _), statuses in verdicts.items():
        if len(statuses) == len(dirs):
            per_method[method][0] += 1
            per_method[method][1] += len(set(statuses)) > 1
    print(f"{'method':24s} {'cases':>6s} {'flipped':>8s} {'flip rate':>9s}")
    summary = {}
    for method, (n, flips) in sorted(per_method.items()):
        summary[method] = {"cases": n, "flipped": flips, "flip_rate": flips / n if n else None}
        print(f"{method:24s} {n:6d} {flips:8d} {flips / n if n else 0:9.2%}")
    (dirs[0].parent / "repeatability.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "--subset":
        subset(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        compare([Path(p) for p in sys.argv[1:]])
