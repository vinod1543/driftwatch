"""Build a self-contained guide demo from validated CSVs, with no live data requests."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from scripts.research.recovery_inference import require


def read(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def verify(folder):
    rows = read(folder/"attempts.csv")
    summary = read(folder/"summary.csv")
    receipt = json.loads((folder/"receipt.json").read_text())
    require(len(rows) == receipt["attempts"], "Missing attempt")
    grouped = defaultdict(dict)
    for r in rows:
        key = (r["group"], r["source"], r["cap"], r["method"])
        require(r["window"] not in grouped[key], "Duplicate attempt")
        grouped[key][r["window"]] = r
        require(int(r["calls"]) <= 2 and int(r["body_bytes"]) <= int(r["cap"]), "Over budget")
        require(int(r["correct"]) == int(r["status"] == r["truth"] == r["evidence"]),
                "Incorrect scoring")
        require(r["status"] == "UNCERTAIN" or int(r["correct"]), "Unexpected wrong verdict")
    require(len(summary) == len(grouped), "Missing group")
    for s in summary:
        key = (s["group"], s["source"], s["cap"], s["method"])
        members = grouped[key]
        require(len(members) == int(s["eligible"]), "Denominator changed")
        for field in ("correct", "calls", "body_bytes", "wrong", "unsupported"):
            require(sum(int(r[field]) for r in members.values()) == int(s[field]), field)
        new = grouped[key[:3]+("timed_range",)]
        require(new.keys() == members.keys(), "Unpaired comparison")
        for k in members:
            require(new[k]["truth"] == members[k]["truth"], "Different references")
        if key[1:3] == ("prometheus", "16384") and key[-1] == "span":
            require(all(new[k]["correct"] == members[k]["correct"] == "1"
                        and int(new[k]["body_bytes"]) <= int(members[k]["body_bytes"])
                        for k in members), "Recheck primary parity claim")
    return [s for s in summary if int(s["cap"]) in (512, 1024, 4096, 16384)]


def render(local, public, destination):
    data = verify(local)+verify(public)
    masks = []
    attempts = read(public/"attempts.csv")
    for i, name in enumerate(("Scattered", "Continuous", "Periodic")):
        group = [r for r in attempts if r["cap"] == "16384" and int(r["window"][-3:]) % 3 == i]
        sums = [sum(int(r["body_bytes"]) for r in group if r["method"] == m)
                for m in ("timed_range", "span")]
        masks.append([name, len(group)//5, *sums])
    body = Path(__file__).with_name("timed_report.html").read_text(encoding="utf8")
    body = body.replace("__MASKS__", json.dumps(masks))
    destination.write_text(body.replace("__RESULTS__", json.dumps(data)), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("local", "public", "destination"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    render(args.local, args.public, args.destination)
