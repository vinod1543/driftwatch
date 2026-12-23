"""Pair identical inputs. Changes across budgets and wire formats are descriptive."""

import csv
import itertools
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
with (root/"attempts.csv").open(encoding="utf-8") as handle:
    data = list(csv.DictReader(handle))
protocol = json.loads(Path(__file__).with_name("protocol.json").read_bytes())
index = {}
for row in data:
    key = (row["archive"], row["wire"], int(row["call_cap"]), int(row["byte_cap"]),
           row["method"], row["window"])
    if key in index:
        raise ValueError("Duplicate attempt")
    index[key] = row
windows = sorted({k[-1] for k in index})
if len(windows) != 96 or len(index) != 18432:
    raise ValueError("Grid size changed")


def save(name, rows):
    with (root/name).open("x", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


comparisons, changes, examples = [], [], []
for loss, wire in itertools.product(protocol["archive"], protocol["wire"]):
    for calls, size in protocol["budgets"]:
        for baseline in protocol["methods"][1:]:
            pairs = [(index[loss, wire, calls, size, "adaptive_v2", w],
                      index[loss, wire, calls, size, baseline, w]) for w in windows]
            subset = [(a, b) for a, b in pairs if a["correct"] == b["correct"] == "1"]
            comparisons.append(dict(archive=loss, wire=wire, call_cap=calls, byte_cap=size,
                                    baseline=baseline, v2_only=sum(a["correct"] > b["correct"]
                                                                  for a, b in pairs),
                                    other_only=sum(a["correct"] < b["correct"] for a, b in pairs),
                                    both=len(subset),
                                    neither=sum(a["correct"] == b["correct"] == "0"
                                                for a, b in pairs),
                                    v2_bytes_both=sum(int(a["body_bytes"]) for a, _ in subset),
                                    other_bytes_both=sum(int(b["body_bytes"]) for _, b in subset)))
    for method in protocol["methods"]:
        transitions = []
        for calls in (2, 6):
            caps = sorted(b for c, b in protocol["budgets"] if c == calls)
            transitions.extend(("bytes", calls, lo, calls, hi)
                               for lo, hi in itertools.pairwise(caps))
        transitions.extend(("calls", 2, b, 6, b) for b in (400, 512, 640, 1024, 4096))
        if wire == "compact":
            transitions.extend(("spacing", c, b, c, b) for c, b in protocol["budgets"])
        for axis, c1, b1, c2, b2 in transitions:
            gains = losses = 0
            for w in windows:
                a = index[loss, wire, c1, b1, method, w]
                b = index[loss, "spaced" if axis == "spacing" else wire, c2, b2, method, w]
                gains += int(b["correct"] > a["correct"])
                if b["correct"] < a["correct"]:
                    losses += 1
                    if method == "adaptive_v2":
                        examples.append(dict(axis=axis, before=a, after=b))
            changes.append(dict(archive=loss, wire=wire, method=method, axis=axis, old_calls=c1,
                                old_bytes=b1, new_calls=c2, new_bytes=b2, gained=gains,
                                lost=losses, unchanged=len(windows)-gains-losses))

save("paired.csv", comparisons)
save("sensitivity.csv", changes)
(root/"counterexamples.json").write_text(json.dumps(examples, indent=2), encoding="utf-8")
print("Paired tables verified against", len(index), "unique attempt IDs.")
