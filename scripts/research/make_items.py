"""Build benchmark items from the selection (``items-v1``); fully mechanical and published.

Rules (protocol section 4):
* the ADR quote is used VERBATIM as the assumption text (never rewritten);
* an operator-context sentence states the testbed bound, identical in form for every
  item of a family; numeric originals are told the bound was rescaled;
* service mapping: ERRORS -> catalogue (the Sock Shop front-end returns HTTP 200 when
  catalogue fails, so its status codes cannot show the fault); THROUGHPUT ->
  front-end for WHOLE_SYSTEM_OR_API/OTHER subjects, catalogue for BACKEND_COMPONENT;
* environment prod;
* LATENCY -> front-end (the delay is injected on catalogue egress, so it appears in
  front-end response times; catalogue's own handler histogram does not include it);
* identical quotes (copied ADRs) are merged: one item, all sources listed;
* seeded split: DEV_SIZE items (stratified by family) for prompt checks, rest test.

Outputs (data/benchmark/): items-dev.jsonl, items-test.jsonl, adaptation_table.csv
Usage: python scripts/research/make_items.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "data" / "benchmark"
SEED, DEV_SIZE = 20261117, 5
# Predeclared phrasings of the SAME bound, in the varied forms operators and SRE
# documents use (units, fractions, error budgets). Fixed before any method is run;
# each item gets one phrasing chosen by the seed (condition "context_varied").
PHRASINGS = {
    "THROUGHPUT": [
        "receives at most 100 requests per second",
        "handles no more than 6,000 requests per minute",
        "stays under 360,000 requests an hour",
        "keeps peak load below 100 RPS",
        "must not exceed 100 req/s",
    ],
    "ERRORS": [
        "has at most 1% of its requests failing with a server error (HTTP 5xx)",
        "stays within an error budget of 1 failed request in 100",
        "keeps its 5xx rate no higher than 0.01",
        "succeeds (no HTTP 5xx) for at least 99% of requests",
        "keeps server errors under one percent of traffic",
    ],
    "LATENCY": [
        "keeps its 95th-percentile response time at or below 1 second",
        "answers 95% of requests within 1,000 ms",
        "has a p95 latency no higher than 1s",
        "responds in under one second for at least 95% of requests",
        "keeps p95 response time under 1000 milliseconds",
    ],
}
BOUNDS = {
    "THROUGHPUT": (100, "receives at most 100 requests per second"),
    "ERRORS": (0.01, "has at most 1% of its requests failing with a server error (HTTP 5xx)"),
    "LATENCY": (1.0, "keeps its 95th-percentile response time at or below 1 second"),
}


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def service_for(family: str, subject: str) -> str:
    if family == "ERRORS":
        return "catalogue"
    if family == "LATENCY":
        return "front-end"  # injected catalogue delay is visible in front-end response times
    return "catalogue" if subject == "BACKEND_COMPONENT" else "front-end"


def main() -> int:
    judged = {
        j["candidate_id"]: j
        for j in map(json.loads, (BENCH / "judgements-select-v2.jsonl").open(encoding="utf-8"))
    }
    excluded_path = BENCH / "audit_exclusions.txt"  # written by score_audit.py
    excluded = set(excluded_path.read_text(encoding="utf-8").split()) if excluded_path.exists() else set()
    included = [
        r for r in csv.DictReader((BENCH / "selection.csv").open(encoding="utf-8"))
        if r["decision"] == "INCLUDE" and r["candidate_id"] not in excluded
    ]
    if excluded:
        print(f"{len(excluded)} candidates excluded by the author audit")
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in included:
        groups[norm(row["quote"])].append(row)

    items, table = [], []
    for rows in groups.values():
        first = rows[0]
        family, subject = first["family"], first["subject"]
        sources = []
        for r in rows:
            j = judged[r["candidate_id"]]
            repo, path = j["key"].split("/", 1)
            owner, name = repo.split("--", 1)
            sources.append(f"https://github.com/{owner}/{name}/blob/{j['commit']}/{path}")
        assumption_id = "A" + hashlib.sha256(norm(first["quote"]).encode()).hexdigest()[:10]
        row = {
            "assumption_id": assumption_id,
            "candidate_ids": ";".join(r["candidate_id"] for r in rows),
            "family": family,
            "numeric_original": any(r["numeric_bound"] == "True" for r in rows),
            "quote": first["quote"],
            "sources": " ".join(sources),
        }
        if family not in BOUNDS:
            table.append({**row, "status": "DEFERRED_LATENCY" if family == "LATENCY" else "UNSUPPORTED_FAMILY"})
            continue
        service = service_for(family, subject)
        threshold, phrase = BOUNDS[family]
        scope = f"This assumption concerns the '{service}' service in the 'prod' environment."
        rescale = (" The ADR's own numeric bound is rescaled to this test environment."
                   if row["numeric_original"] else "")
        context = (f"{scope} For this assessment the operator reads the assumption as: it holds "
                   f"while the '{service}' service in 'prod' {phrase}.{rescale}")
        variant = random.Random(f"{SEED}:{assumption_id}").choice(PHRASINGS[family])
        context_varied = (f"{scope} For this assessment the operator reads the assumption as: it holds "
                          f"while the '{service}' service in 'prod' {variant}.{rescale}")
        items.append({
            **row, "text": first["quote"], "service": service, "env": "prod",
            "context": context, "context_varied": context_varied, "phrasing": variant,
            "context_no_bound": scope,
            "testbed_threshold": threshold, "upper": True,
        })

    rng = random.Random(SEED)
    by_family = defaultdict(list)
    for item in sorted(items, key=lambda i: i["assumption_id"]):
        by_family[item["family"]].append(item)
    dev_ids = set()
    families = sorted(by_family)
    quota = {f: max(1, round(DEV_SIZE * len(by_family[f]) / max(1, len(items)))) for f in families}
    for family in families:
        dev_ids.update(i["assumption_id"] for i in rng.sample(by_family[family], min(quota[family], len(by_family[family]))))
    for item in items:
        item["split"] = "dev" if item["assumption_id"] in dev_ids else "test"
        table.append({k: item[k] for k in ("assumption_id", "candidate_ids", "family", "numeric_original",
                                            "quote", "sources")}
                     | {"status": item["split"].upper(), "service": item["service"], "context": item["context"]})

    for split in ("dev", "test"):
        with (BENCH / f"items-{split}.jsonl").open("w", encoding="utf-8") as out:
            for item in items:
                if item["split"] == split:
                    out.write(json.dumps(item, ensure_ascii=False) + "\n")
    fields = ["assumption_id", "status", "family", "service", "numeric_original", "quote",
              "context", "sources", "candidate_ids"]
    with (BENCH / "adaptation_table.csv").open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(sorted(table, key=lambda r: (r["status"], r["family"], r["assumption_id"])))
    counts = defaultdict(int)
    for r in table:
        counts[(r["status"], r["family"])] += 1
    print(f"{len(included)} included candidates -> {len(groups)} unique quotes")
    for key in sorted(counts):
        print(f"  {key[0]:18s} {key[1]:12s} {counts[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
