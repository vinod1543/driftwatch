"""Controlled local workload. Requires Docker's postgres:17 image and psycopg."""

import argparse
import hashlib
import json
import math
import random
import re
import secrets
import subprocess
import time
from pathlib import Path

import psycopg


def docker(*args):
    return subprocess.check_output(["docker", *args], timeout=60, text=True).strip()


def arrivals():
    rng = random.Random(231226)
    for queue in range(12):
        # Four classes, three staggered queues each. Six completions per poll.
        peak = 5+queue % 3*6
        for slot in range(31):
            n = rng.randint(2, 5)
            if queue//3 == 1 and slot in (peak, peak+7):
                n += 10
            if queue//3 == 2 and peak <= slot < peak+6:
                n += 6
            if queue//3 == 3 and slot in (peak, peak+5):
                n += 21
            yield queue, slot, n


def capture(out):
    if out.exists():
        raise FileExistsError(out)
    image = docker("image", "inspect", "postgres:17", "--format", "{{.Id}}")
    password = secrets.token_urlsafe(32)
    cid = docker("run", "--rm", "-d", "--pull", "never", "-p", "127.0.0.1::5432",
                 "--tmpfs", "/var/lib/postgresql/data", "-e", "POSTGRES_PASSWORD="+password, image)
    if not re.fullmatch("[a-f0-9]{64}", cid):
        raise RuntimeError("Missing container receipt")
    try:
        host, port = docker("port", cid, "5432/tcp").split(":")
        if host != "127.0.0.1":
            raise RuntimeError("Unexpected host")
        for _ in range(60):
            try:
                conn = psycopg.connect(host=host, port=port, user="postgres", password=password,
                                       connect_timeout=2)
                break
            except psycopg.OperationalError:
                time.sleep(.5)
        else:
            raise RuntimeError("Local database unavailable")
        with conn:
            version = conn.execute("SHOW server_version").fetchone()[0]
            conn.execute("CREATE TEMP TABLE waiting (id bigserial, q int)")
            schedule = {(q, i): n for q, i, n in arrivals()}
            ledger = []
            start = math.ceil(time.time())+2
            for i in range(31):
                due = start+5*i
                lead = 0.40 if i == 1 else 0.85
                time.sleep(max(0, due-lead-time.time()))
                for q in range(12):
                    n = schedule[q, i]
                    conn.execute("INSERT INTO waiting(q) SELECT %s FROM generate_series(1,%s)",
                                 (q, n))
                    done = conn.execute("DELETE FROM waiting WHERE id IN "
                                        "(SELECT id FROM waiting WHERE q=%s ORDER BY id LIMIT 6)",
                                        (q,)).rowcount
                    depth = conn.execute("SELECT count(*) FROM waiting WHERE q=%s", (q,)).fetchone()[0]
                    stamp = round(time.time()-start, 3)
                    if not 5*i-1 < stamp <= 5*i:
                        raise RuntimeError("Missed poll deadline")
                    ledger.append([q, i, n, done, depth, stamp])
                conn.commit()
                print(f"Poll {i+1}/31", flush=True)
        receipt = dict(start=start, image=image, server=version, ledger=ledger,
                       source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
        with out.open("x", encoding="utf8") as stream:
            json.dump(receipt, stream, indent=2)
    finally:
        docker("rm", "-f", cid)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    capture(parser.parse_args().output)
