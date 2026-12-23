"""Local cache integration checks. Deliberately skip reader calls, never edit captured values."""

import argparse
import json
import math
import subprocess
import time
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from capture_recovery_check import ROOT, until

from driftwatch.runtime.acs import AssumptionCheckSpec
from driftwatch.runtime.prometheus import PrometheusSource
from driftwatch.runtime.promql import build_query, freshness_query

# Each round shares a server, a clock and a missing-read pattern between arms.
# The cache becomes unique-key at the given second relative to window start.
ROUNDS = [
    ("scattered", 4, None, [2, 4, 6, 8]),
    ("central", 4, -10, [3, 4, 5, 6, 7]),
    ("split", 1, 17, [1, 3, 7, 8]),
    ("tail", 4, None, [3, 6, 8, 9, 10]),
]
ARMS = ("cached", "bypass")
LIMITS = [(2, 4096), (6, 16384), (6, 400)]


def spec_for(arm, job="reader"):
    return AssumptionCheckSpec(
        assumption_id="edge-lab", spec_id=f"edge-{arm}-1",
        assumption_text="Origin reads stay at or below two per second",
        metric="edge_origin_requests_total", aggregation="RATE_SUM", unit="requests/s",
        comparator="<=", threshold=2, lookback_seconds=50, step_seconds=5,
        rate_window_seconds=10, persistence_seconds=15, min_coverage=0.7, max_staleness_seconds=7,
        scope=dict(job=job, service="edge", env="lab", arm=arm),
    )


def addresses(project, *, include_empty=False):
    services = {"edge": 80, "exporter": 8081, "primary": 9090, "archive": 9090}
    if include_empty:
        services["empty"] = 9090
    urls = {}
    for service, port in services.items():
        address = subprocess.check_output([
            "docker", "compose", "-p", project, "-f", str(ROOT / "testbed/recovery/cache.yaml"),
            "port", service, str(port)], text=True).strip()
        if not address.startswith("127.0.0.1:") or not address[10:].isdigit():
            raise ValueError("Expected loopback only")
        urls[service] = "http://" + address
    return urls


def drive(url, begin, arm, folder, run):
    with (folder / f"{arm}.jsonl").open("x", encoding="utf8") as stream:
        for n, (_, bypass_rate, shift, _) in enumerate(ROUNDS):
            rate = 4 if arm == "cached" else bypass_rate
            for j in range(60 * rate):
                tick = (j + 0.5) / rate
                due = begin + 60 * n + tick
                until(due)
                trial = f"{run}-{n}-{arm}-{j}"
                key = trial if shift is not None and tick - 10 >= shift else f"{run}-{n}"
                request = urllib.request.Request(url + "/delay/0.04?key=" + key, headers={
                    "X-Trial": trial, "X-Arm": arm, "X-Bypass": "1" if arm == "bypass" else "0"})
                before = time.time()
                if before - due > 1:
                    raise RuntimeError("Load stalled")
                with urllib.request.urlopen(request, timeout=2) as response:
                    response.read()
                    event = dict(id=trial, start=before, end=time.time(), status=response.status,
                                 cache=response.headers.get("X-Cache"))
                stream.write(json.dumps(event) + "\n")
                stream.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--project", required=True)
    args = parser.parse_args()
    urls = addresses(args.project)
    primary = PrometheusSource(urls["primary"], timeout=3)
    for arm in ARMS:
        t = math.floor(time.time()) - 1
        if not primary.query_range(build_query(spec_for(arm)), t, t, 5):
            raise RuntimeError("Wait for primary scrape readiness")
    args.folder.mkdir(parents=True, exist_ok=False)
    run = uuid.uuid4().hex[:12]
    begin = math.ceil(time.time()) + 3
    plan = dict(purpose="software verification only", run=run, begin=begin, urls=urls,
                rounds=ROUNDS, limits=LIMITS, policies=["selective_batch", "span", "selective",
                                                       "full", "chronological", "nearest", "v3"])
    (args.folder / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf8")
    print("Begin", begin, flush=True)
    with ThreadPoolExecutor(max_workers=2) as workers, (args.folder / "windows.jsonl").open("x") as log:
        tasks = [workers.submit(drive, urls["edge"], begin, arm, args.folder, run) for arm in ARMS]
        for n, (name, _, _, skip) in enumerate(ROUNDS):
            start = begin + 60 * n + 10
            rows = {arm: dict(id=f"{name}-{arm}", start=start, spec=spec_for(arm).to_dict(),
                              values=[], stamps=[], reads=[]) for arm in ARMS}
            for i in range(11):
                t = start + i * 5
                if i not in skip:
                    until(t + 1.5)
                for arm, row in rows.items():
                    row["reads"].append(None if i in skip else time.time())
                    for field, expression in (("values", build_query), ("stamps", freshness_query)):
                        v = None
                        if i not in skip:
                            points = primary.query_range(expression(spec_for(arm)), t, t, 5)
                            if points:
                                v = points[0][1] - (start if field == "stamps" else 0)
                        row[field].append(v)
            for row in rows.values():
                log.write(json.dumps(row, allow_nan=False) + "\n")
            log.flush()
            print("Captured", name, flush=True)
        for task in tasks:
            task.result()
    with urllib.request.urlopen(urls["exporter"] + "/audit", timeout=5) as response:
        (args.folder / "edge.jsonl").write_bytes(response.read())


if __name__ == "__main__":
    main()
