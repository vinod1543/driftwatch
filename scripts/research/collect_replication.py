"""Optional read-only collector for the independent operator. Never issues workload traffic."""

import argparse
import json
import math
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from independent_recovery import (
    Archive,
    AssumptionCheckSpec,
    build_query,
    digest,
    freshness_query,
    locked,
    read,
    read_rows,
    require,
    seal,
    unseal,
    validate_input,
)

from driftwatch.runtime.archive import ArchiveStop


def read_pair(url, spec, t):
    q = build_query(spec), freshness_query(spec)
    try:
        values, raw = Archive(url, max_calls=2, max_bytes=2**20).pair(q, t, t, spec.step_seconds)
        return values.get(t), raw.get(t), None
    except ArchiveStop as exc:
        return None, None, str(exc)


def target(config, deployment):
    entries = [(code, entry) for code, entry in config.items() if entry["deployment"] == deployment]
    require(len(entries) == 1, "Choose a unique snapshot per deployment")
    key, entry = entries[0]
    for a, b in (("live", "witness"), ("live", "archive"), ("archive", "witness")):
        Archive(entry[a], max_calls=2, max_bytes=1024, live=entry[b])
    return key, entry


def capture(folder, endpoints):
    plan, lock_id = locked(folder)
    cfg = read(endpoints)
    delay = plan["settle_seconds"]
    tasks, rows = [], {}
    for case in plan["cases"]:
        start = case["start"]
        spec = AssumptionCheckSpec.from_dict(case["spec"])
        key, entry = target(cfg, case["deployment"])
        require(case["archive_snapshot"] == key, "Archive snapshot differs from the locked roster")
        require(start > time.time(), "Start the collector before the first scheduled window")
        timestamps = [round(start + off, 3) for off in range(0, spec.lookback_seconds+1, spec.step_seconds)]
        n = len(timestamps)
        rows[case["id"]] = dict(id=case["id"], deployment=case["deployment"], start=start, spec=case["spec"],
                                live_source=case["live_source"], archive_snapshot=key, values=[None]*n, stamps=[None]*n,
                                witness=dict(source=case["witness_source"], values=[None]*n, stamps=[None]*n))
        for i, t in enumerate(timestamps):
            for kind in ("live", "witness"):
                tasks.append((t, case["id"], i, kind, entry[kind], spec))

    def observe(task):
        t, identifier, i, kind, url, spec = task
        before = time.time()
        if before >= t + spec.step_seconds:
            return dict(id=identifier, i=i, kind=kind, timestamp=t, read_at=before,
                        error="MISSED_SLOT", value=None, stamp=None)
        value, raw, error = read_pair(url, spec, t)
        return dict(id=identifier, i=i, kind=kind, timestamp=t, read_at=before, done_at=time.time(),
                    error=error, value=value, stamp=raw)

    raw_log = folder / "collection.jsonl"
    with raw_log.open("x", encoding="utf8") as stream, ThreadPoolExecutor(max_workers=12) as pool:
        pending = []

        def drain():
            for future in pending:
                obs = future.result()
                stream.write(json.dumps(obs, allow_nan=False) + "\n")
                row, index = rows[obs["id"]], obs["i"]
                dest = row if obs["kind"] == "live" else row["witness"]
                dest["values"][index] = obs["value"]
                if obs["stamp"] is not None:
                    dest["stamps"][index] = obs["stamp"] - row["start"]
            stream.flush()
            pending.clear()

        tick = None
        for task in sorted(tasks, key=lambda v: v[0]):
            if task[0] != tick:
                drain()
                tick = task[0]
                time.sleep(max(0, tick + delay - time.time()))
            pending.append(pool.submit(observe, task))
        drain()
    return seal(folder / "collection.json", dict(lock=lock_id, rows=rows, log=digest(raw_log.read_bytes()),
                                                  endpoints=digest(endpoints.read_bytes())))


def join(folder, ledger):
    plan, lock_id = locked(folder)
    captured, receipt = unseal(folder / "collection.json")
    require(captured["lock"] == lock_id and captured["log"] == digest((folder / "collection.jsonl").read_bytes()),
            "Changed collection log")
    entries = read_rows(ledger)
    rows = captured["rows"]
    require(entries.keys() == rows.keys(), "Each scheduled case needs a ledger entry")
    for c in plan["cases"]:
        key = c["id"]
        entry = entries[key]
        require(all(entry[k] == c[k] for k in ("deployment", "start")), "Ledger time or deployment mismatch")
        require(entry["unit"] == c["spec"]["unit"] and entry["source"] == c["ledger_source"],
                "Wrong ledger quantity or source")
        require(all(v is None or (type(v) in (int, float) and math.isfinite(v)) for v in entry["values"]),
                "Ledger contains invalid data")
        rows[key]["ledger"] = dict(source=entry["source"], values=entry["values"])
        validate_input(c, rows[key])
    dest = folder / "observations.jsonl"
    with dest.open("x", encoding="utf8") as stream:
        for row in rows.values():
            stream.write(json.dumps(row, allow_nan=False) + "\n")
    return seal(folder / "join.json", dict(collection=receipt, ledger=digest(ledger.read_bytes()),
                                           inputs=digest(dest.read_bytes())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "join"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    print((capture if args.action == "capture" else join)(args.folder, args.input))
