"""GitHub ADR sources for the product: connect, sync, list, extract (read-only).

Sync pins the repository head commit and records, per ADR file, whether it is NEW,
CHANGED, UNCHANGED or DELETED since the previous sync, so changed decisions can be
flagged for review. Extraction reads the ADR at its synced blob and returns candidate
assumptions with verbatim-quote verification and permanent line links; a human then
chooses which ones to track (which creates a runtime assumption).
"""

from __future__ import annotations

import time
import uuid
from collections import OrderedDict, deque
from typing import Callable

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..runtime.extract import INFER_VERSION, SCREEN_VERSION, extract_assumptions, infer_assumptions
from ..runtime.github import GitHubClient, GitHubError, line_of, parse_repo
from ..runtime.llm import ChatClient, LLMError
from .models import GitHubAdrDocument, GitHubRepository, iso, utcnow
from .runtime_checks import RuntimeCheckError, RuntimeNotFound, default_llm

CACHE_SIZE = 256
AI_CALLS_PER_MINUTE = 30


class RepoInput(BaseModel):
    repository: str = Field(min_length=3, max_length=200, description="owner/name or a github.com URL")


def repo_public(row: GitHubRepository, documents: list[GitHubAdrDocument] | None = None) -> dict:
    out = {
        "id": row.id, "owner": row.owner, "name": row.name, "default_branch": row.default_branch,
        "last_commit": row.last_commit, "last_synced_at": iso(row.last_synced_at), "last_error": row.last_error,
        "url": f"https://github.com/{row.owner}/{row.name}",
    }
    if documents is not None:
        out["adr_count"] = sum(d.change != "DELETED" for d in documents)
        out["changed_count"] = sum(d.change in ("NEW", "CHANGED") for d in documents)
    return out


def doc_public(row: GitHubAdrDocument, repo: GitHubRepository) -> dict:
    return {
        "id": row.id, "path": row.path, "commit": row.commit, "change": row.change,
        "synced_at": iso(row.synced_at),
        "url": GitHubClient.blob_url(repo.owner, repo.name, row.commit, row.path),
    }


class GitHubSources:
    def __init__(
        self,
        store,
        *,
        github: Callable[[], GitHubClient] = GitHubClient,
        llm: Callable[[], ChatClient] = default_llm,
    ) -> None:
        self.engine, self.workspace = store.engine, store.settings.workspace_id
        self.github, self.llm = github, llm
        # (kind, blob sha, prompt version) -> result; blob SHAs are content hashes, so a
        # changed ADR always misses the cache. Bounded to avoid unbounded growth.
        self._cache: OrderedDict[tuple[str, str, str], dict] = OrderedDict()
        self.clock = time.monotonic
        self._ai_calls: deque[float] = deque()

    def _throttle(self) -> None:
        """Limit model calls (cache misses) per minute so a click-happy UI cannot burn the quota."""

        now = self.clock()
        while self._ai_calls and now - self._ai_calls[0] > 60.0:
            self._ai_calls.popleft()
        if len(self._ai_calls) >= AI_CALLS_PER_MINUTE:
            raise RuntimeCheckError("too many AI requests in the last minute; wait a moment and retry")
        self._ai_calls.append(now)

    def _cached(self, key: tuple[str, str, str], compute) -> dict:
        if key in self._cache:
            self._cache.move_to_end(key)
            return {**self._cache[key], "cached": True}
        self._throttle()
        result = compute()
        self._cache[key] = result
        if len(self._cache) > CACHE_SIZE:
            self._cache.popitem(last=False)
        return {**result, "cached": False}

    def _repo(self, session: Session, repo_id: str) -> GitHubRepository:
        row = session.scalar(select(GitHubRepository).where(
            GitHubRepository.id == repo_id, GitHubRepository.workspace_id == self.workspace))
        if row is None:
            raise RuntimeNotFound("repository not found")
        return row

    def _docs(self, session: Session, repo_id: str) -> list[GitHubAdrDocument]:
        return list(session.scalars(select(GitHubAdrDocument).where(GitHubAdrDocument.repo_id == repo_id)
                                    .order_by(GitHubAdrDocument.path)))

    def list(self) -> list[dict]:
        with Session(self.engine) as session:
            rows = session.scalars(select(GitHubRepository).where(GitHubRepository.workspace_id == self.workspace)
                                   .order_by(GitHubRepository.created_at)).all()
            return [repo_public(r, self._docs(session, r.id)) for r in rows]

    def connect(self, body: RepoInput) -> dict:
        try:
            owner, name = parse_repo(body.repository)
        except GitHubError as exc:
            raise RuntimeCheckError(str(exc)) from exc
        with Session(self.engine) as session, session.begin():
            row = session.scalar(select(GitHubRepository).where(
                GitHubRepository.workspace_id == self.workspace, GitHubRepository.owner == owner,
                GitHubRepository.name == name))
            if row is None:
                row = GitHubRepository(id=str(uuid.uuid4()), workspace_id=self.workspace, owner=owner, name=name,
                                       created_at=utcnow())
                session.add(row)
            repo_id = row.id
        return self.sync(repo_id)

    def sync(self, repo_id: str) -> dict:
        with Session(self.engine) as session:
            repo = self._repo(session, repo_id)
            owner, name = repo.owner, repo.name
        client = self.github()
        try:
            branch, commit = client.head(owner, name)
            files = client.adr_files(owner, name, commit)
            error = None
        except GitHubError as exc:
            branch = commit = None
            files, error = [], str(exc)[:500]
        with Session(self.engine) as session, session.begin():
            repo = self._repo(session, repo_id)
            repo.last_synced_at, repo.last_error = utcnow(), error
            if error is None:
                repo.default_branch, repo.last_commit = branch, commit
                existing = {d.path: d for d in self._docs(session, repo_id)}
                seen = set()
                for f in files:
                    seen.add(f.path)
                    doc = existing.get(f.path)
                    if doc is None:
                        session.add(GitHubAdrDocument(id=str(uuid.uuid4()), repo_id=repo_id, path=f.path,
                                                      commit=commit, blob_sha=f.blob_sha, change="NEW",
                                                      synced_at=utcnow()))
                    else:
                        doc.change = "UNCHANGED" if doc.blob_sha == f.blob_sha and doc.change != "DELETED" else "CHANGED"
                        doc.commit, doc.blob_sha, doc.synced_at = commit, f.blob_sha, utcnow()
                for path, doc in existing.items():
                    if path not in seen:
                        doc.change = "DELETED"
            session.flush()
            return repo_public(repo, self._docs(session, repo_id))

    def documents(self, repo_id: str) -> list[dict]:
        with Session(self.engine) as session:
            repo = self._repo(session, repo_id)
            return [doc_public(d, repo) for d in self._docs(session, repo_id)]

    def infer(self, doc_id: str) -> dict:
        """Implied assumptions (INFERRED), each anchored to a verified ADR passage."""

        owner, name, path, commit, blob = self._doc_ref(doc_id)
        return self._cached(("infer", blob, INFER_VERSION), lambda: self._infer(owner, name, path, commit, blob))

    def _infer(self, owner: str, name: str, path: str, commit: str, blob: str) -> dict:
        try:
            text = self.github().read(owner, name, blob)
            items, completion = infer_assumptions(self.llm(), text)
        except (GitHubError, LLMError, ValueError) as exc:
            raise RuntimeCheckError(f"inference failed: {exc}") from exc
        for item in items:
            line = line_of(text, item["anchor_quote"]) if item["anchor_verified"] else None
            item["line"] = line
            item["source_url"] = GitHubClient.blob_url(owner, name, commit, path, line)
        return {"document": {"path": path, "commit": commit,
                             "url": GitHubClient.blob_url(owner, name, commit, path)},
                "title": path.rsplit("/", 1)[-1], "model": completion.model, "inferred": items}

    def _doc_ref(self, doc_id: str) -> tuple[str, str, str, str, str]:
        with Session(self.engine) as session:
            doc = session.get(GitHubAdrDocument, doc_id)
            if doc is None:
                raise RuntimeNotFound("ADR document not found")
            repo = self._repo(session, doc.repo_id)
            if doc.change == "DELETED":
                raise RuntimeCheckError("this ADR was deleted in the latest commit")
            return repo.owner, repo.name, doc.path, doc.commit, doc.blob_sha

    def extract(self, doc_id: str) -> dict:
        with Session(self.engine) as session:
            doc = session.get(GitHubAdrDocument, doc_id)
            if doc is None:
                raise RuntimeNotFound("ADR document not found")
            repo = self._repo(session, doc.repo_id)
            if doc.change == "DELETED":
                raise RuntimeCheckError("this ADR was deleted in the latest commit")
            owner, name, path, commit, blob = repo.owner, repo.name, doc.path, doc.commit, doc.blob_sha
        return self._cached(("extract", blob, SCREEN_VERSION), lambda: self._extract(owner, name, path, commit, blob))

    def _extract(self, owner: str, name: str, path: str, commit: str, blob: str) -> dict:
        try:
            text = self.github().read(owner, name, blob)
            items, completion = extract_assumptions(self.llm(), text)
        except (GitHubError, LLMError, ValueError) as exc:
            raise RuntimeCheckError(f"extraction failed: {exc}") from exc
        for item in items:
            line = line_of(text, item["quote"]) if item["quote_verified"] else None
            item["line"] = line
            item["source_url"] = GitHubClient.blob_url(owner, name, commit, path, line)
        return {"document": {"path": path, "commit": commit,
                             "url": GitHubClient.blob_url(owner, name, commit, path)},
                "title": path.rsplit("/", 1)[-1], "model": completion.model, "assumptions": items}
