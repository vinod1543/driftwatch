"""Record matched, local HTTP workloads and both monitoring clocks. No LLM or cloud calls."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from driftwatch.runtime.acs import AssumptionCheckSpec  # noqa: E402
from driftwatch.runtime.prometheus import PrometheusSource  # noqa: E402
from driftwatch.runtime.promql import build_query, freshness_query, scope_match  # noqa: E402

PROM = PrometheusSource("http://127.0.0.1:18664")
ARMS = ("bypass", "cached")


def request(key, arm, trial):
    url = f"http://127.0.0.1:18662/delay/0.04?key={key}"
    headers = {"X-Arm": arm, "X-Trial": trial, "X-Bypass": "1" if arm == "bypass" else "0"}
    start, sent = time.perf_counter(), time.time()
    with urlopen(Request(url, headers=headers), timeout=5) as response:
        body = response.read()
        elapsed = time.perf_counter() - start
        return dict(id=trial, arm=arm, key=key, sent=sent, elapsed_ms=round(elapsed * 1000, 3),
                    cache=response.headers.get("X-Cache"), status=response.status, content=sha256(body).hexdigest())


def collect(arm, end, env="lab"):
    spec = AssumptionCheckSpec(
        spec_id=arm + "-" + env, assumption_id="edge-origin-rate",
        assumption_text="Origin receives at most one request per second.",
        metric="edge_origin_requests_total", aggregation="RATE_SUM", comparator="<=", threshold=1,
        unit="requests/s", scope={"service": "edge", "environment": env, "arm": arm},
        rate_window_seconds=10, lookback_seconds=40, step_seconds=5, persistence_seconds=15,
        max_staleness_seconds=8, min_coverage=.8)
    start = end - spec.lookback_seconds
    return dict(spec=spec.to_dict(), end=end,
                exists=PROM.series_exists(scope_match(spec), end - 604800, end),
                values=PROM.query_range(build_query(spec), start, end, 5),
                times=PROM.query_range(freshness_query(spec), start, end, 5))


def exporter(action):
    subprocess.run(["docker", "compose", "-f", str(ROOT / "testbed/cache/compose.yaml"),
                    action, "exporter"], check=True, timeout=30)


def run(folder):
    folder.mkdir(parents=True, exist_ok=False)
    token = uuid.uuid4().hex[:12]
    traces = []
    with (folder / "client.jsonl").open("x", encoding="utf8") as out:
        def log(row, kind, block, index):
            print(json.dumps(dict(**row, kind=kind, block=block, index=index)), file=out, flush=True)

        for block in range(10):
            for j, kind in enumerate(("repeated", "unique") if block % 2 == 0 else ("unique", "repeated")):
                order = ARMS if (block + (kind == "unique")) % 2 == 0 else ARMS[::-1]
                for arm in order:
                    for index in range(20):
                        key = f"{token}-{kind}-{block}-{index if kind == 'unique' else 0}"
                        trial = f"{token}-{block}-{j}-{arm}-{index}"
                        log(request(key, arm, trial), kind, block, index)
            print(f"Paired blocks {block + 1}/10 for both workloads", flush=True)

        for rep in range(3):
            key = f"{token}-telemetry-{rep}"
            start = time.monotonic()
            with ThreadPoolExecutor(2) as pool:
                for index in range(110):
                    time.sleep(max(0, start + index / 2 - time.monotonic()))
                    pending = [pool.submit(request, key, arm, f"{key}-{arm}-{index}") for arm in ARMS]
                    for future in pending:
                        log(future.result(), "telemetry", rep, index)
            end = int(time.time()) - 1
            # Collect the same interval for every arm before interrupting only our test exporter.
            snapshots = [collect(arm, end) for arm in ARMS] + [collect("cached", end, "absent")]
            exporter("pause")
            try:
                time.sleep(14)
                snapshots.append(collect("cached", int(time.time()) - 1))
            finally:
                exporter("unpause")
            traces.append(dict(rep=rep, snapshots=snapshots))
            (folder / "traces.json").write_text(json.dumps(traces, indent=2), encoding="utf8")
            print(f"Telemetry trial {rep+1}/3 recorded", flush=True)
    with urlopen("http://127.0.0.1:18663/audit", timeout=10) as res:
        rows = [json.loads(line) for line in res]
    with (folder / "server.jsonl").open("x", encoding="utf8") as f:
        for row in rows:
            if row["id"].startswith(token + "-"):
                print(json.dumps(row), file=f)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
