"""Scenario controller for the DriftWatch runtime testbed (standard library only).

Runs one scenario against the running Sock Shop testbed:
  * launches k6 (Docker) with the scenario's load phases;
  * applies timed telemetry actions by rewriting Prometheus file_sd target files
    (withdraw = telemetry outage while the service keeps serving);
  * restores targets afterwards, even on failure;
  * writes a run directory with manifest, action log, raw k6 output and an
    independently derived per-second achieved-request series.

Ground truth never comes from Prometheus or DriftWatch: it is derived from k6's
own completed-request records and the controller's action log.

Usage:
  python testbed/scenarios/controller.py run testbed/scenarios/specs/<id>.json
  python testbed/scenarios/controller.py truth runs/<run-dir>
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGETS_DIR = ROOT / "testbed" / "sockshop" / "prometheus" / "targets"
LOAD_SCRIPT = ROOT / "testbed" / "load" / "phases.js"
RUNS_DIR = Path(os.environ.get("DW_RUNS_DIR") or ROOT / "testbed" / "runs").resolve()  # absolute: Docker treats relative -v paths as volume names
K6_IMAGE = "grafana/k6:1.3.0"
NETWORK_PREFIX = "dwtestbed_"
COMPOSE_PROJECT = "dwtestbed"
NETTOOLS_IMAGE = "ghcr.io/alexei-led/pumba-alpine-nettools:latest"  # provides tc


def netem(container: str, op: str, delay_ms: int = 0) -> None:
    """Add (op="add") or remove (op="del") a fixed egress delay on a container's eth0."""

    cmd = ["docker", "run", "--rm", "--net", f"container:{container}", "--cap-add", "NET_ADMIN",
           "--entrypoint", "tc", NETTOOLS_IMAGE, "qdisc", op, "dev", "eth0", "root"]
    if op == "add":
        cmd += ["netem", "delay", f"{delay_ms}ms"]
    subprocess.run(cmd, capture_output=True, timeout=120, check=(op == "add"))


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


class TargetFiles:
    """Snapshot/modify/restore Prometheus file_sd target groups."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.original = {p.name: p.read_text(encoding="utf-8") for p in directory.glob("*.json")}

    def withdraw(self, file: str, target: str) -> None:
        path = self.directory / f"{file}.json"
        groups = json.loads(path.read_text(encoding="utf-8"))
        for group in groups:
            group["targets"] = [t for t in group["targets"] if t != target]
        _write_atomic(path, json.dumps(groups, indent=2))

    def restore(self) -> None:
        for name, text in self.original.items():
            _write_atomic(self.directory / name, text)


def run(spec_path: Path) -> Path:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    run_id = f"{spec['scenario_id']}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True)
    loads = spec["loads"]
    total_seconds = max(sum(phase["seconds"] for phase in load["phases"]) for load in loads)
    actions_log: list[dict] = []
    targets = TargetFiles(TARGETS_DIR)

    manifest = {
        "run_id": run_id,
        "scenario": spec,
        "scenario_sha256": hashlib.sha256(spec_path.read_bytes()).hexdigest(),
        "git_commit": _git_commit(),
        "k6_image": K6_IMAGE,
        "load_script_sha256": hashlib.sha256(LOAD_SCRIPT.read_bytes()).hexdigest(),
        "controller_started_at": utc_now(),
    }

    def k6_cmd(load: dict) -> list[str]:
        name = load["name"]
        return [
            "docker", "run", "--rm",
            "--network", NETWORK_PREFIX + load.get("network", "prod"),
            "-v", f"{LOAD_SCRIPT.parent}:/scripts:ro",
            "-v", f"{run_dir}:/out",
            "-e", f"PHASES={json.dumps(load['phases'])}",
            "-e", f"TARGET={load['target']}",
            "-e", f"PATHS={','.join(load.get('paths', ['/']))}",
            "-e", f"MAX_VU_FACTOR={int(load.get('max_vu_factor', 8))}",
            K6_IMAGE, "run", "--quiet",
            "--out", f"json=/out/k6-{name}.json",
            "--summary-export", f"/out/k6-{name}-summary.json",
            "/scripts/phases.js",
        ]

    def apply_actions(start: float) -> None:
        for action in sorted(spec.get("telemetry_actions", []), key=lambda a: a["at_seconds"]):
            delay = start + action["at_seconds"] - time.time()
            if delay > 0:
                time.sleep(delay)
            if action["action"] == "withdraw":
                targets.withdraw(action["file"], action["target"])
            elif action["action"] == "restore":
                targets.restore()
            elif action["action"] == "delay":
                # Latency injection: tc netem on the target container's egress, applied from
                # a helper container sharing its network namespace; removed after `seconds`.
                target = f"{COMPOSE_PROJECT}-{action['service']}-1"
                netem(target, "add", int(action["ms"]))
                delayed.add(target)
                timer = threading.Timer(float(action["seconds"]), netem, args=(target, "del"))
                timer.daemon = True
                timer.start()
                timers.append(timer)
            elif action["action"] in ("stop", "start"):
                # Fault injection: stop/start a testbed container (e.g. a database).
                name = f"{COMPOSE_PROJECT}-{action['service']}-1"
                subprocess.run(["docker", action["action"], name], check=True, capture_output=True)
                if action["action"] == "stop":
                    stopped.add(name)
                else:
                    stopped.discard(name)
            else:
                raise ValueError(f"unknown action {action['action']}")
            actions_log.append({**action, "applied_at": utc_now(), "applied_unix": time.time()})

    processes: dict[str, subprocess.Popen] = {}
    stopped: set[str] = set()
    delayed: set[str] = set()
    timers: list[threading.Timer] = []
    try:
        manifest["load_started_unix"] = time.time()
        manifest["load_started_at"] = utc_now()
        worker = threading.Thread(
            target=apply_actions, args=(manifest["load_started_unix"],), daemon=True
        )
        worker.start()
        for load in loads:
            log = (run_dir / f"k6-{load['name']}-stdout.log").open("w", encoding="utf-8")
            processes[load["name"]] = subprocess.Popen(
                k6_cmd(load), stdout=log, stderr=subprocess.STDOUT, text=True
            )
        deadline = time.time() + total_seconds + 300
        manifest["k6_exit_codes"] = {
            name: proc.wait(timeout=max(1, deadline - time.time()))
            for name, proc in processes.items()
        }
        worker.join(timeout=5)
    finally:
        for proc in processes.values():
            if proc.poll() is None:
                proc.kill()
        targets.restore()
        for timer in timers:
            timer.cancel()
        for name in sorted(delayed):  # always remove injected delays
            netem(name, "del")
        for name in sorted(stopped):  # never leave the testbed broken
            subprocess.run(["docker", "start", name], capture_output=True)
        manifest["containers_restarted"] = sorted(stopped)
        manifest["targets_restored_at"] = utc_now()
        manifest["load_finished_unix"] = time.time()
        manifest["load_finished_at"] = utc_now()
        (run_dir / "actions.json").write_text(json.dumps(actions_log, indent=2), encoding="utf-8")
        (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    failed = {n: c for n, c in manifest.get("k6_exit_codes", {}).items() if c != 0}
    if failed or "k6_exit_codes" not in manifest:
        raise SystemExit(f"k6 failed in {run_dir.name}: {failed or 'no exit codes'}; see k6-*-stdout.log")
    derive_truth(run_dir)
    return run_dir


def derive_truth(run_dir: Path) -> list[Path]:
    """Per-second achieved completed-request counts per load, from k6's own records."""

    outputs = []
    for raw in sorted(run_dir.glob("k6-*.json")) + sorted(run_dir.glob("k6-*.json.gz")):
        if raw.name.endswith("-summary.json"):
            continue
        name = raw.name.removeprefix("k6-").removesuffix(".gz").removesuffix(".json")
        outputs.append(_truth_for(raw, run_dir / f"truth-{name}.csv"))
    return outputs


def _truth_for(raw: Path, out: Path) -> Path:
    counts: Counter[int] = Counter()
    compressed = raw.suffix == ".gz"
    handle = gzip.open(raw, "rt", encoding="utf-8") if compressed else raw.open(encoding="utf-8")
    with handle:
        for line in handle:
            if '"http_reqs"' not in line or '"Point"' not in line:
                continue
            record = json.loads(line)
            if record.get("type") != "Point" or record.get("metric") != "http_reqs":
                continue
            stamp = datetime.fromisoformat(record["data"]["time"].replace("Z", "+00:00"))
            counts[int(stamp.timestamp())] += int(record["data"]["value"])
    with out.open("w", encoding="utf-8") as dst:
        dst.write("unix_second,completed_requests\n")
        if counts:
            for second in range(min(counts), max(counts) + 1):
                dst.write(f"{second},{counts.get(second, 0)}\n")
    if not compressed:
        with raw.open("rb") as src, gzip.open(raw.with_name(raw.name + ".gz"), "wb") as gz:
            gz.writelines(src)
        raw.unlink()
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run").add_argument("spec", type=Path)
    sub.add_parser("truth").add_argument("run_dir", type=Path)
    args = parser.parse_args(argv)
    if args.command == "run":
        print(run(args.spec))
    else:
        print(derive_truth(args.run_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
