"""Benchmark runner (``runner-v1``): items x scenario runs x methods -> results.

Inputs
  items.jsonl   adapted assumptions: assumption_id, text, service, env, context,
                testbed_threshold, upper (true for upper bounds), family
  run dirs      produced by testbed/scenarios/controller.py

Case window: starts at the first second with in-scope completed requests in the
load generator's own records and lasts the scenario's ``window_seconds``. The
assessment time is the window end. Evaluation queries Prometheus after the fact
but never past the assessment time; Prometheus does not backfill, so this equals
the evidence that existed then.

Outputs (resumable): <out>/interpretations.jsonl, <out>/results.jsonl
"""

from __future__ import annotations

import csv
import dataclasses
import gzip
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from ..jsonl_tail import repair_tail
from .methods import Case, Item, ProviderUnavailable, dumps
from .policy import REFERENCE, policy_text
from .truth import derive, derive_latency, derive_ratio

TARGET_FILES = ("prod", "staging")
MAX_LOAD_GAP_SECONDS = 5  # every scenario sends load continuously


def load_items(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.open(encoding="utf-8") if line.strip()]


def target_scopes(targets_dir: Path) -> dict[str, dict[str, str]]:
    """Scrape target -> its {service, env} labels, from the committed target files."""

    mapping = {}
    for name in TARGET_FILES:
        for group in json.loads((targets_dir / f"{name}.json").read_text(encoding="utf-8")):
            for target in group["targets"]:
                mapping[target] = dict(group["labels"])
    return mapping


class Run:
    def __init__(self, run_dir: Path) -> None:
        self.dir = run_dir
        self.manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        codes = self.manifest.get("k6_exit_codes") or {}
        if not codes or any(code != 0 for code in codes.values()):
            raise ValueError(f"{run_dir.name}: load generator did not complete ({codes}); not scorable")
        self.actions = json.loads((run_dir / "actions.json").read_text(encoding="utf-8"))
        self.spec = self.manifest["scenario"]
        # Per-second request counts by request START time (= load actually sent), from
        # the per-request ledger (testbed/scenarios/ledger.py). Completion-time counts
        # bunch after stalls and would create spurious peaks.
        self.truth = {}
        self.server_errors: dict[str, dict[int, float]] = {}
        self.failures: dict[str, dict[int, float]] = {}
        self.durations: dict[str, dict[int, list[float]]] = {}
        for load in self.spec["loads"]:
            ledger = run_dir / f"ledger-{load['name']}.csv.gz"
            if not ledger.exists():
                raise FileNotFoundError(f"{ledger} missing; run testbed/scenarios/ledger.py first")
            counts: dict[int, float] = {}
            server_errors: dict[int, float] = {}
            failures: dict[int, float] = {}
            durations: dict[int, list[float]] = {}
            with gzip.open(ledger, "rt", encoding="utf-8") as handle:
                for row in csv.DictReader(handle):
                    second = int((int(row["unix_ms"]) - float(row["duration_ms"])) // 1000)
                    status = int(row["status"])
                    counts[second] = counts.get(second, 0.0) + 1.0
                    durations.setdefault(second, []).append(float(row["duration_ms"]) / 1000.0)
                    if status >= 500:
                        server_errors[second] = server_errors.get(second, 0.0) + 1.0
                    if status >= 500 or status == 0:
                        failures[second] = failures.get(second, 0.0) + 1.0
            self.truth[load["name"]] = counts
            self.server_errors[load["name"]] = server_errors
            self.failures[load["name"]] = failures
            self.durations[load["name"]] = durations

    @property
    def run_id(self) -> str:
        return self.manifest["run_id"]

    def in_scope_loads(self, service: str, env: str) -> list[str]:
        scope = {"service": service, "env": env}
        return [load["name"] for load in self.spec["loads"] if scope in load.get("scopes", [])]

    def case_for(
        self,
        item: Mapping[str, Any],
        scopes_by_target: Mapping[str, Mapping[str, str]],
        reference: Mapping[str, float] = REFERENCE,
        no_bound: bool = False,
    ):
        # A case exists only when the scenario was designed for the item's family.
        if self.spec.get("family") != item.get("family"):
            return None
        loads = self.in_scope_loads(item["service"], item["env"])
        if not loads:
            return None
        active = [s for name in loads for s, c in self.truth[name].items() if c > 0]
        start = min(active)
        width = int(self.spec["window_seconds"])
        counts = [sum(self.truth[name].get(start + i, 0.0) for name in loads) for i in range(width)]
        pattern = "".join("0" if c == 0 else "1" for c in counts).strip("0")  # internal gaps only
        longest_gap = max((len(g) for g in pattern.split("1")), default=0)
        if longest_gap > MAX_LOAD_GAP_SECONDS:
            raise ValueError(f"{self.run_id}: {longest_gap}s without sent requests (host sleep?); not scorable")
        scope = {"service": item["service"], "env": item["env"]}
        # Targets are restored only after the load ends, so a withdrawal lasts to the
        # end of the window (robust to the ~1 s Docker VM / host clock offset).
        unobserved = [
            (a["applied_unix"], float(start + width + 1))
            for a in self.actions
            if a["action"] == "withdraw" and dict(scopes_by_target.get(a["target"], {})) == scope
        ]
        if item.get("family") == "LATENCY":
            truth = derive_latency(
                durations=[[d for n in loads for d in self.durations[n].get(start + i, [])] for i in range(width)],
                window_start=start,
                threshold=float(item["testbed_threshold"]),
                unobserved=unobserved,
                reference=reference,
            )
        elif item.get("family") == "ERRORS":
            def per_second(table):
                return [sum(table[n].get(start + i, 0.0) for n in loads) for i in range(width)]

            truth = derive_ratio(
                server_errors=per_second(self.server_errors),
                all_failures=per_second(self.failures),
                totals=counts,
                window_start=start,
                threshold=float(item["testbed_threshold"]),
                unobserved=unobserved,
                reference=reference,
            )
        else:
            truth = derive(
                counts=counts,
                window_start=start,
                threshold=float(item["testbed_threshold"]),
                upper=bool(item.get("upper", True)),
                unobserved=unobserved,
                reference=reference,
            )
        if no_bound:
            # Without an operator-defined bound the claim is not operationalised, so the
            # only warranted answer is UNCERTAIN (scenario truth is kept for reference).
            truth = dataclasses.replace(truth, warranted_status="UNCERTAIN")
        case = Case(self.run_id, self.spec["scenario_id"], float(start), float(start + width))
        return case, truth


def _done(path: Path, key_fields: Sequence[str]) -> set[tuple]:
    if not path.exists():
        return set()
    done = set()
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            try:
                record = json.loads(line)
                done.add(tuple(record[k] for k in key_fields))
            except (ValueError, KeyError):  # torn last line after a hard stop: redo that case
                continue
    return done


def run_benchmark(
    *,
    items: Iterable[Mapping[str, Any]],
    runs: Iterable[Run],
    methods: Iterable[Any],
    scopes_by_target: Mapping[str, Mapping[str, str]],
    out_dir: Path,
    reference: Mapping[str, float] = REFERENCE,
    context_field: str = "context",
    log=print,
) -> None:
    """Use a separate ``out_dir`` per (context_field, reference) condition."""

    out_dir.mkdir(parents=True, exist_ok=True)
    interp_path, results_path = out_dir / "interpretations.jsonl", out_dir / "results.jsonl"
    items, runs, methods = list(items), list(runs), list(methods)
    for path in (interp_path, results_path):
        fixed = repair_tail(path)  # a hard stop may have torn the last line
        if fixed != "ok":
            log(f"{path.name}: {fixed} after an interrupted write")
    interpretations: dict[tuple[str, str], dict] = {}
    if interp_path.exists():
        with interp_path.open(encoding="utf-8") as saved:
            for line in saved:
                try:
                    record = json.loads(line)
                    interpretations[(record["method"], record["assumption_id"])] = record["state"]
                except (ValueError, KeyError):  # torn last line: that interpretation is redone
                    continue
    done = _done(results_path, ("method", "assumption_id", "run_id"))
    skipped: set[str] = set()
    case_cache: dict[tuple[str, str], object] = {}

    with interp_path.open("a", encoding="utf-8") as interp_out, results_path.open("a", encoding="utf-8") as out:
        for method in methods:
            for raw in items:
                # Every method gets the same operator context plus the same policy text
                # that defines the reference, so no method relies on hidden grader rules.
                context = "\n\n".join(x for x in (raw.get(context_field, ""), policy_text(reference)) if x)
                item = Item(raw["assumption_id"], raw["text"], raw["service"], raw["env"], context)
                owner = getattr(method, "interpretation_key", method.name)
                key = (owner, item.assumption_id)
                if key not in interpretations:
                    try:
                        state = method.prepare(item)
                    except ProviderUnavailable as exc:
                        log(f"provider unavailable ({exc}); nothing recorded for {item.assumption_id}")
                        raise
                    interpretations[key] = state
                    interp_out.write(dumps({"method": owner, "assumption_id": item.assumption_id,
                                            "state": state}) + "\n")
                    interp_out.flush()
                for run in runs:
                    if (method.name, item.assumption_id, run.run_id) in done:
                        continue
                    try:
                        cache_key = (run.run_id, item.assumption_id)
                        if cache_key not in case_cache:
                            case_cache[cache_key] = run.case_for(
                                raw, scopes_by_target, reference, no_bound=context_field == "context_no_bound"
                            )
                        built = case_cache[cache_key]
                    except ValueError as exc:  # unscorable run (e.g. load gap): skip, never crash
                        if run.run_id not in skipped:
                            skipped.add(run.run_id)
                            log(f"  skipping run: {exc}")
                        continue
                    if built is None:
                        continue
                    case, truth = built
                    try:
                        assessment = method.assess(item, interpretations[key], case)
                    except ProviderUnavailable as exc:
                        log(f"provider unavailable ({exc}); nothing recorded for this case")
                        raise
                    out.write(dumps({
                        "method": method.name,
                        "assumption_id": item.assumption_id,
                        "family": raw.get("family"),
                        "condition": context_field,
                        "reference": dict(reference),
                        "run_id": run.run_id,
                        "scenario_id": case.scenario_id,
                        "window_start": case.window_start,
                        "window_end": case.window_end,
                        "truth": asdict(truth),
                        "status": assessment.status,
                        "reason": assessment.reason,
                        "detail": assessment.detail,
                    }) + "\n")
                    out.flush()
            log(f"  {method.name}: done")
