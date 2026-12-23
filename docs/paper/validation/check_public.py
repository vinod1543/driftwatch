"""Read-only check of frozen public CPU logs, without importing the DriftWatch engine.

Run from the repository root. With --packets DIR write private review material
to a new folder. No human decisions are supplied or simulated.
"""

import argparse
import csv
import hashlib
import io
import json
import random
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile

REV = "ea702d75cc2258d9d7dd35ca8e5e2539d71f3140"
METHODS = ("timed_range", "span", "adaptive_v2", "full", "selective_batch")
CAPS = (512, 1024, 4096, 16384)
YES, NO, UNKNOWN = "SUPPORTED", "CONTRADICTED", "UNCERTAIN"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def judge(values, threshold):
    # Specific to the regular five-minute, 48-position public replay.
    spans = [values[i:i+4] for i in range(45)]
    if any(all(x is not None and x > threshold for x in s) for s in spans):
        return NO
    if sum(x is not None for x in values) < 44 or all(x is None for x in values[-2:]):
        return UNKNOWN
    if any(all(x is None or x > threshold for x in s) for s in spans):
        return UNKNOWN
    return YES


def load(archive):
    with ZipFile(archive) as z:
        lines = z.read("SHA256SUMS.txt").decode().splitlines()
        for line in lines:
            digest, name = line.split("  ", 1)
            check(hashlib.sha256(z.read(name)).hexdigest() == digest, name)
        check(len(lines)+1 == len(z.namelist()), "Inventory mismatch")
        print("Verified manifest entries", len(lines))

        def rows(name):
            return list(csv.DictReader(io.StringIO(z.read("evidence/public/"+name+".csv").decode())))

        return rows("files"), rows("windows"), rows("attempts"), json.loads(
            z.read("evidence/public/receipt.json"))


def audit(args):
    files, windows, attempts, receipt = load(args.archive)
    check(receipt["revision"] == REV and len(files) == 10, "Source version")
    logs = {(r["window"], int(r["cap"]), r["method"]): r for r in attempts}
    check(len(logs) == len(attempts) == receipt["attempts"], "Duplicate or missing attempts")
    logged = {r["window"]: r for r in windows}
    check(len(logged) == len(windows), "Duplicated window")
    rng = random.Random(2026122302)
    excluded, counts, evidence = [], Counter(), {}
    totals, wins, breach_files = defaultdict(Counter), Counter(), Counter()
    for file in files:
        name = file["name"]
        content = (args.cache/(name+".csv")).read_bytes()
        check(hashlib.sha256(content).hexdigest() == file["sha256"], name)
        series = [(datetime.fromisoformat(x["timestamp"]), float(x["value"]))
                  for x in csv.DictReader(io.StringIO(content.decode()))]
        check(len(series) == 4032, "Series length")
        threshold = sorted(x for _, x in series[:672])[604]
        check(threshold == float(file["threshold"]), "Calibration mismatch")
        for i in range(70):
            ident = f"{name}-{i:03d}"
            block = series[672+48*i:720+48*i]
            if any((t-block[0][0]).total_seconds() != 300*j for j, (t, _) in enumerate(block)):
                excluded.append(ident)
                continue
            if i % 3 == 0:
                gaps = rng.sample(range(48), 10)
            elif i % 3 == 1:
                first = rng.randrange(39)
                gaps = range(first, first+10)
            else:
                first = rng.randrange(3)
                gaps = range(first, first+50, 5)
            full = [x for _, x in block]
            live = [None if j in gaps else x for j, x in enumerate(full)]
            truth, before = judge(full, threshold), judge(live, threshold)
            record = logged.pop(ident)
            check(record["start"] == block[0][0].isoformat(), ident)
            check((truth, before) == (record["truth"], record["live"]), ident)
            counts[before, truth] += 1
            if before != UNKNOWN:
                check(record["exclusion"] == "already decided", ident)
                continue
            check(not record["exclusion"], ident)
            if truth == NO:
                breach_files[name] += 1
            for cap in CAPS:
                for method in METHODS:
                    r = logs.pop((ident, cap, method))
                    calls, size = int(r["calls"]), int(r["body_bytes"])
                    check(0 <= calls <= 2 and 0 <= size <= cap, "Budget "+ident)
                    check(r["truth"] == truth and r["source"] == "prometheus", ident)
                    ranges = json.loads(r["ranges"])
                    partial = live.copy()
                    if ranges and r["stop"] != "BYTE_LIMIT":
                        check(len(ranges) == 1 and calls == 2, ident)
                        a, b = ranges[0]
                        check(0 <= a <= b < 48 and int(a) == a and int(b) == b, ident)
                        partial[int(a):int(b)+1] = full[int(a):int(b)+1]
                    expected = judge(partial, threshold)
                    check(expected == r["status"] == r["evidence"], (ident, cap, method, expected))
                    check(expected in (truth, UNKNOWN) and int(r["correct"]) == (expected == truth), ident)
                    totals[cap, method].update(correct=int(expected == truth), calls=calls, body=size)
                    if cap == 16384 and method in ("timed_range", "span"):
                        check(expected == truth, "Primary mismatch "+ident)
                        if method == "timed_range":
                            evidence[ident] = (threshold, partial, full, size)
                        else:
                            wins[size-evidence[ident][3]] += 1
    check(not logged and not logs, "Unmatched observations")
    check(excluded == [r["window"] for r in receipt["irregular"]], "Irregular windows")
    print("Irregular grids", len(excluded), "regular", sum(counts.values()))
    for pair, n in sorted(counts.items()):
        print("Live / full", *pair, n)
    print("Breach windows by source", dict(breach_files))
    for cap in CAPS:
        for method in METHODS:
            c = totals[cap, method]
            print(cap, method, "resolved", c["correct"], "calls", c["calls"], "bytes", c["body"])
    print("Primary byte wins/ties/losses", sum(n for d, n in wins.items() if d > 0),
          wins[0], sum(n for d, n in wins.items() if d < 0))
    print("Primary reduction %.4f%%" % (100*(1-totals[16384, "timed_range"]["body"] /
                                            totals[16384, "span"]["body"])))
    if args.packets:
        packets(args.packets, evidence)


def write_csv(path, rows):
    with path.open("x", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(rows)


def packets(folder, evidence):
    # Enriched retrospective audit only. No method names or expected labels
    # appear in reviewer packets. Only the coordinator should see the key.
    folder.mkdir(parents=True, exist_ok=False)
    rng = random.Random(23122647)
    selected = [k for k, (t, _, full, _) in evidence.items() if judge(full, t) == NO]
    for i in range(3):
        controls = [k for k, (t, _, full, _) in evidence.items()
                    if judge(full, t) == YES and int(k[-3:]) % 3 == i]
        selected += rng.sample(sorted(controls), 8)
    rng.shuffle(selected)
    key = [["case", "original_id"]]
    for k, ident in enumerate(selected):
        key.append([f"R{k+1:03d}", ident])
    write_csv(folder/"coordinator-only.csv", key)
    for reviewer in ("A", "B"):
        target = folder/reviewer
        target.mkdir()
        for phase, index in (("1-available", 1), ("2-complete", 2)):
            cases = key[1:]
            rng.shuffle(cases)
            rows = [["case", "limit", "decision", "reason_and_minutes"] +
                    [f"minute_{j*5}" for j in range(48)]]
            for code, ident in cases:
                values = evidence[ident]
                rows.append([code, values[0], "", ""] +
                            ["?" if x is None else x for x in values[index]])
            write_csv(target/(phase+".csv"), rows)
    print("Blank review sheets created for", len(selected), "distinct cases per reviewer")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path,
                        default=Path("docs/research/timed-range/DriftWatch-evidence.zip"))
    parser.add_argument("--cache", type=Path, default=Path("artifacts")/("nab-"+REV))
    parser.add_argument("--packets", type=Path)
    audit(parser.parse_args())
