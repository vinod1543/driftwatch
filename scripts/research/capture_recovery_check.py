"""Short local integration check only. Use the isolated testbed/recovery stack."""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from driftwatch.runtime.acs import AssumptionCheckSpec  # noqa: E402
from driftwatch.runtime.prometheus import PrometheusSource  # noqa: E402
from driftwatch.runtime.promql import build_query, freshness_query  # noqa: E402

# Each row is a separate minute. Times are relative to the 50 s window
# after a 10 s warm-up. A skipped collection never makes either HTTP call.
PLAN = [
    ("late-rise", 17, [2, 7]),
    ("quiet-gap", None, [4, 5, 6, 7]),
    ("busy-gaps", -10, [3, 6, 9]),
    ("quiet-tail", None, [8, 9, 10]),
]
FRESH_PLAN = [
    ("rise-with-pair", 18, [1, 3, 7, 8]),
    ("quiet-scattered", None, [2, 4, 6, 8]),
    ("quiet-long-gap", None, [5, 6, 7, 8, 9]),
]
CHECK = AssumptionCheckSpec(
    assumption_id="catalogue-lab", spec_id="catalogue-read-v1",
    assumption_text="Successful catalogue GET rate stays at or below 5 per second",
    metric="request_duration_seconds_count", aggregation="RATE_SUM", unit="requests/s",
    comparator="<=", threshold=5, lookback_seconds=50, step_seconds=5,
    rate_window_seconds=10, persistence_seconds=15, min_coverage=0.7, max_staleness_seconds=7,
    scope=dict(job="reader", service="catalogue", env="lab", method="GET",
               route="catalogue", status_code="200"),
)
BUDGETS = [(2, 4096), (6, 16384)]


def endpoint(project, service, port):
    address = subprocess.check_output([
        "docker", "compose", "-p", project, "-f", str(ROOT / "testbed/recovery/compose.yaml"),
        "port", service, str(port)], text=True).strip()
    if not address.startswith("127.0.0.1:"):
        raise ValueError("Only isolated loopback services are supported")
    return "http://" + address


def until(t):
    time.sleep(max(0, t - time.time()))


def load(url, begin, ledger, scenarios):
    with ledger.open("x", encoding="utf8") as log:
        for n, (_, rise, _) in enumerate(scenarios):
            for second in range(60):
                rate = 9 if rise is not None and second - 10 >= rise else 2
                for i in range(rate):
                    due = begin + 60 * n + second + (i + 0.5) / rate
                    until(due)
                    before = time.time()
                    if before - due > 1:
                        raise RuntimeError("Load fell over a second behind schedule")
                    with urllib.request.urlopen(url + "/catalogue", timeout=2) as response:
                        response.read()
                        status = response.status
                    log.write(json.dumps([before, time.time(), status]) + "\n")
                    log.flush()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--project", required=True)
    p.add_argument("--fresh", action="store_true", help="Run the separate follow-up check")
    args = p.parse_args()
    service = endpoint(args.project, "catalogue", 80)
    primary = PrometheusSource(endpoint(args.project, "primary", 9090), timeout=3)
    archive = endpoint(args.project, "archive", 9090)
    with urllib.request.urlopen(service + "/catalogue", timeout=3) as response:
        if response.status != 200:
            raise ValueError("Wait for catalogue readiness")
    begin = math.ceil(time.time()) + 2
    args.out.mkdir(parents=True, exist_ok=False)
    scenarios = FRESH_PLAN if args.fresh else PLAN
    plan = dict(purpose="integration check only", begin=begin, scenarios=scenarios, budgets=BUDGETS,
                variants=["selective_batch", "single_span"] if args.fresh else [],
                primary=primary.base_url, archive=archive, spec=CHECK.to_dict())
    (args.out / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf8")
    print("Starting local check", begin, flush=True)
    with ThreadPoolExecutor(max_workers=1) as pool, (args.out / "windows.jsonl").open("x", encoding="utf8") as out:
        work = pool.submit(load, service, begin, args.out / "ledger.jsonl", scenarios)
        for n, (name, _, skip) in enumerate(scenarios):
            start = begin + 60 * n + 10
            row = dict(id=name, start=start, spec=CHECK.to_dict(), values=[], stamps=[], reads=[])
            for i in range(11):
                if work.done():
                    work.result()
                t = start + i * 5
                if i in skip:
                    row["reads"].append(None)
                    row["values"].append(None)
                    row["stamps"].append(None)
                    continue
                until(t + 1.5)
                row["reads"].append(time.time())
                for key, query in (("values", build_query(CHECK)), ("stamps", freshness_query(CHECK))):
                    points = primary.query_range(query, t, t, 5)
                    value = points[0][1] if points else None
                    if key == "stamps" and value is not None:
                        value -= start
                    row[key].append(value)
            out.write(json.dumps(row, allow_nan=False) + "\n")
            out.flush()
            print("Recorded", name, flush=True)
        work.result()


if __name__ == "__main__":
    main()
