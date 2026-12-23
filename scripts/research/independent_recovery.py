"""Offline study coordinator. Only 'run' makes HTTP requests, to operator-supplied archives."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
import secrets
import time
from collections import Counter
from pathlib import Path

from compare_recovery import LABELS, ROOT, prepare, read_rows
from recovery_inference import PRIMARY, aggregate, agreement, check_evidence, require

from driftwatch.runtime.acs import AssumptionCheckSpec
from driftwatch.runtime.archive import Archive
from driftwatch.runtime.promql import build_query, freshness_query
from driftwatch.runtime.recovery import STRATEGIES, recover

HERE = Path(__file__).resolve().parent
METHODS = [*PRIMARY, *STRATEGIES, "v3"]
FIELDS = ("telemetry", "ledger", "recoverable")
ROLES = ("operator", "reviewer_a", "reviewer_b", "adjudicator")


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(path, obj):
    payload = json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2)
    with path.open("x", encoding="utf8") as f:
        f.write(payload + "\n")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def seal(path, obj):
    value = digest(canonical(obj).encode())
    save(path, dict(sha256=value, record=obj))
    return value


def unseal(path):
    wrapper = read(path)
    require(wrapper["sha256"] == digest(canonical(wrapper["record"]).encode()), f"Modified {path.name}")
    return wrapper["record"], wrapper["sha256"]


def sources():
    paths = [HERE / n for n in ("independent_recovery.py", "recovery_inference.py",
                                 "compare_recovery.py", "collect_replication.py", "blind_review.html")]
    paths += [ROOT / "src/driftwatch/runtime" / f"{n}.py" for n in
              ("acs", "evaluator", "gap_analysis", "promql", "archive", "recovery")]
    paths.append(ROOT / "src/driftwatch/domain.py")
    return {p.name: digest(p.read_bytes()) for p in paths}


def text_field(value):
    return isinstance(value, str) and bool(value.strip())


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}", value)


def validate_plan(plan):
    for k in ("study", "population", "sampling", "budget_rationale", "safety_rule",
              "effect_floor", "stopping_rule", "provenance", "protocol_reference"):
        require(text_field(plan[k]), f"Complete {k}")
    roles = [plan[k] for k in ROLES]
    require(all(identifier(r) for r in roles) and len({r.casefold() for r in roles}) == 4,
            "Use four distinct role codes for the operator, two reviewers and adjudicator")
    require(plan["mode"] in ("rehearsal", "prospective"), "Specify mode")
    require(plan.get("intake") in ("collector", "external"), "Specify collector or external intake")
    require(type(plan["seed"]) is int, "Specify an integer randomization seed")
    require(plan["budgets"], "No budget")
    for budget in plan["budgets"]:
        require(set(budget) == {"max_calls", "max_bytes"}, "Unexpected budget field")
        Archive("http://localhost", **budget)
    require(len(set(map(canonical, plan["budgets"]))) == len(plan["budgets"]), "Duplicate budgets")
    ids, blocks, deployments, keys = set(), set(), {}, set()
    for row in plan["cases"]:
        require(all(identifier(row[k]) for k in ("id", "block", "deployment")), "Use coded IDs")
        require(row["id"] not in ids, "Duplicate ID")
        ids.add(row["id"])
        blocks.add(row["block"])
        site = row["deployment"].casefold()
        require(deployments.setdefault(site, row["block"]) == row["block"],
                "A deployment may not count as two independent blocks")
        require(text_field(row["source_decision"]), "Missing source decision")
        spec = AssumptionCheckSpec.from_dict(row["spec"])
        if plan["intake"] == "collector":
            require(type(plan["settle_seconds"]) in (int, float) and
                    0 <= plan["settle_seconds"] < spec.step_seconds, "Invalid sampling delay")
        if plan["mode"] == "prospective" or plan["intake"] == "collector":
            require(all(identifier(row.get(k)) for k in ("live_source", "witness_source", "ledger_source",
                                                      "archive_snapshot")), "Supply distinct coded source IDs")
        require(spec.lookback_seconds // spec.step_seconds + 1 <= 4096, "Oversized grid")
        require(spec.lookback_seconds % spec.step_seconds == 0, "Use whole grid intervals")
        require(type(row["start"]) in (float, int) and math.isfinite(row["start"])
                and row["start"] == round(row["start"], 3), "Invalid start timestamp")
        key = (site, row["start"], build_query(spec), spec.lookback_seconds, spec.step_seconds)
        require(key not in keys, "Repeated measurement window")
        keys.add(key)
    require(type(plan["block_count"]) is int and 1 <= len(blocks) == plan["block_count"] <= 500,
            "Predeclared independent block count does not match roster")
    require(len({s.casefold() for s in blocks}) == len(blocks), "Ambiguous block IDs")


def lock(folder, plan_file):
    plan = read(plan_file)
    validate_plan(plan)
    now = time.time()
    if plan["mode"] == "prospective":
        require(all(c["start"] > now for c in plan["cases"]), "Prospective windows must start after lock")
    plan.update(methods=METHODS, locked_at=now, sources=sources())
    folder.mkdir(parents=True, exist_ok=False)
    return seal(folder / "lock.json", plan)


def locked(folder):
    plan, key = unseal(folder / "lock.json")
    require(plan["sources"] == sources(), "Runner changed since lock")
    validate_plan(plan)
    return plan, key


def validate_input(c, r):
    require(r["id"] == c["id"] and r["start"] == c["start"] and r["spec"] == c["spec"]
            and r["deployment"] == c["deployment"], "Case, deployment, clock or specification mismatch")
    spec, frozen, _ = prepare(r)
    n = spec.lookback_seconds // spec.step_seconds + 1
    for k in ("witness", "ledger"):
        series = r[k]
        require(text_field(series["source"]) and isinstance(series["values"], list)
                and len(series["values"]) == n, "Missing reference provenance or wrong series length")
        for v in series["values"]:
            require(v is None or (type(v) in (int, float) and math.isfinite(v)), "Invalid reference observation")
    prepare(dict(r, values=r["witness"]["values"], stamps=r["witness"]["stamps"]))
    require(all(text_field(r[k]) for k in ("live_source", "archive_snapshot")), "Missing source identity")
    labels = [r["live_source"], r["archive_snapshot"], r["witness"]["source"], r["ledger"]["source"]]
    require(len({s.strip().casefold() for s in labels}) == 4, "Distinct evidence sources required")
    if "live_source" in c:
        require(labels == [c["live_source"], c["archive_snapshot"], c["witness_source"], c["ledger_source"]],
                "Evidence sources differ from the locked roster")
    require(spec.assumption_id and spec.spec_id, "Missing approved version")
    return spec, frozen


def reference_snapshot(url, spec, start):
    store = Archive(url, max_calls=2, max_bytes=2**20)
    values, stamps = store.pair((build_query(spec), freshness_query(spec)), start,
                                start + spec.lookback_seconds, spec.step_seconds)
    grid = [round(start + i, 3) for i in range(0, spec.lookback_seconds + 1, spec.step_seconds)]
    return dict(values=[values.get(t) for t in grid],
                stamps=[stamps[t] - start if t in stamps else None for t in grid])


def attempt(spec, frozen, row, url, method, budget):
    if method == "v3" or "_snapshot" not in frozen:
        r = dict(status=frozen["status"], reason=frozen["reason"], calls=0, body_bytes=0,
                 stop="NO_LOOKUP", requests=[], recovered=[])
    else:
        r = recover(spec, frozen, Archive(url, **budget), method)
    require(r["calls"] <= budget["max_calls"] and r["body_bytes"] <= budget["max_bytes"],
            "Budget exceeded")
    r["warranted"] = check_evidence(row, r) if frozen.get("grid") else "UNCERTAIN"
    return r


def run(folder, inputs, endpoints):
    plan, key = locked(folder)
    if plan["intake"] == "collector":
        capture, receipt = unseal(folder / "collection.json")
        joined, _ = unseal(folder / "join.json")
        require(capture["lock"] == key and capture["endpoints"] == digest(endpoints.read_bytes())
                and joined["collection"] == receipt and joined["inputs"] == digest(inputs.read_bytes())
                and capture["log"] == digest((folder / "collection.jsonl").read_bytes()),
                "The collector inputs or endpoints changed")
    rows, config = read_rows(inputs), read(endpoints)
    require(rows.keys() == {r["id"] for r in plan["cases"]}, "Roster and observation IDs must match")
    prepared = {}
    fingerprints = set()
    for c in plan["cases"]:
        row = rows[c["id"]]
        spec, frozen = validate_input(c, row)
        entry_id = row["archive_snapshot"]
        fingerprint = (entry_id, c["start"], build_query(spec),
                       spec.lookback_seconds, spec.step_seconds)
        require(fingerprint not in fingerprints, "Same archive window repeated")
        fingerprints.add(fingerprint)
        if plan["mode"] == "prospective":
            require(c["start"] + spec.lookback_seconds < time.time(), "Wait for all windows to finish")
        entry = config[entry_id]
        require(entry["deployment"] == c["deployment"], "Wrong archive deployment")
        Archive(entry["archive"], max_calls=2, max_bytes=1024, live=entry["live"])
        prepared[c["id"]] = (spec, frozen, entry["archive"])
    out = folder / "private"
    out.mkdir(exist_ok=False)
    schedule = [(i, b, m) for i in sorted(rows) for b in range(len(plan["budgets"])) for m in METHODS]
    random.Random(plan["seed"]).shuffle(schedule)
    seal(out / "schedule.json", dict(lock=key, order=schedule, inputs_sha256=digest(inputs.read_bytes())))
    results = {i: [{} for _ in plan["budgets"]] for i in rows}
    with (out / "attempts.jsonl").open("x", encoding="utf8") as log:
        for i, b, m in schedule:
            spec, frozen, url = prepared[i]
            result = attempt(spec, frozen, rows[i], url, m, plan["budgets"][b])
            results[i][b][m] = result
            log.write(canonical(dict(case=i, budget=b, method=m, result=result)) + "\n")
            log.flush()
    packets = {}
    for c in plan["cases"]:
        i = c["id"]
        r = rows[i]
        spec, frozen, url = prepared[i]
        archive = reference_snapshot(url, spec, c["start"])
        for methods in results[i]:
            for result in methods.values():
                for t, v, s in result["recovered"]:
                    j = round((t-c["start"]) / spec.step_seconds)
                    require(archive["values"][j] == v and archive["stamps"][j] == s-c["start"],
                            "Archive changed between lookup and verification")
        fields = ("metric", "unit", "scope", "aggregation", "threshold", "comparator", "min_coverage",
                  "step_seconds", "max_staleness_seconds", "persistence_seconds", "rate_window_seconds",
                  "lookback_seconds", "quantile", "error_label", "error_regex", "assumption_text")
        packets[i] = dict(rule={k: spec.to_dict()[k] for k in fields}, query=build_query(spec),
                          live=dict(values=r["values"], stamps=r["stamps"]), archive=archive,
                          witness={k: r["witness"][k] for k in ("values", "stamps")},
                          ledger=dict(values=r["ledger"]["values"]))
    mapping = {}
    for role in ("reviewer_a", "reviewer_b"):
        order = list(rows)
        secrets.SystemRandom().shuffle(order)
        mapping[role] = {secrets.token_hex(8): i for i in order}
    sources_by_case = {i: dict(live=r["live_source"], archive=r["archive_snapshot"],
                               witness=r["witness"]["source"], ledger=r["ledger"]["source"])
                       for i, r in rows.items()}
    code = seal(out / "measurement.json", dict(lock=key, cases=results, packets=packets, mapping=mapping,
                provenance=sources_by_case,
                schedule=digest((out / "schedule.json").read_bytes()), log=digest((out / "attempts.jsonl").read_bytes())))
    for role in mapping:
        make_packet(folder, role, plan[role], code,
                    {token: packets[i] for token, i in mapping[role].items()})
    return code


def make_packet(folder, role, reviewer, code, items):
    data = dict(reviewer=reviewer, study=code, items=items)
    template = (HERE / "blind_review.html").read_text(encoding="utf8")
    payload = canonical(data).replace("<", "\\u003c")
    with (folder / (role + ".html")).open("x", encoding="utf8") as out:
        out.write(template.replace("/*PACKET*/null", payload))


def measurement(folder):
    plan, key = locked(folder)
    trial, code = unseal(folder / "private/measurement.json")
    require(trial["lock"] == key, "Study lock mismatch")
    for part, f in (("schedule", "schedule.json"), ("log", "attempts.jsonl")):
        require(trial[part] == digest((folder / "private" / f).read_bytes()), "Audit trail changed")
    return plan, trial, code


def ratings(path, reviewer, code, mapping):
    response = read(path)
    require(response.get("final") is True, "Progress file is not a completed review")
    require(response["reviewer"] == reviewer and response["study"] == code, "Wrong reviewer or study")
    require(isinstance(response["ratings"], list), "Expected individual ratings")
    answers = {}
    for row in response["ratings"]:
        token = row["token"]
        require(token in mapping and mapping[token] not in answers, "Unknown or duplicate token")
        require(all(row[k] in LABELS for k in ("telemetry", "ledger"))
                and row["recoverable"] in ("YES", "NO", "UNKNOWN")
                and text_field(row["reason"]), "Incomplete rating or explanation")
        require(row["recoverable"] != "YES" or row["telemetry"] != "UNCERTAIN",
                "A recoverable reference must have a definite telemetry label")
        answers[mapping[token]] = row
    require(len(answers) == len(mapping), "Missing ratings")
    return answers


def reconcile(folder, first, second):
    plan, trial, code = measurement(folder)
    a, b = [ratings(path, plan[role], code, trial["mapping"][role])
            for path, role in ((first, "reviewer_a"), (second, "reviewer_b"))]
    disputed = {secrets.token_hex(8): i for i in a if any(a[i][k] != b[i][k] for k in FIELDS)}
    value = seal(folder / "private/reviews.json", dict(study=code, first=a, second=b, disputed=disputed,
                 agreement={k: agreement(a, b, k) for k in FIELDS}))
    if disputed:
        make_packet(folder, "adjudicator", plan["adjudicator"], code,
                    {token: trial["packets"][i] for token, i in disputed.items()})
    return dict(receipt=value, disputes=len(disputed))


def score(folder, decision=None):
    plan, trial, code = measurement(folder)
    reviews, receipt = unseal(folder / "private/reviews.json")
    require(reviews["study"] == code, "Reviews came from another run")
    disputed = reviews["disputed"]
    require(bool(decision) == bool(disputed), "Supply adjudicator ratings exactly when there are disputes")
    resolved = ratings(decision, plan["adjudicator"], code, disputed) if disputed else {}
    refs = reviews["first"] | resolved
    report = aggregate(plan, trial["cases"], refs)
    report["stops"] = dict(Counter(result["stop"] for entries in trial["cases"].values()
                                   for methods in entries for result in methods.values()))
    report.update(mode=plan["mode"], measurement=code, reviews=receipt,
                  agreement=reviews["agreement"], resolutions=resolved,
                  eligible_for_recovery=sum(bool(any(r["calls"] for r in entries[0].values()))
                                            for entries in trial["cases"].values()))
    if plan["mode"] == "rehearsal":
        report["test"] = None
    return seal(folder / "private/report.json", report)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="action", required=True)
    for name, args in (("lock", ["plan_file"]), ("run", ["inputs", "endpoints"]),
                       ("reconcile", ["first", "second"]), ("score", [])):
        sub = commands.add_parser(name)
        sub.add_argument("folder", type=Path)
        for arg in args:
            sub.add_argument(arg, type=Path)
        if name == "score":
            sub.add_argument("--decision", type=Path)
    params = vars(p.parse_args())
    func = {"lock": lock, "run": run, "reconcile": reconcile, "score": score}[params.pop("action")]
    print(func(**params))


if __name__ == "__main__":
    main()
