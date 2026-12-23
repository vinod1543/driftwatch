"""External CPU trace replay. Keep downloaded CSVs in an ignored local cache."""

import argparse
import csv
import hashlib
import io
import json
import math
import random
import subprocess
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from scripts.research import timed_lab as lab
from scripts.research.recovery_inference import require

REV = "ea702d75cc2258d9d7dd35ca8e5e2539d71f3140"
SERIES = ["ec2_cpu_utilization_"+s for s in "24ae8d 53ea38 5f5533 77c1ca 825cc2 ac20cd c6585a fe7f93".split()]
SERIES += ["rds_cpu_utilization_cc0c53", "rds_cpu_utilization_e47b3b"]


def data(name, cache):
    file = cache / (name+".csv")
    if not file.exists():
        url = f"https://raw.githubusercontent.com/numenta/NAB/{REV}/data/realAWSCloudwatch/{name}.csv"
        with urllib.request.urlopen(url, timeout=30) as response:
            content = response.read()
        require(content.startswith(b"timestamp,value"), "Unexpected public CSV")
        with file.open("xb") as stream:
            stream.write(content)
    content = file.read_bytes()
    records = [(datetime.fromisoformat(r["timestamp"]), float(r["value"]))
               for r in csv.DictReader(io.StringIO(content.decode("utf8")))]
    require(len(records) >= 720 and all(math.isfinite(x) for _, x in records), "Invalid CPU trace")
    return records, hashlib.sha256(content).hexdigest()


def windows(cache, files, skipped):
    rng = random.Random(2026122302)
    for name in SERIES:
        records, digest = data(name, cache)
        threshold = sorted(x for _, x in records[:672])[math.ceil(.9*672)-1]
        files.append(dict(name=name, sha256=digest, samples=len(records), threshold=threshold,
                          calibration=672, tail=(len(records)-672) % 48))
        for i in range((len(records)-672)//48):
            block = records[672+i*48:720+i*48]
            ident = f"{name}-{i:03d}"
            if any((t-block[0][0]).total_seconds() != j*300 for j, (t, _) in enumerate(block)):
                skipped.append(dict(window=ident, reason="irregular timestamp"))
                continue
            if i % 3 == 0:
                gaps = sorted(rng.sample(range(48), 10))
            elif i % 3 == 1:
                start = rng.randrange(39)
                gaps = list(range(start, start+10))
            else:
                start = rng.randrange(3)
                gaps = list(range(start, start+50, 5))
            row, _ = lab.fixture("C"*48, "C"*48, 4, .9)
            row.update(id=ident, observed_start=block[0][0].isoformat())
            row["spec"].update(threshold=threshold, step_seconds=300, persistence_seconds=900,
                               max_staleness_seconds=420, lookback_seconds=47*300, unit="percent",
                               assumption_text="CPU at or below calibration p90")
            yield "public", row, dict(values=[r[1] for r in block], stamps=list(range(0, 14400, 300))), gaps


def run(out, cache, server=None):
    cache.mkdir(parents=True, exist_ok=True)
    files, skipped, records, inventory = [], [], [], []
    cases = list(windows(cache, files, skipped))
    out.mkdir(parents=True, exist_ok=server is not None)
    if server is None:
        # Each query opens a fresh TCP connection. Run the HTTP clients in
        # the isolated server's network namespace to avoid Windows port limits.
        with patch.object(lab.prom, "metrics", lambda: lab.metrics(cases)), lab.prom.server() as (image, url):
            port = url.rsplit(":", 1)[1]
            candidates = lab.prom.docker("ps", "--no-trunc", "-q", "--filter", "ancestor="+image)
            ids = [cid for cid in candidates.splitlines()
                   if lab.prom.docker("port", cid, "9090/tcp") == f"127.0.0.1:{port}"]
            require(len(ids) == 1, "Cannot identify disposable Prometheus instance")
            mounts = []
            for name in ("src", "scripts", "docs/research/frozen-review-20261220",
                         "docs/research/timed-range", "artifacts/"+cache.name):
                mounts.extend(["-v", f"{lab.ROOT/name}:/work/{name}:ro"])
            subprocess.run(["docker", "run", "--pull", "never", "--rm",
                            "--network", "container:"+ids[0], *mounts, "-v", f"{out.resolve()}:/results",
                            "-w", "/work", "-e", "PYTHONPATH=src", "driftwatch-local:0.1.0",
                            "python", "-B", "-m", "scripts.research.timed_public", "/results",
                            "--server-image", image], check=True, timeout=600)
        return
    lab.review.write_csv(out/"files.csv", files)
    print(len(cases), "regular windows", len(skipped), "irregular", flush=True)
    image = server
    with ThreadPoolExecutor(max_workers=4) as pool:
        for detail, results in pool.map(lambda c: lab.execute(c, "http://127.0.0.1:9090"), cases):
            inventory.append(dict(window=detail["row"]["id"], start=detail["row"]["observed_start"],
                                  truth=detail["truth"], live=detail["live"],
                                  exclusion=detail.get("excluded", "")))
            records.extend(results)
            if len(inventory) % 100 == 0:
                print(len(inventory), "processed", flush=True)
    lab.review.write_csv(out/"windows.csv", inventory)
    lab.review.write_csv(out/"attempts.csv", records)
    lab.review.write_csv(out/"summary.csv", list(lab.summarize(records)))
    by_series = [dict(r, group=r["window"].rsplit("-", 1)[0]) for r in records]
    lab.review.write_csv(out/"series.csv", list(lab.summarize(by_series)))
    paths = [Path(__file__), Path(lab.__file__), lab.BASE/"public-protocol.md",
             lab.ROOT/"src/driftwatch/runtime/timed_range.py"]
    receipt = dict(image=image, revision=REV, irregular=skipped, attempts=len(records),
                   sources={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    (out/"receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf8")
    print(len(records), "attempts")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--server-image", help=argparse.SUPPRESS)
    args = parser.parse_args()
    run(args.output, lab.ROOT/"artifacts"/("nab-"+REV), args.server_image)
