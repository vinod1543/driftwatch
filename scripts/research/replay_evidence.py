"""Post-hoc paired replay on frozen interpretations and original Prometheus history.

Never rescores generated text, tunes prompts or writes to the original study.
Use a disposable Prometheus copy containing the original timestamps.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from driftwatch.runtime.acs import AssumptionCheckSpec  # noqa: E402
from driftwatch.runtime.evaluator import evaluate  # noqa: E402
from driftwatch.runtime.grounding import monitoring_defaults  # noqa: E402
from driftwatch.runtime.prometheus import PrometheusSource  # noqa: E402


def records(group, stem):
    with (ROOT / "results" / group / (stem + ".jsonl")).open(encoding="utf8") as stream:
        for line in stream:
            yield json.loads(line)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:19090")
    parser.add_argument("--out", type=Path, help="Optional new JSON file, never overwritten")
    args = parser.parse_args()
    source = PrometheusSource(args.url)
    cache, report = {}, {}
    for group, method in (("main", "template"), ("v4-main", "driftwatch-v4")):
        specs = {r["assumption_id"]: r["state"]["spec"] for r in records(group, "interpretations")
                 if r["method"] == method}
        cases = [r for r in records(group, "results") if r["method"] == method
                 and r["truth"]["warranted_status"] != "AMBIGUOUS"]
        keys = {(r["assumption_id"], r["run_id"]) for r in cases}
        if not cases or len(keys) != len(cases):
            raise ValueError("Missing or duplicate cases")
        for legacy, normalise in ((True, False), (False, False), (True, True), (False, True)):
            name = f"{method}/v{1 if legacy else 2}/{'fixed' if normalise else 'original'}"
            counts, failures = Counter(), Counter()
            runs = set()
            for row in cases:
                raw = specs[row["assumption_id"]]
                status = "UNCERTAIN"
                if raw:
                    spec = AssumptionCheckSpec.from_dict(raw)
                    if normalise:
                        spec = monitoring_defaults(spec)
                    start, end = row["window_start"], row["window_end"]
                    # Share the exact same assessment interval across all methods.
                    spec = replace(spec, lookback_seconds=int(end - start), assumption_id="replay",
                                   spec_id="replay", assumption_text="replay", interpretation_notes="")
                    key = (legacy, spec.to_json(), end)
                    if key not in cache:
                        cache[key] = evaluate(spec, source, end, legacy_v1=legacy)
                    verdict = cache[key]
                    if verdict.reason.value == "QUERY_FAILED":
                        raise RuntimeError(verdict.detail)
                    status = verdict.status.value
                if legacy and not normalise and status != row["status"]:
                    raise ValueError(f"Original verdict not reproduced on {row['run_id']} / "
                                     f"{row['assumption_id']}. Check Prometheus history.")
                target = row["truth"]["warranted_status"]
                counts[f"{target}->{status}"] += 1
                runs.add(row["run_id"])
                if status != target and status != "UNCERTAIN":
                    failures[row["scenario_id"]] += 1
            decisive = sum(n for k, n in counts.items() if not k.endswith("->UNCERTAIN"))
            correct = sum(n for k, n in counts.items() if k.split("->")[0] == k.split("->")[1])
            report[name] = dict(cases=len(cases), recordings=len(runs), correct=correct, decisive=decisive,
                                wrong_decisive=failures.total(), errors_by_scenario=failures, matrix=counts)
            print(name, report[name], flush=True)
    if args.out:
        with args.out.open("x", encoding="utf8") as out:
            json.dump(report, out, indent=2, sort_keys=True)


if __name__ == "__main__":
    main()
