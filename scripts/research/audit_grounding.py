"""Offline controls on the frozen test set and optional independent annotation sheets.

No network, no model calls. Excludes the template's source text and identifiers
when comparing rules. A rule match does not establish semantic correctness.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from driftwatch.experiment.policy import policy_text  # noqa: E402
from driftwatch.runtime.acs import AssumptionCheckSpec  # noqa: E402
from driftwatch.runtime.grounding import ground_limit, scope_problem  # noqa: E402
from driftwatch.runtime.template_baseline import translate_template  # noqa: E402

CLASSES = {"explicit", "clarify", "comparative", "other_evidence", "not_assumption"}


def load(relative):
    with (ROOT / relative).open(encoding="utf8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def saved(group, method):
    return {r["assumption_id"]: r["state"]["spec"]
            for r in load(f"results/{group}/interpretations.jsonl") if r["method"] == method}


def operational(spec):
    metadata = {"spec_id", "assumption_id", "assumption_text", "origin", "interpretation_notes"}
    return None if not spec else json.dumps({k: v for k, v in spec.items() if k not in metadata}, sort_keys=True)


def controls(items):
    with (ROOT / "results/main/llm-recordings.jsonl").open(encoding="utf8") as stream:
        prompt = json.loads(next(stream))["messages"][-1]["content"]
    catalog = [dict(name=name, type=kind, labels=labels.split(", ")) for name, kind, labels in
               re.findall(r"- (\S+) \[(\w+)\] labels: ([^.]+)\.", prompt)]
    if not catalog:
        raise ValueError("Missing recorded catalogue")
    report = {"items": len(items)}
    for group, key in (("main", "context"), ("varied", "context_varied"), ("nobound", "context_no_bound")):
        baseline = {k: operational(v) for k, v in saved(group, "template").items()}
        same = Counter()
        for index, row in enumerate(items):
            for mode, text in (("original", row["text"]), ("neutral", "Text withheld."),
                               ("rotated", items[(index + 1) % len(items)]["text"])):
                spec = translate_template(assumption_id=row["assumption_id"], assumption_text=text,
                                          scope={"service": row["service"], "env": row["env"]},
                                          catalog=catalog, context=row[key] + "\n\n" + policy_text())
                same[mode] += operational(spec.to_dict() if spec else None) == baseline[row["assumption_id"]]
        if same["original"] != len(items):
            raise ValueError("Saved template decisions not reproduced")
        report[f"template_{group}"] = dict(same_as_saved=same,
                                            distinct_rules=len(set(baseline.values()) - {None}))
    for group, key in (("v4-main", "context"), ("v4-nobound", "context_no_bound")):
        specs = saved(group, "driftwatch-v4")
        counts = Counter()
        for row in items:
            raw = specs[row["assumption_id"]]
            if not raw:
                counts["no_original_draft"] += 1
                continue
            spec = AssumptionCheckSpec.from_dict(raw)
            try:
                issue = scope_problem(spec, row["service"], row["env"])
                if issue:
                    raise ValueError(issue)
                ground_limit(spec, row["text"], row[key])
            except ValueError:
                counts["needs_input"] += 1
            else:
                counts["eligible_for_review"] += 1
        report[group] = counts
    return report


def write_sheet(path, items, seed):
    rows = items.copy()
    random.Random(seed).shuffle(rows)
    with path.open("x", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["id", "passage", "source", "classification", "quantity", "limit_and_unit",
                         "required_evidence", "reason"])
        for row in rows:
            quote = row["quote"]
            if quote.lstrip().startswith(("=", "-", "+", "@")):
                quote = "'" + quote
            writer.writerow([row["assumption_id"], quote, row["sources"].split(";")[0], "", "", "", "", ""])


def score_sheets(paths, items):
    expected = {i["assumption_id"] for i in items}
    ratings = []
    for path in paths:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        values = {r["id"]: r["classification"].strip().lower() for r in rows}
        if len(rows) != len(expected) or set(values) != expected or not set(values.values()) <= CLASSES:
            raise ValueError(f"{path}: expected one complete classification per test item using {sorted(CLASSES)}")
        ratings.append(values)
    left, right = ratings
    disagreements = sorted(k for k in expected if left[k] != right[k])
    observed = 1 - len(disagreements) / len(expected)
    a, b = Counter(left.values()), Counter(right.values())
    chance = sum(a[c] * b[c] for c in CLASSES) / len(expected)**2
    return dict(raw_agreement=observed, cohen_kappa=(observed-chance)/(1-chance) if chance < 1 else None,
                needs_adjudication=disagreements, first=a, second=b)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheets", type=Path, help="New directory for two blank, independently shuffled forms")
    parser.add_argument("--compare", type=Path, nargs=2, help="Two completed sheets")
    args = parser.parse_args()
    items = load("data/benchmark/items-test.jsonl")
    if args.sheets:
        args.sheets.mkdir(parents=True, exist_ok=False)
        for i in (1, 2):
            write_sheet(args.sheets / f"reviewer_{i}.csv", items, 20261214 + i)
    results = score_sheets(args.compare, items) if args.compare else controls(items)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
