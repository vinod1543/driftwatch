"""Read-only GitHub access for ADR discovery (standard library only).

Uses the REST API with an optional token (DRIFTWATCH_GITHUB_TOKEN: a fine-grained,
read-only personal access token). Public repositories also work without a token at
GitHub's lower unauthenticated rate limit. Everything is read at a pinned commit, so
each ADR passage can be cited as an immutable blob URL with a line number.
"""

from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable

API = "https://api.github.com"
_NAME = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
# Directory conventions used by ADR tooling (adr-tools, MADR, log4brains, ...).
_ADR_DIR = re.compile(
    r"(^|/)(adr|adrs|decisions|decision-records|architecture[-_ ]?decisions?|architecture/decisions|"
    r"doc/arch|docs/arch|docs/architecture|design/decisions)(/|$)",
    re.IGNORECASE,
)
_ADR_FILE = re.compile(r"\.(md|markdown|adoc|rst)$", re.IGNORECASE)
MAX_FILE_BYTES = 512 * 1024


class GitHubError(RuntimeError):
    pass


@dataclass(frozen=True)
class AdrFile:
    path: str
    blob_sha: str
    size: int


def parse_repo(text: str) -> tuple[str, str]:
    """Accept 'owner/name' or a github.com URL."""

    text = text.strip().rstrip("/").removesuffix(".git").rstrip("/")
    text = re.sub(r"^https?://github\.com/", "", text)
    parts = text.split("/")
    if len(parts) != 2 or not all(_NAME.fullmatch(p) and p.strip(".") for p in parts):
        raise GitHubError("expected 'owner/name' or https://github.com/owner/name")
    return parts[0], parts[1]


def is_adr_path(path: str) -> bool:
    name = path.rsplit("/", 1)[-1].lower()
    if not _ADR_FILE.search(name) or name in {"readme.md", "index.md", "template.md"}:
        return False
    return bool(_ADR_DIR.search(path.rsplit("/", 1)[0])) or bool(re.match(r"^(adr|\d{3,4})[-_]", name))


def line_of(document: str, quote: str) -> int | None:
    """1-based line where a verbatim quote starts (whitespace-insensitive)."""

    words = quote.split()
    if not words:
        return None
    pattern = r"\s+".join(re.escape(w) for w in words[:8])
    match = re.search(pattern, document)
    return document.count("\n", 0, match.start()) + 1 if match else None


class GitHubClient:
    def __init__(self, token: str | None = None, *, opener: Callable[..., Any] | None = None) -> None:
        self.token = token if token is not None else os.environ.get("DRIFTWATCH_GITHUB_TOKEN") or None
        self._open = opener or urllib.request.urlopen

    def _get(self, path: str) -> Any:
        request = urllib.request.Request(
            f"{API}{path}",
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "driftwatch-research/0.1",
                "X-GitHub-Api-Version": "2022-11-28",
                **({"Authorization": f"Bearer {self.token}"} if self.token else {}),
            },
        )
        try:
            with self._open(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            hint = " (rate limit: set DRIFTWATCH_GITHUB_TOKEN)" if exc.code in (403, 429) else ""
            raise GitHubError(f"GitHub {path}: HTTP {exc.code}{hint}") from exc
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise GitHubError(f"GitHub {path}: {exc}") from exc

    def head(self, owner: str, name: str) -> tuple[str, str]:
        """(default_branch, commit_sha) of the repository's current head."""

        try:
            repo = self._get(f"/repos/{owner}/{name}")
            branch = repo["default_branch"]
            commit = self._get(f"/repos/{owner}/{name}/commits/{urllib.parse.quote(branch, safe='')}")
            return branch, commit["sha"]
        except (KeyError, TypeError) as exc:
            raise GitHubError(f"unexpected GitHub response: {exc}") from exc

    def adr_files(self, owner: str, name: str, commit: str) -> list[AdrFile]:
        tree = self._get(f"/repos/{owner}/{name}/git/trees/{commit}?recursive=1")
        if not isinstance(tree, dict) or not isinstance(tree.get("tree", []), list):
            raise GitHubError("unexpected GitHub tree response")
        if tree.get("truncated"):
            raise GitHubError("repository tree too large to list in one call")
        return sorted(
            (AdrFile(e["path"], e["sha"], int(e.get("size", 0)))
             for e in tree.get("tree", [])
             if e.get("type") == "blob" and is_adr_path(e["path"]) and int(e.get("size", 0)) <= MAX_FILE_BYTES),
            key=lambda f: f.path,
        )

    def read(self, owner: str, name: str, blob_sha: str) -> str:
        blob = self._get(f"/repos/{owner}/{name}/git/blobs/{blob_sha}")
        if blob.get("encoding") != "base64":
            raise GitHubError("unexpected blob encoding")
        return base64.b64decode(blob["content"]).decode("utf-8", errors="replace")

    @staticmethod
    def blob_url(owner: str, name: str, commit: str, path: str, line: int | None = None) -> str:
        url = f"https://github.com/{owner}/{name}/blob/{commit}/{urllib.parse.quote(path)}"
        return f"{url}#L{line}" if line else url
