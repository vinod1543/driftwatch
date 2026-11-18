"""Fetch the Sock Shop source code for the image versions the testbed runs.

Builds the "codebase" input of the Su et al. (2026) static baseline: one record per
text source file ({file_path, file_content}), mirroring their codebase JSON format.
Versions match testbed/sockshop/compose.yaml image tags; resolved commit SHAs are
recorded. Sock Shop is Apache-2.0; the source is cached locally (gitignored) and only
the manifest is committed.

Output: data/external/sockshop-src/codebase.json (local), manifest.json (committed)
Usage: python scripts/research/fetch_sockshop_src.py
"""

from __future__ import annotations

import io
import json
import os
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "external" / "sockshop-src"
# repo -> tag, matching the compose image tags of the testbed.
REPOS = {
    "front-end": "0.3.12", "catalogue": "0.3.5", "user": "0.4.4", "payment": "0.4.3",
    "carts": "0.4.8", "orders": "0.4.7", "shipping": "0.4.8", "queue-master": "0.3.1",
}
TEXT_EXT = {".js", ".go", ".java", ".json", ".yml", ".yaml", ".xml", ".html", ".md", ".sql", ".properties", ".sh"}
SKIP_DIRS = {"node_modules", "vendor", "dist", "build", ".git", "target"}
MAX_FILE = 200 * 1024

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env", override=False)
except ImportError:
    pass


def get(url: str) -> bytes:
    headers = {"User-Agent": "driftwatch-research/0.1", "Accept": "application/vnd.github+json"}
    token = os.environ.get("DRIFTWATCH_GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as r:  # noqa: S310
        return r.read()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    records, manifest = [], {}
    for repo, tag in REPOS.items():
        ref = json.loads(get(f"https://api.github.com/repos/microservices-demo/{repo}/commits/{tag}"))
        sha = ref["sha"]
        archive = get(f"https://api.github.com/repos/microservices-demo/{repo}/tarball/{sha}")
        kept = 0
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
            for member in tar.getmembers():
                if not member.isfile() or member.size > MAX_FILE:
                    continue
                parts = member.name.split("/")[1:]  # drop the archive's top-level folder
                if not parts or any(p in SKIP_DIRS for p in parts):
                    continue
                name = parts[-1]
                if Path(name).suffix.lower() not in TEXT_EXT and name != "Dockerfile":
                    continue
                content = tar.extractfile(member).read().decode("utf-8", errors="replace")
                records.append({"file_path": f"{repo}/{'/'.join(parts)}", "file_content": content})
                kept += 1
        manifest[repo] = {"tag": tag, "commit": sha, "files": kept}
        print(f"{repo:13s} {tag:7s} {sha[:10]} {kept} files")
    (OUT / "codebase.json").write_text(json.dumps(records), encoding="utf-8")
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"{len(records)} files total")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
