"""Optional post-hoc transport replication. Uses only a new throwaway lab container."""

import argparse
import json
import re
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

from review import UNKNOWN, P, prepare, require, trial, verdict, windows, write_csv

from driftwatch.runtime.archive import Archive
from driftwatch.runtime.promql import build_query, freshness_query

IMAGE = "prom/prometheus:v3.5.0"


def docker(*args, data=None):
    proc = subprocess.run(["docker", *args], input=data, stdout=subprocess.PIPE,
                          check=True, timeout=90)
    return proc.stdout.decode().strip()


def metrics():
    lines = ["# TYPE load gauge"]
    for row, full, *_ in windows():
        for v, raw in zip(full["values"], full["stamps"], strict=True):
            stamp = row["start"]+raw
            lines.append(f'load{{env="test",service="{row["id"]}"}} {v} {stamp:.3f}')
    return ("\n".join(lines)+"\n# EOF\n").encode()


@contextmanager
def server():
    image = docker("image", "inspect", IMAGE, "--format", "{{.Id}}")
    start = (
        "set -eu; printf 'global: {scrape_interval: 1m}\\nscrape_configs: []\\n' >/tmp/qa.yml; "
        "while [ ! -f /tmp/ready ]; do sleep 1; done; "
        "exec /bin/prometheus --config.file=/tmp/qa.yml --storage.tsdb.path=/tmp/store "
        "--storage.tsdb.retention.time=3650d"
    )
    cid = docker("run", "--rm", "--pull", "never", "-d", "-p", "127.0.0.1::9090",
                 "--entrypoint", "/bin/sh", image, "-c", start)
    require(re.fullmatch("[0-9a-f]{64}", cid), "No container receipt")
    try:
        docker("exec", "-i", cid, "/bin/sh", "-c",
               "cat >/tmp/fixture.om && /bin/promtool tsdb create-blocks-from openmetrics "
               "/tmp/fixture.om /tmp/store && touch /tmp/ready", data=metrics())
        address = docker("port", cid, "9090/tcp")
        require(re.fullmatch(r"127\.0\.0\.1:\d+", address), "Expected loopback port")
        url = "http://"+address
        opener = build_opener(ProxyHandler({}))
        for _ in range(50):
            try:
                with opener.open(url+"/-/ready", timeout=1) as reply:
                    if reply.status == 200:
                        break
            except OSError:
                pass
            time.sleep(0.2)
        else:
            raise RuntimeError("New lab server did not become ready")
        yield image, url
    finally:
        docker("rm", "-f", cid)


def check(out):
    out.mkdir(parents=True, exist_ok=False)
    results, largest_error, changed = [], 0, 0
    with server() as (image, url):
        for row, full, label, gaps, _, clock in windows():
            row["spec"]["scope"]["service"] = row["id"]
            spec = prepare(row)[0]
            origin = row["start"]
            times = [origin+5*i for i in range(len(row["values"]))]
            archive = Archive(url, max_calls=2, max_bytes=1048576)
            v, t = archive.pair((build_query(spec), freshness_query(spec)), origin, times[-1], 5)
            require(set(v) == set(t) == set(times), "Incomplete Prometheus reference")
            actual = dict(values=[v[k] for k in times], stamps=[t[k]-origin for k in times])
            require(actual["values"] == full["values"], "Imported values changed")
            for a, b in zip(actual["stamps"], full["stamps"], strict=True):
                delta = abs(a-b)
                largest_error = max(delta, largest_error)
                changed += int(delta > 1e-5)
                require(delta < 0.002, "Unexpected timestamp shift")
            require(verdict(row, **actual) == label, "Imported reference mismatch")
            for k in actual:
                row[k] = [None if i in gaps else x for i, x in enumerate(actual[k])]
            case = prepare(row)
            require(case[1]["status"] == UNKNOWN, "Unmasked live decision")
            budgets = [(6, 400)]
            if row["id"] == "qa-091":
                budgets += [(2, 512), (2, 640), (6, 512), (2, 4096), (6, 16384)]
            for calls, size in budgets:
                for method in P["methods"]:
                    record = trial(row, case, actual, method, calls, size,
                                   lambda _, **kwargs: Archive(url, **kwargs))
                    results.append(dict(window=row["id"], truth=label, clock=clock, method=method,
                                        call_cap=calls, byte_cap=size,
                                        correct=int(record["status"] == label and record["warranted"]),
                                        **record))
    require(len(results) == 404, "Unexpected run count")
    write_csv(out/"prometheus.csv", results)
    info = dict(image=IMAGE, image_id=image, maximum_delta_seconds=largest_error,
                changed_over_10us=changed, attempts=len(results))
    (out/"provenance.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(info)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    check(parser.parse_args().output)
