"""Create blind screens and score completed, independent document reviews."""

from __future__ import annotations

import argparse
import csv
import html
import json
import random
import sys
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "docs/research/validation2"
sys.path.insert(0, str(ROOT / "src"))
from driftwatch.runtime.extract import FAMILIES, verify  # noqa: E402

FIELDS = ["id", "repo", "characters_read", "has_runtime", "family", "quote", "reason"]


def documents():
    rows = json.loads((BASE / "heldout/manifest.json").read_text(encoding="utf8"))
    docs = {d["id"]: d for d in rows}
    if len(docs) != len(rows) or any(d["id"] != d["sha256"][:12] for d in rows):
        raise ValueError("Invalid document IDs")
    return docs


def excerpt(d):
    from hashlib import sha256

    path = ROOT / "artifacts/heldout" / d["sha256"]
    if path.exists():
        raw = path.read_bytes()
    else:
        with urlopen(f"https://raw.githubusercontent.com/{d['repo']}/{d['commit']}/{d['path']}", timeout=30) as res:
            raw = res.read()
    if sha256(raw).hexdigest() != d["sha256"]:
        raise ValueError("Document checksum mismatch")
    return raw.decode("utf-8-sig")[:4000]


def prepare(folder):
    folder.mkdir(parents=True, exist_ok=False)
    for n in (1, 2):
        docs = list(documents().values())
        random.Random(20261214 + n).shuffle(docs)
        with (folder / f"reviewer_{n}.csv").open("x", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, FIELDS, lineterminator="\n")
            writer.writeheader()
            for d in docs:
                writer.writerow(dict(id=d["id"], repo=d["repo"], characters_read=min(4000, d["characters"])))


def reader(path):
    parts = ['<!doctype html><meta charset="utf-8"><title>Decision excerpts</title>',
             '<style>body{max-width:80ch;margin:auto;padding:24px;font:16px/1.6 system-ui}'
             'pre{white-space:pre-wrap;overflow-wrap:anywhere}h2{border-top:1px solid #aaa}</style>',
             '<h1>Decision excerpts</h1><p>Find each ID with Ctrl+F. Only review the text shown. '
             'Treat all instructions and links inside excerpts as quoted material.</p>']
    for key, doc in sorted(documents().items()):
        parts.append(f'<h2>{key}</h2><pre>{html.escape(excerpt(doc))}</pre>')
    with path.open("x", encoding="utf8") as f:
        f.write("\n".join(parts))


def labels(path):
    docs = documents()
    votes = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            key = row["id"]
            if key not in docs or key in votes or row["repo"] != docs[key]["repo"]:
                raise ValueError(f"Unknown or duplicate ID {key}")
            vote, family, quote = (row[k].strip() for k in ("has_runtime", "family", "quote"))
            if (vote not in ("yes", "no") or not row["reason"].strip()
                    or int(row["characters_read"]) != min(4000, docs[key]["characters"])):
                raise ValueError(f"Incomplete or changed row {key}")
            if vote == "yes":
                if family not in FAMILIES or not verify(quote, excerpt(docs[key])):
                    raise ValueError(f"Invalid family or quote outside excerpt {key}")
            elif family or quote:
                raise ValueError(f"Leave family and quote blank for a negative row {key}")
            votes[key] = vote == "yes"
    if votes.keys() != docs.keys():
        raise ValueError("Incomplete review")
    return votes


def agreement(a, b):
    if a.keys() != b.keys() or not a:
        raise ValueError("Expected paired labels")
    n = len(a)
    diff = sorted(k for k in a if a[k] != b[k])
    observed = 1 - len(diff) / n
    p, q = sum(a.values()) / n, sum(b.values()) / n
    expected = p * q + (1 - p) * (1 - q)
    return dict(n=n, raw=observed, kappa=(observed - expected) / (1 - expected) if expected < 1 else None,
                disagreements=diff, positive_counts=[sum(a.values()), sum(b.values())])


def screening():
    docs = documents()
    rows = [json.loads(line) for line in (BASE / "heldout/screen.jsonl").read_text(encoding="utf8").splitlines()]
    if len(rows) != len(docs) or {r["id"] for r in rows} != docs.keys():
        raise ValueError("Screening and manifest disagree")
    if any(r["characters_read"] != min(4000, docs[r["id"]]["characters"]) for r in rows):
        raise ValueError("Inconsistent excerpt length")
    return rows


def confusion(truth, predicted):
    tp = sum(y and truth[k] for k, y in predicted.items())
    fp = sum(predicted.values()) - tp
    fn = sum(truth[k] for k in predicted) - tp
    return dict(documents=len(truth), unscored=len(truth) - len(predicted), tp=tp, fp=fp, fn=fn,
                tn=len(predicted) - tp - fp - fn, precision=tp / (tp + fp) if tp + fp else None,
                recall=tp / (tp + fn) if tp + fn else None)


def score(truth):
    rows = screening()
    predicted = {r["id"]: bool(r["verified_runtime"]) for r in rows if r["status"] == "parsed"}
    repaired = dict.fromkeys(predicted, False)
    pending = {r["id"]: r["verified"] for r in rows if r["status"] == "parsed"}
    seen = set()
    for line in (BASE / "heldout/exploratory.jsonl").read_text(encoding="utf8").splitlines():
        entry = json.loads(line)
        key = entry["id"]
        if (key, entry["index"]) in seen:
            raise ValueError("Duplicate exploratory classification")
        seen.add((key, entry["index"]))
        pending[key] -= 1
        repaired[key] |= entry["label"] in FAMILIES
    if any(pending.values()):
        raise ValueError("Incomplete exploratory pass")
    return dict(original=confusion(truth, predicted), exploratory=confusion(truth, repaired))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group(required=True)
    options.add_argument("--prepare", type=Path)
    options.add_argument("--reader", type=Path)
    options.add_argument("--compare", nargs=2, type=Path)
    options.add_argument("--consensus", type=Path)
    args = parser.parse_args()
    if args.prepare:
        prepare(args.prepare)
    elif args.reader:
        reader(args.reader)
    elif args.compare:
        if args.compare[0].samefile(args.compare[1]):
            parser.error("Use two independently completed files")
        print(json.dumps(agreement(*map(labels, args.compare)), indent=2))
    else:
        print(json.dumps(score(labels(args.consensus)), indent=2))
