"""Zero-call failure analysis of a finished benchmark stage (protocol v18, RQ3).

Reads <results-dir>/interpretations.jsonl and results.jsonl and prints:
  * translation outcome of DriftWatch per family (SPEC / NOT_CHECKABLE / INVALID / PROVIDER_ERROR)
  * the model's stated reason for each refusal (written to <results-dir>/refusals.csv for hand coding)
  * decisive errors of spec-based DriftWatch per scenario and per chosen rate window

Usage: python scripts/research/failure_analysis.py results/main [--items data/benchmark/items-test.jsonl]
It makes no model or network calls.
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(path: Path) -> list[dict]:
    rows = []
    for line in path.open(encoding="utf-8"):
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--items", type=Path, default=ROOT / "data/benchmark/items-test.jsonl")
    args = parser.parse_args()
    items = {i["assumption_id"]: i for i in read(args.items)}
    interp = {r["assumption_id"]: r["state"] for r in read(args.out / "interpretations.jsonl") if r["method"] == "driftwatch"}
    results = [r for r in read(args.out / "results.jsonl") if r["method"] == "driftwatch"]

    table: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for aid, state in interp.items():
        table[items[aid]["family"]][state.get("status", "?")] += 1
    print("== Translation outcome per family (items) ==")
    for fam, counts in sorted(table.items()):
        print(f"  {fam:11s} {dict(counts)}")
    total = collections.Counter(s for c in table.values() for s in c.elements())
    print(f"  {'ALL':11s} {dict(total)}")

    cases = collections.Counter(r["reason"].split(":")[0] for r in results)
    print("\n== DriftWatch case reasons ==")
    for reason, n in cases.most_common():
        print(f"  {reason:28s} {n}")

    path = args.out / "refusals.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["assumption_id", "family", "text", "model_reason", "refusal_reasonable_yes_no"])
        for aid, state in sorted(interp.items()):
            if state.get("status") == "NOT_CHECKABLE":
                writer.writerow([aid, items[aid]["family"], items[aid]["text"], state.get("reason", ""), ""])
    print(f"\nrefusal list for hand coding -> {path}")

    decisive = [r for r in results if r["status"] in ("SUPPORTED", "CONTRADICTED")]
    scored = [r for r in decisive if r["truth"]["warranted_status"] != "AMBIGUOUS"]  # as score.py
    wrong = [r for r in scored if r["status"] != r["truth"]["warranted_status"]]
    print(f"\n== Decisive answers: {len(decisive)} ({len(scored)} scored); wrong: {len(wrong)} ==")
    by_scenario = collections.Counter(r["scenario_id"] for r in wrong)
    for scenario, n in by_scenario.most_common():
        print(f"  {scenario:22s} {n}")

    windows: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for r in wrong:
        spec = (interp.get(r["assumption_id"]) or {}).get("spec") or {}
        windows[str(spec.get("rate_window_seconds", "?"))][r["scenario_id"]] += 1
    print("\n== Wrong decisive answers by the rate window the translator chose ==")
    for window, counts in sorted(windows.items()):
        print(f"  window {window:>5s}s  {dict(counts)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
