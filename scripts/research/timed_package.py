"""Package the review and its pinned source subset without secrets or public raw data."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from scripts.research.recovery_inference import require
from scripts.research.timed_report import verify

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT/"docs/research/timed-range"


def build(local, public, ablation, output):
    files = {}

    def add(p, target=None):
        files[target or p.relative_to(ROOT).as_posix()] = p.read_bytes()

    for name in ("Dockerfile", ".dockerignore", "requirements-app.lock", "pyproject.toml",
                 "web/index.html", "web/package.json", "web/package-lock.json",
                 "web/tsconfig.json", "web/vite.config.ts", "tests/test_timed_range.py",
                 "tests/test_runtime_app.py", "tests/test_recovery.py"):
        add(ROOT/name)
    for directory in ("src/driftwatch", "web/src", "web/public", "docs/research/frozen-review-20261220",
                      "docs/research/timed-range", "docs/research/independent-run"):
        for p in (ROOT/directory).rglob("*"):
            if p.suffix in (".py", ".json", ".css", ".svg", ".html", ".ts", ".tsx",
                            ".md", ".jsonl", ".ps1", ".csv"):
                add(p)
    for name in ("adaptive_lab", "adaptive_queue", "adaptive_recovery", "adaptive_v2",
                 "compare_recovery", "range_lab", "recovery_experimental", "recovery_inference",
                 "recovery_range", "v2_capture", "v2_lab"):
        add(ROOT/"scripts/research"/(name+".py"))
    for p in (ROOT/"scripts/research").glob("timed_*"):
        if p.suffix in (".py", ".html"):
            add(p)
    files["README.md"] = (b"Open docs/research/timed-range/DriftWatch-comparison.html in a browser. "
                          b"Review evidence/local and evidence/public for the attempt logs. "
                          b"See docs/research/timed-range/README.md for reproduction.\n")
    for directory, name in ((local, "local"), (public, "public")):
        verify(directory)
        for p in directory.iterdir():
            if p.suffix in (".csv", ".json"):
                add(p, f"evidence/{name}/{p.name}")
        for label, expected in json.loads((directory/"receipt.json").read_text())["sources"].items():
            require(any(Path(k).name == label and hashlib.sha256(v).hexdigest() == expected
                        for k, v in files.items()), f"Source changed: {label}")
    add(ablation, "evidence/coverage-only.csv")
    hashes = [f"{hashlib.sha256(v).hexdigest()}  {k}" for k, v in sorted(files.items())]
    files["SHA256SUMS.txt"] = ("\n".join(hashes)+"\n").encode()
    with ZipFile(output, "x", ZIP_DEFLATED) as z:
        for path, data in sorted(files.items()):
            z.writestr(path, data)
    with ZipFile(output) as z:
        require(z.testzip() is None and len(z.namelist()) == len(files), "Invalid ZIP")
    print(len(files), "files", output.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("local", "public", "ablation", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    build(args.local, args.public, args.ablation, args.output)
