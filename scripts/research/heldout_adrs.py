"""Pin and screen a repository-disjoint ADR pilot without cloud model calls."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from driftwatch.runtime.extract import SCREEN_VERSION, clean, extract_assumptions  # noqa: E402
from driftwatch.runtime.grounding import BOUND  # noqa: E402
from driftwatch.runtime.llm import Completion  # noqa: E402

SOURCES = {
    "backstage/backstage": ("docs/architecture-decisions", "1c8d39fbca5e9443db44055ccf5475d1f32dfeb8"),
    "grafana/oats": ("docs/adr", "1ba44c0074c8b23db2fa00d75384f8113ae80ef4"),
    "microsoft/agent-governance-toolkit": ("docs/adr", "4545eb1422064064acc067721d857727a13c3a65"),
    "oaknational/oak-open-curriculum-ecosystem": ("docs/architecture/architectural-decisions",
                                                 "89448762b5904ff4c4c35db1332b0a630243bfb1"),
}
MODEL = "qwen2.5:1.5b-instruct"
LOCAL = "http://127.0.0.1:11434/api/"
ARCHIVE = ROOT / "artifacts" / "heldout"


def response_dir(folder):
    if folder.resolve() == (ROOT / "docs/research/validation2/heldout").resolve():
        return ARCHIVE
    return ARCHIVE / digest(str(folder.resolve()).encode())[:16]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def get(url, data=None):
    request = urllib.request.Request(url, data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=150) as response:
        return response.read()


def pin():
    with (ROOT / "data/corpus/su2026/manifest.csv").open(encoding="utf-8-sig") as f:
        old = list(csv.DictReader(f))
    repos = {r["repo_name"].replace("--", "/").casefold() for r in old}
    hashes = {r["sha256"] for r in old}
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    manifest = []
    for repo, (folder, sha) in SOURCES.items():
        if repo.casefold() in repos:
            raise ValueError(f"Repository overlap: {repo}")
        listing = json.loads(get(f"https://api.github.com/repos/{repo}/contents/{folder}?ref={sha}"))
        paths = [r["path"] for r in listing if r["type"] == "file"
                 and re.match(r"^(adr[-_]?)?\d+.*\.md$", r["name"], re.I)
                 and "template" not in r["name"].lower()]
        if not paths:
            raise ValueError(f"No decisions found in {repo}")
        for path in sorted(paths, key=lambda p: digest(("20261214|" + p).encode()))[:8]:
            raw = get(f"https://raw.githubusercontent.com/{repo}/{sha}/{path}")
            h = digest(raw)
            if h in hashes:
                raise ValueError(f"Duplicate document: {repo}/{path}")
            hashes.add(h)
            (ARCHIVE / h).write_bytes(raw)
            manifest.append(dict(id=h[:12], sha256=h, repo=repo, path=path, commit=sha,
                                 url=f"https://github.com/{repo}/blob/{sha}/{path}",
                                 characters=len(raw.decode("utf-8-sig"))))
    return manifest


class LocalScreen:
    model = MODEL

    def complete(self, messages, *, temperature=0.0):
        data = json.dumps(dict(model=self.model, stream=False, format="json", keep_alive="2m",
                               messages=[dict(role=m.role, content=m.content) for m in messages],
                               options=dict(seed=20261214, num_ctx=4096, num_predict=512,
                                            temperature=temperature, num_thread=3))).encode()
        result = json.loads(get(LOCAL + "chat", data))
        self.last = result
        if result.get("done_reason") == "length":
            raise ValueError("generation_limit")
        return Completion(result["message"]["content"], self.model, digest(data),
                          result["total_duration"] / 1e9, {})


def audit(folder):
    """Recover verifiable classification metadata without publishing source passages."""
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
    records = {r["id"]: r for r in map(json.loads, (folder / "screen.jsonl").read_text().splitlines())}
    output = []
    for doc in manifest:
        record = records[doc["id"]]
        if record["status"] != "parsed":
            continue
        raw = (ARCHIVE / doc["sha256"]).read_bytes()
        if digest(raw) != doc["sha256"]:
            raise ValueError("ADR changed")
        text = raw.decode("utf-8-sig")[:4000]
        response = json.loads((response_dir(folder) / (doc["id"] + ".json")).read_text(encoding="utf8"))
        items = json.loads(response["message"]["content"])["assumptions"]
        rows = [clean(item, text) for item in items]
        if (len(rows) != record["candidates"] or sum(r["quote_verified"] for r in rows) != record["verified"]
                or sum(r["quote_verified"] and r["evidence_source"] == "RUNTIME"
                       for r in rows) != record["verified_runtime"]):
            raise ValueError("Saved model response and screen disagree")
        for i, r in enumerate(rows):
            quote = r.pop("quote")
            r.pop("paraphrase")
            output.append(dict(id=doc["id"], index=i, quote_sha256=digest(quote.encode()),
                               exact_offset=text.find(quote), characters=len(quote), **r))
    with (folder / "predictions.jsonl").open("x", encoding="utf8") as f:
        for row in output:
            print(json.dumps(row), file=f)


def screen(folder):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
    tag = next(m for m in json.loads(get(LOCAL + "tags"))["models"] if m["name"] == MODEL)
    out = folder / "screen.jsonl"
    done = {json.loads(line)["id"] for line in out.read_text().splitlines()} if out.exists() else set()
    for r in manifest:
        if r["id"] in done:
            continue
        path = ARCHIVE / r["sha256"]
        raw = path.read_bytes() if path.exists() else get(
            f"https://raw.githubusercontent.com/{r['repo']}/{r['commit']}/{r['path']}")
        if digest(raw) != r["sha256"]:
            raise ValueError("ADR changed")
        ARCHIVE.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_bytes(raw)
        doc = raw.decode("utf-8-sig")[:4000]
        record = dict(id=r["id"], model=MODEL, model_digest=tag["digest"], prompt=SCREEN_VERSION,
                      bound_patterns=len(BOUND.findall(doc)), characters_read=len(doc))
        client = LocalScreen()
        try:
            candidates, completion = extract_assumptions(client, doc)
            raw_candidates = json.loads(completion.text)["assumptions"]
            if not isinstance(raw_candidates, list) or len(candidates) != len(raw_candidates):
                raise ValueError("invalid_schema")
            record.update(status="parsed", prompt_hash=completion.request_hash,
                          candidates=len(candidates), verified=sum(x["quote_verified"] for x in candidates),
                          verified_runtime=sum(x["quote_verified"] and x["evidence_source"] == "RUNTIME"
                                               for x in candidates),
                          verified_runtime_bounds=sum(x["quote_verified"] and x["evidence_source"] == "RUNTIME"
                                                      and bool(BOUND.search(x["quote"])) for x in candidates))
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            record.update(status="invalid_output", error=type(exc).__name__)
        response_dir(folder).mkdir(parents=True, exist_ok=True)
        (response_dir(folder) / (r["id"] + ".json")).write_text(json.dumps(client.last), encoding="utf8")
        with out.open("a", encoding="utf8") as f:
            print(json.dumps(record), file=f)
        print(r["id"], record["status"], record.get("verified_runtime"), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--audit", action="store_true", help="Read saved local responses without running the model")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    dest = args.out / "manifest.json"
    if args.audit:
        audit(args.out)
        sys.exit(0)
    if not dest.exists():
        rows = pin()
        dest.write_text(json.dumps(rows, indent=2), encoding="utf8")
    screen(args.out)
    if not (args.out / "predictions.jsonl").exists():
        audit(args.out)
