"""Collect a local SQLite backlog fixture for software checks only."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sqlite3
import tempfile
import time
from contextlib import closing
from pathlib import Path

from scripts.research.range_lab import fixture

# Arrival counts before each 5-second poll. Each queue serves up to three jobs.
ARRIVALS = {
    "steady": [2, 3, 2, 3, 3, 4, 3, 2, 3, 3, 3, 1, 2],
    "burst": [0, 2, 3, 11, 4, 4, 3, 3, 3, 2, 0, 0, 0],
    "pulses": [0, 9, 0, 0, 1, 10, 0, 0, 0, 9, 0, 0, 0],
    "rising": [1, 0, 2, 2, 2, 3, 4, 7, 5, 6, 5, 5, 5],
}
MASK = [2, 4, 5, 8, 12]


def fingerprint():
    folder = Path(__file__).resolve().parent
    return {name: hashlib.sha256((folder/name).read_bytes()).hexdigest()
            for name in ("adaptive_recovery.py", "recovery_experimental.py", "recovery_range.py")}


def collect(destination):
    if destination.exists():
        raise ValueError("Choose a new recording path")
    start = math.ceil(time.time()) + 2
    version = fingerprint()
    with tempfile.TemporaryDirectory() as temp, closing(
        sqlite3.connect(Path(temp)/"jobs.sqlite")
    ) as db:
        db.execute("CREATE TABLE jobs(queue TEXT)")
        data = {name: [] for name in ARRIVALS}
        for i in range(13):
            deadline = start + 5*i
            time.sleep(max(0, deadline - 0.5 - time.time()))
            for name, counts in ARRIVALS.items():
                db.executemany("INSERT INTO jobs VALUES (?)", [(name,)]*counts[i])
                served = db.execute("DELETE FROM jobs WHERE rowid IN "
                                    "(SELECT rowid FROM jobs WHERE queue=? ORDER BY rowid LIMIT 3)",
                                    (name,)).rowcount
                db.commit()
                depth = db.execute("SELECT count(*) FROM jobs WHERE queue=?", (name,)).fetchone()[0]
                stamp = time.time()
                if not deadline-1 < stamp <= deadline:
                    raise RuntimeError("Missed sampling slot. Discard this engineering run.")
                data[name].append(dict(inserted=counts[i], served=served, depth=depth,
                                       stamp=stamp-start))
    if version != fingerprint():
        raise RuntimeError("Code changed during capture")
    with destination.open("x", encoding="utf-8") as f:
        json.dump(dict(purpose="Local SQLite engineering sample only", code=version, start=start,
                       mask=MASK, queues=data, sqlite=sqlite3.sqlite_version), f, indent=2)


def read_capture(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["code"] != fingerprint() or data["mask"] != MASK or data["queues"].keys() != ARRIVALS.keys():
        raise ValueError("Unexpected policy, mask or recording roster")
    for name, events in data["queues"].items():
        depth = 0
        for i, (count, event) in enumerate(zip(ARRIVALS[name], events, strict=True)):
            if (event["inserted"] != count or event["served"] != min(3, depth+count)
                    or not 5*i-1 < event["stamp"] <= 5*i):
                raise ValueError("Event ledger mismatch")
            depth += count-event["served"]
            if depth != event["depth"]:
                raise ValueError("Queue length disagrees with the ledger")
        row, _ = fixture("C"*13, "C"*13, 4, 0.75)
        row.update(id=name, start=data["start"])
        row["spec"].update(threshold=5, metric="sqlite_backlog", scope={"queue": name},
                           assumption_text="Queue depth stays at or below five jobs")
        full = dict(values=[e["depth"] for e in events], stamps=[e["stamp"] for e in events])
        for field in full:
            row[field] = [None if i in MASK else v for i, v in enumerate(full[field])]
        yield row, full


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    collect(parser.parse_args().out)
