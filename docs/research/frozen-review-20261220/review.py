"""Offline QA only. Run beside protocol.json in a clean extraction of the frozen v2 ZIP."""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import random
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from driftwatch.runtime.archive import Archive, ArchiveStop, _matrix
from driftwatch.runtime.promql import build_query, freshness_query
from scripts.research.adaptive_v2 import run_v2
from scripts.research.compare_recovery import prepare
from scripts.research.range_lab import fixture, mirror
from scripts.research.recovery_experimental import run
from scripts.research.recovery_inference import check_evidence, require
from scripts.research.v2_lab import attempt

BASE = Path(__file__).resolve().parent
PROTOCOL = (BASE/"protocol.json").read_bytes()
require(sha256(PROTOCOL).hexdigest() ==
        "e5a16f5ae1cb4e9adc15ba4246726cf06d06b41fcdbd8dd659cf3ad7440e71b1",
        "Use the exact protocol bytes from the QA bundle")
P = json.loads(PROTOCOL)
UNKNOWN = "UNCERTAIN"


def windows():
    rng = random.Random(P["seed"])
    axes = (P[k] for k in ("length", "width", "coverage", "clock", "truth"))
    for index, (n, width, q, clock, truth) in enumerate(itertools.product(*axes)):
        breach = truth == "CONTRADICTED"
        length = width+1 if breach else width-1
        first = rng.randrange(1, n-length+1)
        high = set(range(first, first+length))
        pivot = first+length//2
        hidden = {pivot, *rng.sample(sorted(set(range(n))-{pivot}), P["live_gaps"]-1)}
        lost = sorted(rng.sample(sorted(hidden), 2))
        row, _ = fixture("C"*n, "C"*n, width, q)
        row["id"] = f"qa-{index:03d}"
        full = dict(values=[2 if i in high else 0 for i in range(n)],
                    stamps=[5*i for i in range(n)])
        if clock == "jitter":
            full["values"] = [round((1.2 if i in high else 0.1)+rng.random()*0.6, 6)
                              for i in range(n)]
            full["stamps"] = [0]+[i*5-rng.randint(0, 1000)/1000 for i in range(1, n)]
        for field, series in full.items():
            row[field] = [None if i in hidden else v for i, v in enumerate(series)]
        yield row, full, truth, sorted(hidden), lost, clock


def verdict(row, values, stamps):
    """Separate finite-grid check for these fixtures. No calls to the tested evaluator."""
    n = len(values)
    spec = row["spec"]
    duration = spec["persistence_seconds"]
    k = 1+duration//5
    signs = "".join("?" if v is None else "B" if v > 1 else "C" for v in values)
    # Every fixture's adjacent raw times advance by 4 to 6 seconds.
    for i in range(n-k+1):
        if signs[i:i+k] == "B"*k:
            for j in range(i+k-1, n):
                if signs[j] != "B":
                    break
                if stamps[j]-stamps[i] >= duration:
                    return "CONTRADICTED"
    if ((n-signs.count("?"))/n >= spec["min_coverage"]
            and max(s for s in stamps if s is not None) >= 5*(n-1)-7
            and "B"*k not in signs.replace("?", "B")):
        return "SUPPORTED"
    return UNKNOWN


def responses(row, archive, wire):
    spec = prepare(row)[0]
    origin = row["start"]
    keys = {build_query(spec): "values", freshness_query(spec): "stamps"}

    @lru_cache(maxsize=None)
    def body(query, a, b):
        field = keys[query]
        series = []
        for i in range(a, b+1):
            v = archive[field][i]
            if v is not None:
                value = v + origin if field == "stamps" else v
                series.append([float(origin+5*i), str(value)])
        rows = [dict(metric={}, values=series)] if series else []
        message = dict(status="success", data=dict(resultType="matrix", result=rows))
        return json.dumps(message, separators=(",", ":") if wire == "compact" else None).encode()

    def cost(a, b):
        return sum(len(body(query, a, b)) for query in keys)

    class OfflineArchive(Archive):
        def _query(self, query, start, end, step):
            if self.bytes >= self.max_bytes:
                raise ArchiveStop("BYTE_LIMIT")
            a, b = int((start-origin)/5), int((end-origin)/5)
            require(step == 5 and 0 <= a <= b < len(row["values"])
                    and (origin+a*5, origin+b*5) == (start, end), "Bad request")
            data = body(query, a, b)
            self.calls += 1
            room = self.max_bytes-self.bytes
            self.bytes += min(room, len(data))
            if len(data) > room:
                raise ArchiveStop("BYTE_LIMIT")
            return _matrix(json.loads(data), start, end, step)

    return OfflineArchive, cost


def ceiling(row, archive, gaps, cost, truth):
    """Enumerate subsets and every contiguous grouping, with full hindsight."""
    available = [i for i in gaps if archive["values"][i] is not None]
    cheapest = {1: None, 3: None}
    for count in range(1, len(available)+1):
        for selected in itertools.combinations(available, count):
            fields = {k: row[k].copy() for k in ("values", "stamps")}
            for i in selected:
                for key in fields:
                    fields[key][i] = archive[key][i]
            label = verdict(row, **fields)
            require(label in (truth, UNKNOWN), "Reference inconsistent with a subset")
            if label == UNKNOWN:
                continue
            for cuts in range(min(count, 3)):
                for split in itertools.combinations(range(1, count), cuts):
                    parts = tuple((selected[i], selected[j-1]) for i, j in
                                  zip((0, *split), (*split, count), strict=True))
                    # An interval can collect more eligible slots than the chosen subset.
                    # Extra observations are consistent by construction. Verify again.
                    extra = {k: row[k].copy() for k in ("values", "stamps")}
                    for a, b in parts:
                        for idx in range(a, b+1):
                            for field in extra:
                                extra[field][idx] = archive[field][idx]
                    require(verdict(row, **extra) == truth, "Unexpected evidence displacement")
                    candidate = (sum(cost(a, b) for a, b in parts), parts)
                    for pairs in cheapest:
                        if len(parts) <= pairs and (cheapest[pairs] is None
                                                   or candidate < cheapest[pairs]):
                            cheapest[pairs] = candidate
    return cheapest


def trial(row, case, full, method, calls, size, factory):
    client = factory("http://127.0.0.1", max_calls=calls, max_bytes=size)
    if method == "adaptive_v2":
        r = run_v2(row, client, exact_mirror=True)
    else:
        spec, frozen, _ = case
        r = run(spec, frozen, client, method, exact_mirror=True)
    require(r["calls"] == client.calls <= calls and r["body_bytes"] == client.bytes <= size,
            "Budget failure")
    signs = {k: row[k].copy() for k in ("values", "stamps")}
    for t, v, raw in r["recovered"]:
        i = int((t-row["start"])/5)
        require((v, raw) == (full["values"][i], row["start"]+full["stamps"][i]),
                "Unexpected observation")
        for k in signs:
            signs[k][i] = full[k][i]
    direct = verdict(row, **signs)
    checked = check_evidence(row, r)
    intervals = [[int((q[k]-row["start"])/5) for k in ("start", "end")] for q in r["requests"]]
    return dict(status=r["status"], calls=r["calls"], body_bytes=r["body_bytes"], stop=r["stop"],
                ranges=intervals, direct=direct, evidence_check=checked,
                warranted=int(r["status"] == UNKNOWN or direct == checked == r["status"]))


def write_csv(path, rows):
    with path.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def evaluate(out, http):
    out.mkdir(parents=True, exist_ok=False)
    cases, records, checks = [], [], []
    for row, full, truth, gaps, lost, clock in windows():
        case = prepare(row)
        require("_snapshot" in case[1] and verdict(row, row["values"], row["stamps"]) == UNKNOWN,
                "Unexpected live verdict")
        require(prepare({**row, **full})[1]["status"] == verdict(row, **full) == truth,
                "Unexpected complete verdict")
        cases.append(dict(row=row, full=full, lost=lost, truth=truth, clock=clock))
        for loss in P["archive"]:
            archive = {k: [None if loss != "complete" and i in lost else v
                           for i, v in enumerate(series)] for k, series in full.items()}
            for wire in P["wire"]:
                factory, cost = responses(row, archive, wire)
                oracle = ceiling(row, archive, gaps, cost, truth)
                for calls, size in P["budgets"]:
                    best = oracle[calls//2]
                    feasible = int(best is not None and best[0] <= size)
                    for method in P["methods"]:
                        result = trial(row, case, full, method, calls, size, factory)
                        correct = int(result["status"] == truth and result["warranted"])
                        require(not correct or feasible, "Resolved beyond exhaustive upper bound")
                        records.append(dict(window=row["id"], truth=truth, clock=clock,
                                            archive=loss, wire=wire, call_cap=calls, byte_cap=size,
                                            method=method, correct=correct, attainable=feasible,
                                            minimum=best[0] if best else "", **result))
            if http:
                # Compare the compact primary budget against actual loopback HTTP.
                calls, size = P["budgets"][0]
                factory, _ = responses(row, archive, "compact")
                with mirror(row, archive) as (url, log):
                    for method in P["methods"]:
                        ref = trial(row, case, full, method, calls, size, factory)
                        actual = attempt(row, url, log, method, calls, size)
                        require(all(ref[k] == actual[k] for k in ("status", "calls", "body_bytes",
                                                                  "stop")), "HTTP disagreement")
                        require(actual["ranges"] == [[5*a, 5*b] for a, b in ref["ranges"]],
                                "HTTP ranges differ")
                        checks.append(dict(window=row["id"], archive=loss, method=method,
                                           body_bytes=actual["body_bytes"], status=actual["status"]))
    require(len(cases) == 96 and len(records) == 18432, "Incomplete evaluation")
    (out/"cases.json").write_text(json.dumps(cases, indent=2), encoding="utf-8")
    write_csv(out/"attempts.csv", records)
    if checks:
        write_csv(out/"http.csv", checks)
    by_cell = defaultdict(list)
    for r in records:
        by_cell[tuple(r[k] for k in ("archive", "wire", "call_cap", "byte_cap", "method"))].append(r)
    summary = []
    for key, rows in by_cell.items():
        scope = dict(zip(("archive", "wire", "call_cap", "byte_cap", "method"), key, strict=True))
        summary.append(dict(**scope, n=len(rows), correct=sum(r["correct"] for r in rows),
                            attainable=sum(r["attainable"] for r in rows),
                            wrong=sum(r["status"] not in (UNKNOWN, r["truth"]) for r in rows),
                            unsupported=sum(1-r["warranted"] for r in rows),
                            abstained=sum(r["status"] == UNKNOWN for r in rows),
                            support=sum(r["correct"] for r in rows if r["truth"] == "SUPPORTED"),
                            breach=sum(r["correct"] for r in rows if r["truth"] == "CONTRADICTED"),
                            calls=sum(r["calls"] for r in rows),
                            body_bytes=sum(r["body_bytes"] for r in rows)))
    write_csv(out/"summary.csv", summary)
    print(len(records), "offline attempts and", len(checks), "HTTP cross-checks", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--http", action="store_true")
    options = parser.parse_args()
    evaluate(options.out, options.http)
