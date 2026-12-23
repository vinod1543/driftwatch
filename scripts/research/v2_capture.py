"""Independent of the study kit. Local SQLite workload for testing v2 only."""

import argparse
import hashlib
import json
import math
import sqlite3
import tempfile
import time
from contextlib import closing
from pathlib import Path

from scripts.research.adaptive_queue import fingerprint
from scripts.research.range_lab import fixture
from scripts.research.recovery_inference import require

# Fifteen polls. Capacity is four jobs per poll. Two disjoint service classes.
COUNTS = {
    "background": [2, 4, 1, 3, 6, 3, 4, 6, 5, 5, 1, 1, 2, 3, 1],
    "flash": [1, 2, 2, 16, 6, 5, 4, 5, 4, 2, 0, 0, 0, 3, 1],
    "periodic": [1, 12, 0, 0, 1, 13, 0, 0, 1, 12, 0, 0, 2, 1, 11],
    "late": [0, 2, 4, 4, 4, 3, 4, 3, 3, 3, 13, 5, 6, 4, 5],
}
MASK = [1, 3, 6, 7, 10, 13]


def version():
    files = ("adaptive_v2.py", "v2_capture.py")
    return fingerprint() | {p: hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()
                            for p in files}


def collect(out):
    require(not out.exists(), "Select a new output path")
    code = version()
    start = math.ceil(time.time())+2
    data = {k: [] for k in COUNTS}
    with tempfile.TemporaryDirectory() as d, closing(sqlite3.connect(Path(d)/"tasks.db")) as db:
        db.execute("CREATE TABLE backlog(name TEXT, priority INTEGER)")
        for slot in range(15):
            deadline = start+5*slot
            time.sleep(max(0, deadline-0.6-time.time()))
            for name, arrivals in COUNTS.items():
                count = arrivals[slot]
                db.executemany("INSERT INTO backlog VALUES (?,?)",
                               ((name, n % 2) for n in range(count)))
                done = db.execute("DELETE FROM backlog WHERE rowid IN "
                                  "(SELECT rowid FROM backlog WHERE name=? "
                                  "ORDER BY priority DESC, rowid LIMIT 4)", (name,)).rowcount
                db.commit()
                depth = db.execute("SELECT count(*) FROM backlog WHERE name=?", (name,)).fetchone()[0]
                stamp = time.time()
                require(deadline-1 < stamp <= deadline, "Missed a sample")
                data[name].append([count, done, depth, stamp-start])
    require(code == version(), "Policy or workload changed during recording")
    with out.open("x", encoding="utf-8") as f:
        json.dump(dict(start=start, events=data, code=code, sqlite=sqlite3.sqlite_version,
                       purpose="Local controlled software check only"), f, indent=2)


def read(path):
    capture = json.loads(path.read_text(encoding="utf-8"))
    require(capture["code"] == version() and capture["events"].keys() == COUNTS.keys(),
            "Recording or program version mismatch")
    for name, events in capture["events"].items():
        depth = 0
        for i, (expected, event) in enumerate(zip(COUNTS[name], events, strict=True)):
            count, done, recorded, raw = event
            require(count == expected and done == min(4, depth+count), "Invalid transaction count")
            depth += count-done
            require(depth == recorded and 5*i-1 < raw <= 5*i, "Invalid queue depth or clock")
        row, _ = fixture("C"*15, "C"*15, 4, 0.75)
        row.update(id=name, start=capture["start"])
        row["spec"].update(threshold=6, metric="pending_tasks", scope={"queue": name},
                           assumption_text="At most six jobs await processing")
        full = dict(values=[e[2] for e in events], stamps=[e[3] for e in events])
        for field in full:
            row[field] = [None if i in MASK else v for i, v in enumerate(full[field])]
        yield row, full


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    collect(parser.parse_args().output)
