"""Loopback-only engineering replay, failure injection and scale checks for range recovery."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import platform
import statistics
import sys
import threading
import time
import tracemalloc
from collections import Counter
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from driftwatch.runtime.acs import AssumptionCheckSpec
from driftwatch.runtime.archive import Archive
from driftwatch.runtime.promql import build_query, freshness_query
from scripts.research.compare_recovery import prepare, read_rows
from scripts.research.recovery_experimental import EXTRA, FROZEN, run
from scripts.research.recovery_inference import check_evidence, require
from scripts.research.recovery_range import plan_ranges

METHODS = (*FROZEN, *EXTRA)
BUDGETS = ((2, 4096), (6, 16384), (6, 400))
ROOT = Path(__file__).resolve().parents[2]
FOLDERS = ("recovery-check-20261220", "recovery-fresh-20261220", "recovery-edge-20261220")


def fixture(trace, complete, width=4, coverage=0.8):
    n = len(trace)
    require(n == len(complete) and set(complete) <= set("BC"), "Bad complete grid")
    spec = AssumptionCheckSpec(
        assumption_id="engineering", spec_id="lab", assumption_text="Gauge at most one",
        metric="load", unit="jobs", comparator="<=", threshold=1,
        scope={"service": "a", "env": "test"}, aggregation="GAUGE_MAX",
        lookback_seconds=(n-1)*5, step_seconds=5, min_coverage=coverage,
        persistence_seconds=(width-1)*5, max_staleness_seconds=7)

    def series(s):
        return dict(values=[None if c == "?" else int(c == "B")*2 for c in s],
                    stamps=[None if c == "?" else i*5 for i, c in enumerate(s)])

    return dict(id="fixture", start=1700000000, spec=spec.to_dict(), **series(trace)), series(complete)


@contextmanager
def mirror(row, series, fault="ok"):
    """Serve recorded values and raw times independently using real HTTP responses."""
    spec = AssumptionCheckSpec.from_dict(row["spec"])
    origin = row["start"]
    query_types = {build_query(spec): "values", freshness_query(spec): "stamps"}
    log = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            args = parse_qs(urlsplit(self.path).query)
            field = query_types[args["query"][0]]
            stamp = field == "stamps"
            start, end, step = (float(args[k][0]) for k in ("start", "end", "step"))
            require(step == spec.step_seconds and origin <= start <= end
                    <= origin + spec.lookback_seconds, "Off-window request")
            readings = []
            for j in range(round((end-start)/step)+1):
                t = round(start + j*step, 3)
                i = round((t-origin)/step)
                v = series[field][i]
                if v is None or fault == "empty" or (fault == "no_stamps" and stamp):
                    continue
                if stamp:
                    v += origin
                if stamp and row["stamps"][i] is None:
                    if fault == "future":
                        v = t+1
                    elif fault == "stale":
                        v = t-30
                    elif fault == "repeated":
                        v = origin
                readings.append([t, str(v)])
            if readings and fault == "duplicate":
                readings.append(readings[0])
            if readings and fault == "misaligned":
                readings[0][0] += 0.5
            results = [{"metric": {}, "values": readings}] if readings else []
            payload = dict(status="success", data=dict(resultType="matrix", result=results))
            if fault == "warning" and stamp:
                payload["warnings"] = ["partial content"]
            body = json.dumps(payload, separators=(",", ":")).encode()
            if fault == "malformed" and stamp:
                body = b"{"
            code = 503 if fault == "offline" or (fault == "second_503" and stamp) else 200
            log.append((field, start, end, len(body), code))
            if fault == "disconnect" and stamp:
                self.close_connection = True
                return
            if fault == "delay":
                time.sleep(0.05)
            if fault == "timeout" and stamp:
                time.sleep(3.5)
            try:
                self.send_response(code)
                self.send_header("Content-Length", str(len(body)+int(fault == "truncated")))
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as http:
        thread = threading.Thread(target=http.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{http.server_port}", log
        finally:
            http.shutdown()
            thread.join()


def trial(row, case, url, method, calls, size, log):
    spec, frozen, _ = case
    before = copy.deepcopy(frozen)
    count = len(log)
    began = time.perf_counter()
    r = run(spec, frozen, Archive(url, max_calls=calls, max_bytes=size), method, exact_mirror=True)
    elapsed = (time.perf_counter()-began)*1000
    served = log[count:]
    require(frozen == before, "Original verdict changed")
    require(r["calls"] == len(served) <= calls and r["body_bytes"] <= size, "Budget/log mismatch")
    require(r["body_bytes"] <= sum(x[3] for x in served), "Invalid byte count")
    for j, (field, left, right, _, _) in enumerate(served):
        request = r["requests"][j//2]
        require((left, right) == (request["start"], request["end"])
                and field == ("stamps" if j % 2 else "values"), "Incorrect pair")
    warranted = check_evidence(row, r)
    require(r["status"] in ("UNCERTAIN", warranted), "Unsupported decision")
    extra = dict(decisions=r["decisions"]) if "decisions" in r else {}
    return dict(method=method, status=r["status"], warranted=warranted, stop=r["stop"], **extra,
                calls=r["calls"], body_bytes=r["body_bytes"], elapsed_ms=round(elapsed, 3),
                accepted=len(r["recovered"]), ranges=[
                    [round((x[k]-row["start"])/spec.step_seconds) for k in ("start", "end")]
                    for x in r["requests"]])


def recordings(base):
    for folder in FOLDERS:
        path = base/folder
        data = json.loads((path/"audit.json").read_text(encoding="utf-8"))
        rows = read_rows(path/"windows.jsonl")
        require(rows.keys() == data["references"].keys(), "Mismatched reference roster")
        for key, row in rows.items():
            ref = data["references"][key]
            full = ref["primary"] if "primary" in ref else data["audit"][key]["archived"]
            require(ref["telemetry"] == ref["ledger"] != "UNCERTAIN", "Reference disagreement")
            for k in ("values", "stamps"):
                require(all(v is None or v == w for v, w in zip(row[k], full[k], strict=True)),
                        "Recording differs from mirror")
            require(prepare({**row, **full})[1]["status"] == ref["telemetry"],
                    "Complete window does not match reference")
            yield folder, row, full, ref["telemetry"]


def compare(base):
    results = []
    for i, (folder, row, full, label) in enumerate(recordings(base)):
        case = prepare(row)
        with mirror(row, full) as (url, log):
            for j, (calls, size) in enumerate(BUDGETS):
                shift = (i+j) % len(METHODS)
                for method in METHODS[shift:] + METHODS[:shift]:
                    record = trial(row, case, url, method, calls, size, log)
                    results.append(dict(folder=folder, window=row["id"], expected=label,
                                        budget=[calls, size], **record))
    require(len(results) == 15*len(METHODS)*len(BUDGETS), "Missing replay cell")
    summaries = []
    for calls, size in BUDGETS:
        for method in METHODS:
            rows = [r for r in results if r["budget"] == [calls, size] and r["method"] == method]
            summaries.append(dict(method=method, budget=[calls, size], windows=len(rows),
                                  correct=sum(r["status"] == r["expected"] for r in rows),
                                  wrong=sum(r["status"] not in ("UNCERTAIN", r["expected"])
                                            for r in rows),
                                  calls=sum(r["calls"] for r in rows),
                                  body_bytes=sum(r["body_bytes"] for r in rows),
                                  stops=dict(Counter(r["stop"] for r in rows))))
    return dict(summary=summaries, attempts=results)


def failures(method="range_robust"):
    cases = {"offline": "HTTP_ERROR", "disconnect": "UNAVAILABLE",
             "second_503": "HTTP_ERROR", "warning": "INVALID_RESPONSE",
             "malformed": "INVALID_RESPONSE", "truncated": "INCOMPLETE",
             "duplicate": "INVALID_RESPONSE", "misaligned": "INVALID_RESPONSE",
             "empty": "CANDIDATES_EXHAUSTED", "no_stamps": "CANDIDATES_EXHAUSTED",
             "future": "CANDIDATES_EXHAUSTED", "stale": "CANDIDATES_EXHAUSTED",
             "repeated": "CANDIDATES_EXHAUSTED", "byte_cap": "BYTE_LIMIT",
             "value_conflict": "CONFLICT", "stamp_conflict": "CONFLICT",
             "delay": "RESOLVED", "timeout": "UNAVAILABLE"}
    out = []
    for fault, stop in cases.items():
        row, full = fixture("C?B?C", "CCBCC", 3, 1)
        if fault == "value_conflict":
            full["values"][2] = 0
        if fault == "stamp_conflict":
            full["stamps"][2] -= 1
        with mirror(row, full, fault) as (url, log):
            record = trial(row, prepare(row), url, method, 2,
                           180 if fault == "byte_cap" else 4096, log)
        require(record["stop"] == stop, f"{fault}: {record}")
        if fault == "delay":
            require(record["status"] == "SUPPORTED" and record["elapsed_ms"] >= 95, "Delay lost")
        else:
            require(record["status"] == "UNCERTAIN" and not record["accepted"], "Fail-open")
        out.append(dict(fault=fault, **record))
    return out


def scale(repeats):
    rows = []
    for n in (1000, 2000, 4096, 10000, 50000, 100000):
        for shape in ("scattered", "central", "breach"):
            flank = n//8
            trace = ("C?"*(n//2) if shape == "scattered"
                     else "C"*flank + "?"*(n-2*flank) + "C"*flank)
            complete = "C"*n
            if shape == "breach":
                # A single four-sample breach among many isolated missing values.
                mid = n//2
                trace = "C?"*(mid//2) + "B?BB" + "C?"*((n-mid-4)//2)
                complete = "C"*mid + "BBBB" + "C"*(n-mid-4)
                require(len(trace) == n, "Bad breach fixture size")
            plan_ranges(trace, 4, 0.8)
            times = []
            for _ in range(repeats):
                began = time.perf_counter()
                plan_ranges(trace, 4, 0.8)
                times.append(round(1000*(time.perf_counter()-began), 3))
            tracemalloc.start()
            try:
                plan = plan_ranges(trace, 4, 0.8)
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            entry = dict(n=n, shape=shape, plan_ms=times, median_ms=statistics.median(times),
                         python_peak_bytes=peak, plan=plan, recovery=[])
            rows.append(entry)
            if n > 4096:
                continue
            row, full = fixture(trace, complete)
            case = prepare(row)
            expected = "CONTRADICTED" if shape == "breach" else "SUPPORTED"
            require(prepare({**row, **full})[1]["status"] == expected, "Fixture label")
            entry["expected"] = expected
            with mirror(row, full) as (url, log):
                for method in ("range_robust", "range_both", "range_fresh", "span",
                               "selective_batch"):
                    for size in (4096, 1048576):
                        for _ in range(repeats):
                            rec = trial(row, case, url, method, 2, size, log)
                            require(rec["status"] in ("UNCERTAIN", expected), "Wrong label")
                            entry["recovery"].append(dict(byte_limit=size, **rec))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--recordings", type=Path, default=ROOT/"artifacts")
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if args.repeats < 1 or args.output.exists():
        parser.error("Use a positive repeat count and a new output file")
    files = [args.recordings/d/k for d in FOLDERS for k in ("windows.jsonl", "audit.json")]
    report = dict(purpose="Engineering replay only. No new independent study evidence.",
                  python=sys.version, platform=platform.platform(), repeats=args.repeats,
                  input_sha256={f"{p.parent.name}/{p.name}": hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in files})
    def fault_sweep():
        return [r for method in ("range_robust", "range_both", "range_fresh")
                for r in failures(method)]

    for name, task in (("faults", fault_sweep), ("comparison", lambda: compare(args.recordings)),
                       ("scale", lambda: scale(args.repeats))):
        report[name] = task()
        print(name, "completed", flush=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
