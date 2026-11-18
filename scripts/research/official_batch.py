"""Record the confirmatory repetitions robustly on a laptop that sleeps.

Records every scenario (tp-*, er-*) until each has ``--reps`` VALID runs in
testbed/runs/official/. Designed for an operator who closes the laptop at known times:

* blackout windows (``--blackout 06:55-09:05``): never START a run that would overlap
  one; while inside a window, wait (if the laptop sleeps, the wait simply resumes);
* stop for good at ``--until HH:MM`` (no run started that would end after it);
* before each run: ensure Docker is up (starting Docker Desktop if needed), the
  testbed is up and all 5 Prometheus targets are healthy;
* after each run: reject it (move to testbed/runs/rejected/) if k6 failed or the
  sent load has a gap > 5 s (host sleep / Docker pause); it is redone later;
* resumable at any time: valid runs are counted and kept.

Usage: python scripts/research/official_batch.py --reps 3 --blackout 06:55-09:05 --until 13:25
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPECS = ROOT / "testbed" / "scenarios" / "specs"
OFFICIAL = ROOT / "testbed" / "runs" / "official"
REJECTED = ROOT / "testbed" / "runs" / "rejected"
PY = str(ROOT / ".venv" / "Scripts" / "python.exe") if (ROOT / ".venv").exists() else sys.executable
RUN_SECONDS = 600 + 90 + 120  # window + idle gap + start/teardown margin
MAX_GAP = 5
EXPECTED_TARGETS = 6  # prod: front-end, catalogue, user, payment; staging: catalogue, front-end
DOCKER_DESKTOP = r"C:\Program Files\Docker\Docker\Docker Desktop.exe"


def log(message: str) -> None:
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {message}", flush=True)


def at_today(hhmm: str, now: datetime) -> datetime:
    hour, minute = map(int, hhmm.split(":"))
    return now.replace(hour=hour, minute=minute, second=0, microsecond=0)


def blocked_until(now: datetime, windows: list[tuple[str, str]]) -> datetime | None:
    """If a run started now would overlap a blackout window, return when it ends."""

    end = now + timedelta(seconds=RUN_SECONDS)
    for start_s, stop_s in windows:
        start, stop = at_today(start_s, now), at_today(stop_s, now)
        if now < stop and end > start:
            return stop
    return None


def docker_ready() -> bool:
    return subprocess.run(["docker", "info"], capture_output=True).returncode == 0


def ensure_testbed() -> None:
    if not docker_ready():
        log("Docker not running; starting Docker Desktop")
        if os.path.exists(DOCKER_DESKTOP):
            subprocess.Popen([DOCKER_DESKTOP])
        for _ in range(120):
            if docker_ready():
                break
            time.sleep(5)
        else:
            raise SystemExit("Docker did not start")
    subprocess.run(
        ["docker", "compose", "-f", str(ROOT / "testbed/sockshop/compose.yaml"), "up", "-d"],
        capture_output=True,
    )
    for name in ("dwtestbed-catalogue-db-1", "dwtestbed-catalogue-db-staging-1"):
        subprocess.run(["docker", "start", name], capture_output=True)
    for _ in range(120):
        try:
            with urllib.request.urlopen("http://127.0.0.1:9090/api/v1/targets", timeout=5) as r:
                targets = json.loads(r.read())["data"]["activeTargets"]
            if sum(t["health"] == "up" for t in targets) == EXPECTED_TARGETS:
                return
        except OSError:
            pass
        time.sleep(5)
    raise SystemExit("testbed targets not healthy")


def run_is_valid(run_dir: Path) -> tuple[bool, str]:
    manifest = run_dir / "manifest.json"
    if not manifest.exists():
        return False, "no manifest"
    codes = json.loads(manifest.read_text(encoding="utf-8")).get("k6_exit_codes") or {}
    if not codes or any(c != 0 for c in codes.values()):
        return False, f"k6 exit codes {codes}"
    subprocess.run([PY, str(ROOT / "testbed/scenarios/ledger.py"), str(run_dir)], capture_output=True)
    for ledger in run_dir.glob("ledger-*.csv.gz"):
        seconds = set()
        with gzip.open(ledger, "rt", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                seconds.add(int((int(row["unix_ms"]) - float(row["duration_ms"])) // 1000))
        if not seconds:
            return False, f"{ledger.name} empty"
        ordered = sorted(seconds)
        gap = max((b - a - 1 for a, b in zip(ordered, ordered[1:], strict=False)), default=0)
        if gap > MAX_GAP:
            return False, f"{ledger.name}: {gap}s gap in sent load"
    return True, "ok"


def reject(run_dir: Path) -> None:
    """Move an invalid run aside; retry while Windows/OneDrive still holds a file open."""

    for _ in range(12):
        try:
            shutil.move(str(run_dir), REJECTED / run_dir.name)
            return
        except PermissionError:
            time.sleep(5)
    # Still locked: drop its manifest so it can never be counted as valid.
    (run_dir / "manifest.json").unlink(missing_ok=True)
    log(f"could not move {run_dir.name} (file locked); it will be retried next start")


def valid_count(scenario_id: str) -> int:
    return sum(
        1 for d in OFFICIAL.glob(f"{scenario_id}-2*") if (d / "manifest.json").exists()
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reps", type=int, default=3)
    parser.add_argument("--blackout", action="append", default=[], help="HH:MM-HH:MM, repeatable")
    parser.add_argument("--until", default=None, help="HH:MM: start no run that would end later")
    parser.add_argument("--families", default="tp,er")
    args = parser.parse_args()
    windows = [tuple(w.split("-")) for w in args.blackout]
    os.environ["DW_RUNS_DIR"] = str(OFFICIAL)
    OFFICIAL.mkdir(parents=True, exist_ok=True)
    REJECTED.mkdir(parents=True, exist_ok=True)

    for d in OFFICIAL.iterdir():  # leftovers from an interrupted batch
        if d.is_dir() and not run_is_valid(d)[0]:
            log(f"rejecting leftover {d.name}")
            reject(d)

    specs = [p for f in args.families.split(",") for p in sorted(SPECS.glob(f"{f}-*.json"))]
    while True:
        todo = [p for p in specs if valid_count(p.stem) < args.reps]
        if not todo:
            log("all repetitions complete")
            return 0
        # Round-robin: the spec with the fewest valid runs first.
        spec = min(todo, key=lambda p: (valid_count(p.stem), specs.index(p)))
        now = datetime.now()
        if args.until and now + timedelta(seconds=RUN_SECONDS) > at_today(args.until, now):
            log(f"deadline {args.until} reached; {len(todo)} scenarios still need runs (rerun to resume)")
            return 0
        resume = blocked_until(now, windows)
        if resume is not None:
            log(f"blackout: waiting until {resume:%H:%M}")
            while datetime.now() < resume:
                time.sleep(30)  # if the laptop sleeps, this just resumes on wake
            continue
        ensure_testbed()
        log(f"recording {spec.stem} (valid so far {valid_count(spec.stem)}/{args.reps})")
        time.sleep(90)  # idle gap so the previous run cannot leak into this window
        subprocess.run([PY, str(ROOT / "testbed/scenarios/controller.py"), "run", str(spec)])
        newest = max(OFFICIAL.glob(f"{spec.stem}-2*"), key=lambda d: d.name, default=None)
        if newest is not None:
            ok, why = run_is_valid(newest)
            if not ok:
                log(f"REJECTED {newest.name}: {why}")
                reject(newest)
            else:
                log(f"valid {newest.name}")


if __name__ == "__main__":
    raise SystemExit(main())
