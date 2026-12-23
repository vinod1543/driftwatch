"""Compare archive policies on fixed inputs. Reference labels never enter the policy."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from driftwatch.runtime.acs import AssumptionCheckSpec  # noqa: E402
from driftwatch.runtime.archive import Archive  # noqa: E402
from driftwatch.runtime.evaluator import evaluate  # noqa: E402
from driftwatch.runtime.recovery import STRATEGIES, Replay, freeze, recover  # noqa: E402

LABELS = ("SUPPORTED", "CONTRADICTED", "UNCERTAIN")


def read_rows(path):
    rows = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        row = json.loads(line)
        key = row["id"]
        if not isinstance(key, str) or not key.strip() or key in rows:
            raise ValueError("Empty or duplicate case ID")
        rows[key] = row
    if not rows:
        raise ValueError("Empty file")
    return rows


def prepare(row):
    spec = AssumptionCheckSpec.from_dict(row["spec"])
    start = row["start"]
    step = spec.step_seconds
    size = spec.lookback_seconds // step + 1
    if type(start) not in (int, float) or not math.isfinite(start) or round(start, 3) != start:
        raise ValueError("Use a start time in Unix seconds with millisecond precision")

    def series(field):
        data = row[field]
        if not isinstance(data, list) or len(data) != size:
            raise ValueError(f"{field} length does not match the approved window")
        points = {}
        for i, value in enumerate(data):
            if value is None:
                continue
            if type(value) not in (float, int) or not math.isfinite(value):
                raise ValueError("Use finite numbers or null for missing evidence")
            points[round(start + i * step, 3)] = value + start if field == "stamps" else value
        return points

    live = Replay(series("values"), series("stamps"))
    at = round(start + spec.lookback_seconds, 3)
    frozen = freeze(spec, live, at)
    v2 = evaluate(spec, live, at).to_dict()
    return spec, frozen, v2


def run_case(case, url, max_calls, max_bytes, rotation):
    spec, frozen, v2 = case
    if "_snapshot" not in frozen:
        return {}
    methods = {}
    for name, initial in (("v2", v2), ("v3", frozen)):
        methods[name] = dict(status=initial["status"], reason=initial["reason"],
                             calls=0, body_bytes=0, stop="NO_LOOKUP")
    # Rotate execution order across cases to distribute cache effects.
    k = rotation % len(STRATEGIES)
    for strategy in STRATEGIES[k:] + STRATEGIES[:k]:
        archive = Archive(url, max_calls=max_calls, max_bytes=max_bytes)
        result = recover(spec, frozen, archive, strategy)
        methods[strategy] = {key: result[key] for key in (
            "status", "reason", "calls", "body_bytes", "stop", "elapsed_ms", "requests")}
    return methods


def validate_refs(refs, cases):
    if refs.keys() != cases.keys():
        raise ValueError("Reference and observation IDs must match exactly")
    for ref in refs.values():
        if (ref["telemetry"] not in LABELS or ref["ledger"] not in LABELS
                or type(ref["recoverable"]) is not bool
                or (ref["recoverable"] and ref["telemetry"] == "UNCERTAIN")):
            raise ValueError("Invalid independent reference")


def summarize(results, refs):
    ids = [i for i, m in results.items() if m]
    if not ids:
        raise ValueError("No eligible windows")
    summary = {}
    for method in results[ids[0]]:
        rows = [(results[i][method], refs[i]) for i in ids]
        definite = [(r, ref) for r, ref in rows if r["status"] != "UNCERTAIN"]
        matches = [(r, ref) for r, ref in definite if r["status"] == ref["telemetry"]]
        summary[method] = dict(
            eligible=len(ids), answered=len(definite), matches=len(matches),
            independently_recoverable=sum(ref["recoverable"] for _, ref in rows),
            matches_recoverable=sum(ref["recoverable"] for _, ref in matches),
            false_support=sum(r["status"] == "SUPPORTED" and ref["telemetry"] == "CONTRADICTED"
                              for r, ref in definite),
            false_contradiction=sum(r["status"] == "CONTRADICTED" and ref["telemetry"] == "SUPPORTED"
                                    for r, ref in definite),
            definite_on_uncertain=sum(ref["telemetry"] == "UNCERTAIN" for _, ref in definite),
            definite_on_irrecoverable=sum(not ref["recoverable"] for _, ref in definite),
            ledger_disagreements=sum(ref["ledger"] != "UNCERTAIN" and ref["ledger"] != r["status"]
                                     for r, ref in definite),
            calls=sum(r["calls"] for r, _ in rows), body_bytes=sum(r["body_bytes"] for r, _ in rows),
        )
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("windows", type=Path)
    parser.add_argument("--check-only", action="store_true", help="Check input eligibility offline")
    parser.add_argument("--references", type=Path)
    parser.add_argument("--archive-url")
    parser.add_argument("--max-calls", type=int)
    parser.add_argument("--max-bytes", type=int)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    cases = {key: prepare(row) for key, row in read_rows(args.windows).items()}
    if args.check_only:
        eligible = sum("_snapshot" in frozen for _, frozen, _ in cases.values())
        print(json.dumps(dict(windows=len(cases), eligible=eligible)))
        return
    if None in (args.references, args.archive_url, args.max_calls, args.max_bytes, args.out):
        parser.error("Supply references, archive URL, both limits and a new output path")
    if args.out.exists():
        parser.error("Refusing to overwrite an existing file")
    refs = read_rows(args.references)
    validate_refs(refs, cases)
    results = {key: run_case(case, args.archive_url, args.max_calls, args.max_bytes, index)
               for index, (key, case) in enumerate(cases.items())}
    summary = summarize(results, refs)
    report = dict(
        policy="recovery-v1", max_calls=args.max_calls, max_bytes=args.max_bytes, summary=summary,
        cases=[dict(id=i, initial_status=cases[i][1]["status"], initial_reason=cases[i][1]["reason"],
                    telemetry=refs[i]["telemetry"], ledger=refs[i]["ledger"],
                    reference_disagreement=refs[i]["ledger"] != refs[i]["telemetry"],
                    recoverable=refs[i]["recoverable"], methods=results[i]) for i in cases],
    )
    with args.out.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, allow_nan=False)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
