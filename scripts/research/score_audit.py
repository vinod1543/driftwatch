"""Score the author audit (protocol v5/v8) and prepare the blind re-audit.

Inputs:  data/benchmark/audit_sheet.csv (filled by the author; columns Q1..Q5),
         data/benchmark/judgements-select-v2.jsonl (both models' verdicts).
Outputs: data/benchmark/audit_report.json  agreement (raw %, Cohen's kappa) of the
             author vs each model per criterion, model-vs-model, and selection
             precision/recall on the audited sample;
         data/benchmark/audit_exclusions.txt  model-included candidates the author
             rejected (make_items.py drops them before any test scoring).

Mapping: Q1 own_system, Q2 ongoing_operation, Q3 observable, Q4 bound_recoverable,
Q5 family (T/L/E/N). Author inclusion = Q1-Q4 all yes and Q5 in {T, L, E}.

Usage:
  python scripts/research/score_audit.py                 # score the filled sheet
  python scripts/research/score_audit.py --retest OUT    # blind reshuffled re-audit sheet
  python scripts/research/score_audit.py --compare A B   # test-retest kappa of two filled sheets
"""

from __future__ import annotations

import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "data" / "benchmark"
QUESTIONS = {"Q1_own_system": "own_system", "Q2_running_system": "ongoing_operation",
             "Q3_visible_in_metrics": "observable", "Q4_expected_limit": "bound_recoverable"}
FAMILY = {"T": "THROUGHPUT", "L": "LATENCY", "E": "ERRORS", "N": "NONE"}
SEED = 20261117


def yes(value: str) -> bool | None:
    v = (value or "").strip().lower()
    return True if v in {"yes", "y", "1", "true"} else False if v in {"no", "n", "0", "false"} else None


def kappa(a: list, b: list) -> float | None:
    """Cohen's kappa for two raters over the same items (any categorical labels)."""

    pairs = [(x, y) for x, y in zip(a, b, strict=True) if x is not None and y is not None]
    if not pairs:
        return None
    labels = {x for p in pairs for x in p}
    n = len(pairs)
    po = sum(x == y for x, y in pairs) / n
    pe = sum((sum(x == lab for x, _ in pairs) / n) * (sum(y == lab for _, y in pairs) / n) for lab in labels)
    return None if pe == 1 else round((po - pe) / (1 - pe), 3)


def raw(a: list, b: list) -> float | None:
    pairs = [(x, y) for x, y in zip(a, b, strict=True) if x is not None and y is not None]
    return round(sum(x == y for x, y in pairs) / len(pairs), 3) if pairs else None


def read_sheet(path: Path) -> list[dict]:
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))
    return [r for r in rows if any((r.get(q) or "").strip() for q in QUESTIONS)]


def author_include(r: dict) -> bool | None:
    answers = [yes(r.get(q, "")) for q in QUESTIONS]
    fam = (r.get("Q5_type") or "").strip().upper()[:1]
    if None in answers or fam not in FAMILY:
        return None
    return all(answers) and fam != "N"


def score() -> int:
    rows = read_sheet(BENCH / "audit_sheet.csv")
    if not rows:
        print("audit_sheet.csv has no answers yet")
        return 1
    judged = {j["candidate_id"]: j for j in map(json.loads, (BENCH / "judgements-select-v2.jsonl").open(encoding="utf-8"))}
    rows = [r for r in rows if r["candidate_id"] in judged]
    report: dict = {"audited_items": len(rows), "criteria": {}}
    for q, key in QUESTIONS.items():
        human = [yes(r.get(q, "")) for r in rows]
        a = [judged[r["candidate_id"]]["A"].get(key) for r in rows]
        b = [judged[r["candidate_id"]]["B"].get(key) for r in rows]
        report["criteria"][q] = {"agree_A": raw(human, a), "kappa_A": kappa(human, a),
                                 "agree_B": raw(human, b), "kappa_B": kappa(human, b),
                                 "kappa_A_vs_B": kappa(a, b)}
    fam_h = [FAMILY.get((r.get("Q5_type") or "").strip().upper()[:1]) for r in rows]
    fam_a = [judged[r["candidate_id"]]["A"].get("family") for r in rows]
    report["criteria"]["Q5_type"] = {"agree_A": raw(fam_h, fam_a), "kappa_A": kappa(fam_h, fam_a)}

    def models_include(j: dict) -> bool:
        keys = ("own_system", "ongoing_operation", "observable", "generic_service_metric")
        return (all(j["A"].get(k) is True for k in keys) and all(j["B"].get(k) is True for k in keys)
                and j["A"].get("family") == j["B"].get("family") and j["A"].get("family") != "NONE")

    pairs = [(author_include(r), models_include(judged[r["candidate_id"]])) for r in rows]
    pairs = [(h, m) for h, m in pairs if h is not None]
    tp = sum(h and m for h, m in pairs)
    report["selection"] = {
        "compared": len(pairs),
        "precision": round(tp / sum(m for _, m in pairs), 3) if any(m for _, m in pairs) else None,
        "recall": round(tp / sum(h for h, _ in pairs), 3) if any(h for h, _ in pairs) else None,
        "kappa": kappa([h for h, _ in pairs], [m for _, m in pairs]),
    }
    excluded = sorted(r["candidate_id"] for r in rows
                      if author_include(r) is False and models_include(judged[r["candidate_id"]]))
    (BENCH / "audit_exclusions.txt").write_text("".join(c + "\n" for c in excluded), encoding="utf-8")
    report["excluded_by_author"] = len(excluded)
    (BENCH / "audit_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


def retest(out: Path) -> int:
    rows = list(csv.DictReader((BENCH / "audit_sheet.csv").open(encoding="utf-8-sig")))
    random.Random(SEED + 14).shuffle(rows)
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["candidate_id", "quote", *QUESTIONS, "Q5_type", "notes"])
        for r in rows:
            writer.writerow([r["candidate_id"], r["quote"], "", "", "", "", "", ""])
    print(f"blind re-audit sheet with {len(rows)} rows -> {out}")
    return 0


def compare(first: Path, second: Path) -> int:
    a = {r["candidate_id"]: r for r in read_sheet(first)}
    b = {r["candidate_id"]: r for r in read_sheet(second)}
    ids = sorted(set(a) & set(b))
    out = {}
    for q in [*QUESTIONS, "Q5_type"]:
        conv = (lambda v: (v or "").strip().upper()[:1]) if q == "Q5_type" else yes
        out[q] = {"agree": raw([conv(a[i].get(q)) for i in ids], [conv(b[i].get(q)) for i in ids]),
                  "kappa": kappa([conv(a[i].get(q)) for i in ids], [conv(b[i].get(q)) for i in ids])}
    print(json.dumps({"items": len(ids), "test_retest": out}, indent=2))
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--retest"]:
        raise SystemExit(retest(Path(args[1])))
    if args[:1] == ["--compare"]:
        raise SystemExit(compare(Path(args[1]), Path(args[2])))
    raise SystemExit(score())
