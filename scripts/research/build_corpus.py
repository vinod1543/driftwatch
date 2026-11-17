"""Build the pinned ADR corpus from the Su et al. (2026) replication package.

For every ADR file behind the 1,317 status-corrected decisions:
  1. resolve its full path from ``adr_selected_projects.csv``;
  2. pin the repository to its last commit on or before 2025-09-02 (Su et al.'s
     collection date) using the GitHub API via the ``gh`` CLI;
  3. download the file at that commit and record SHA-256, licence and size.

Outputs:
  data/corpus/su2026/manifest.csv   committed: URLs, commits, hashes, licences
  data/corpus/su2026/raw/...        local only (gitignored): ADR text

Usage: python scripts/research/build_corpus.py [--workers 8]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import subprocess
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "data" / "external" / "su2026" / "replication_package_ADR.zip"
OUT = ROOT / "data" / "corpus" / "su2026"
PIN_UNTIL = "2025-09-02T23:59:59Z"
PREFIX = "replication_package_ADR/replication_package/"


def read_csv(archive: zipfile.ZipFile, member: str) -> list[dict[str, str]]:
    with archive.open(PREFIX + member) as handle:
        return list(csv.DictReader(io.TextIOWrapper(handle, encoding="utf-8")))


def gh_json(endpoint: str) -> object:
    result = subprocess.run(
        ["gh", "api", endpoint], capture_output=True, text=True, encoding="utf-8"
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip()[:300])
    return json.loads(result.stdout)


def pin_repo(owner: str, repo: str) -> dict[str, str]:
    info: dict[str, str] = {"owner": owner, "repo": repo}
    try:
        meta = gh_json(f"repos/{owner}/{repo}")
        info["licence"] = ((meta.get("license") or {}).get("spdx_id")) or "NONE"  # type: ignore[union-attr]
        info["default_branch"] = meta.get("default_branch", "")  # type: ignore[union-attr]
        commits = gh_json(f"repos/{owner}/{repo}/commits?until={PIN_UNTIL}&per_page=1")
        info["commit"] = commits[0]["sha"] if commits else ""  # type: ignore[index]
        info["error"] = "" if info["commit"] else "no commit before pin date"
    except RuntimeError as exc:
        info.update(licence="UNKNOWN", commit="", error=str(exc))
    return info


def fetch(owner: str, repo: str, commit: str, path: str) -> bytes | None:
    url = f"https://raw.githubusercontent.com/{owner}/{repo}/{commit}/{urllib.parse.quote(path)}"
    try:
        with urllib.request.urlopen(url, timeout=30) as response:  # noqa: S310
            return response.read()
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    with zipfile.ZipFile(PACKAGE) as archive:
        decisions = read_csv(archive, "Results/llms/judge_marco_statuscorrection.csv")
        projects = read_csv(archive, "Data_collection/adr_selected_projects.csv")

    paths: dict[tuple[str, str], list[str]] = {}
    for row in projects:
        key = (f"{row['OWNER']}--{row['REPO']}", Path(row["ADR_file"]).name)
        paths.setdefault(key, []).append(row["ADR_file"])

    wanted = sorted({(d["Repo_Name"], d["md_Name"]) for d in decisions})
    repos = sorted({name for name, _ in wanted})
    with ThreadPoolExecutor(args.workers) as pool:
        pins = dict(zip(repos, pool.map(lambda n: pin_repo(*n.split("--", 1)), repos), strict=True))

    def build(item: tuple[str, str]) -> dict[str, str]:
        repo_name, md_name = item
        pin = pins[repo_name]
        candidates = paths.get(item, [])
        row = {
            "repo_name": repo_name,
            "md_name": md_name,
            "path": candidates[0] if len(candidates) == 1 else "",
            "commit": pin["commit"],
            "licence": pin["licence"],
            "status": "",
            "sha256": "",
            "bytes": "",
            "url": "",
        }
        if len(candidates) != 1:
            row["status"] = f"AMBIGUOUS_PATH:{len(candidates)}"
            return row
        if not pin["commit"]:
            row["status"] = f"PIN_FAILED:{pin['error'][:80]}"
            return row
        data = fetch(pin["owner"], pin["repo"], pin["commit"], row["path"])
        row["url"] = f"https://github.com/{pin['owner']}/{pin['repo']}/blob/{pin['commit']}/{row['path']}"
        if data is None:
            row["status"] = "FETCH_FAILED"
            return row
        target = OUT / "raw" / repo_name / row["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        row.update(status="OK", sha256=hashlib.sha256(data).hexdigest(), bytes=str(len(data)))
        return row

    with ThreadPoolExecutor(args.workers) as pool:
        rows = list(pool.map(build, wanted))

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "manifest.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    status: dict[str, int] = {}
    for row in rows:
        key = row["status"].split(":")[0]
        status[key] = status.get(key, 0) + 1
    print(f"{len(rows)} ADR files from {len(repos)} repos: {status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
