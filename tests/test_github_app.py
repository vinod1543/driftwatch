"""Acceptance checks for the GitHub ADR source API (fake GitHub and LLM; no network)."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

try:
    from fastapi.testclient import TestClient

    from driftwatch.application.api import create_app
    from driftwatch.application.config import Settings
    from driftwatch.application.database import upgrade_database
    from driftwatch.application.github_sources import GitHubSources
    from driftwatch.runtime.github import AdrFile
    from driftwatch.runtime.llm import Completion

    APP_AVAILABLE = True
except ModuleNotFoundError:
    APP_AVAILABLE = False

ADR = "# 3. Use one database\n\n## Context\nWe expect low traffic for the first year.\n"


class FakeGitHub:
    commit = "c1"
    files = {"docs/adr/0003-db.md": "b1", "docs/adr/0004-cache.md": "b2"}

    def head(self, owner, name):
        return "main", FakeGitHub.commit

    def adr_files(self, owner, name, commit):
        return [AdrFile(p, sha, 10) for p, sha in sorted(FakeGitHub.files.items())]

    def read(self, owner, name, blob_sha):
        return ADR


class ScriptedLLM:
    model = "scripted"
    calls = 0

    def complete(self, messages, *, temperature=0.0):
        ScriptedLLM.calls += 1
        if "IMPLIED" in messages[0].content:
            reply = {"inferred": [
                {"statement": "Traffic stays low enough for one database.", "anchor_quote": "# 3. Use one database",
                 "runtime_family": "THROUGHPUT", "rationale": "single instance"},
                {"statement": "x", "anchor_quote": "a passage that is not in the ADR", "runtime_family": "LATENCY"},
            ]}
            return Completion(json.dumps(reply), "scripted", "h2", 0.0, {})
        reply = {"assumptions": [
            {"quote": "We expect low traffic for the first year.", "paraphrase": "Traffic stays low.",
             "evidence_source": "RUNTIME", "runtime_family": "THROUGHPUT", "quantitative": False},
            {"quote": "an invented sentence not in the ADR", "paraphrase": "x",
             "evidence_source": "CODE", "runtime_family": None, "quantitative": False},
        ]}
        return Completion(json.dumps(reply), "scripted", "h", 0.0, {})


@unittest.skipUnless(APP_AVAILABLE, "Install the app and dev extras to test the application")
class GitHubAppTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        url = os.environ.get("DRIFTWATCH_TEST_DATABASE_URL",
                             "sqlite:///" + (Path(self.temp.name) / "gh.db").as_posix())
        self.settings = Settings(url, "test-key-" + "a" * 40, workspace_id="test-" + str(uuid4()))
        upgrade_database(url)
        FakeGitHub.commit, FakeGitHub.files = "c1", {"docs/adr/0003-db.md": "b1", "docs/adr/0004-cache.md": "b2"}
        factory = lambda store: GitHubSources(store, github=FakeGitHub, llm=ScriptedLLM)  # noqa: E731
        self.client = TestClient(create_app(self.settings, github_factory=factory))
        self.client.__enter__()
        self.h = {"Authorization": "Bearer " + self.settings.api_key}

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.temp.cleanup()

    def test_connect_sync_changes_and_extract(self):
        repo = self.client.post("/api/v1/github/repositories", headers=self.h,
                                json={"repository": "https://github.com/acme/shop"})
        self.assertEqual(repo.status_code, 201, repo.text)
        repo = repo.json()
        self.assertEqual((repo["owner"], repo["adr_count"], repo["changed_count"]), ("acme", 2, 2))

        FakeGitHub.commit, FakeGitHub.files = "c2", {"docs/adr/0003-db.md": "b1-edited"}
        self.client.post(f"/api/v1/github/repositories/{repo['id']}/sync", headers=self.h)
        docs = self.client.get(f"/api/v1/github/repositories/{repo['id']}/adrs", headers=self.h).json()["items"]
        self.assertEqual({d["path"]: d["change"] for d in docs},
                         {"docs/adr/0003-db.md": "CHANGED", "docs/adr/0004-cache.md": "DELETED"})

        result = self.client.post(f"/api/v1/github/adrs/{docs[0]['id']}/extract", headers=self.h).json()
        verified = [a for a in result["assumptions"] if a["quote_verified"]]
        self.assertEqual(len(verified), 1)
        self.assertEqual(verified[0]["source_url"], "https://github.com/acme/shop/blob/c2/docs/adr/0003-db.md#L4")
        self.assertFalse(result["assumptions"][1]["quote_verified"])  # invented text is flagged
        deleted = self.client.post(f"/api/v1/github/adrs/{docs[1]['id']}/extract", headers=self.h)
        self.assertEqual(deleted.status_code, 422)

    def test_inferred_assumptions_are_anchored(self):
        repo = self.client.post("/api/v1/github/repositories", headers=self.h, json={"repository": "acme/shop"}).json()
        docs = self.client.get(f"/api/v1/github/repositories/{repo['id']}/adrs", headers=self.h).json()["items"]
        result = self.client.post(f"/api/v1/github/adrs/{docs[0]['id']}/infer", headers=self.h).json()
        first, second = result["inferred"]
        self.assertEqual((first["origin"], first["anchor_verified"], first["line"]), ("INFERRED", True, 1))
        self.assertFalse(second["anchor_verified"])  # unanchored inference cannot be tracked
        self.assertIsNone(second["line"])

    def test_changed_source_adr_asks_to_reconfirm(self):
        FakeGitHub.commit = "a1b2c3d4e5f6"  # realistic hex commit ids
        repo = self.client.post("/api/v1/github/repositories", headers=self.h, json={"repository": "acme/shop"}).json()
        docs = self.client.get(f"/api/v1/github/repositories/{repo['id']}/adrs", headers=self.h).json()["items"]
        found = self.client.post(f"/api/v1/github/adrs/{docs[0]['id']}/extract", headers=self.h).json()
        quote = next(a for a in found["assumptions"] if a["quote_verified"])
        aid = self.client.post("/api/v1/runtime/assumptions", headers=self.h, json={
            "text": quote["quote"], "source_title": found["title"], "source_url": quote["source_url"],
            "service": "front-end", "environment": "prod"}).json()["id"]
        detail = self.client.get(f"/api/v1/runtime/assumptions/{aid}", headers=self.h).json()
        self.assertEqual(detail["recommendations"], [])          # unchanged ADR: nothing to re-confirm
        FakeGitHub.commit, FakeGitHub.files = "f9e8d7c6b5a4", {"docs/adr/0003-db.md": "b1-edited"}
        self.client.post(f"/api/v1/github/repositories/{repo['id']}/sync", headers=self.h)
        recs = self.client.get(f"/api/v1/runtime/assumptions/{aid}", headers=self.h).json()["recommendations"]
        self.assertEqual(recs[0]["kind"], "ADR_CHANGED")
        self.assertIn("f9e8d7c6b5", recs[0]["action"])

    def test_model_calls_are_rate_limited_per_minute(self):
        from types import SimpleNamespace

        from driftwatch.application import github_sources as gs
        from driftwatch.application.runtime_checks import RuntimeCheckError

        store = SimpleNamespace(engine=None, settings=SimpleNamespace(workspace_id="w"))
        sources = gs.GitHubSources(store, github=FakeGitHub, llm=ScriptedLLM)
        now = [0.0]
        sources.clock = lambda: now[0]
        for i in range(gs.AI_CALLS_PER_MINUTE):
            sources._cached(("x", str(i), "v"), lambda: {})
        with self.assertRaises(RuntimeCheckError):
            sources._cached(("x", "over", "v"), lambda: {})
        sources._cached(("x", "0", "v"), lambda: {})   # cache hits never count
        now[0] = 61.0                                   # a minute later the window has cleared
        sources._cached(("x", "later", "v"), lambda: {})

    def test_unchanged_adr_is_not_sent_to_the_llm_twice(self):
        repo = self.client.post("/api/v1/github/repositories", headers=self.h, json={"repository": "acme/shop"}).json()
        doc = self.client.get(f"/api/v1/github/repositories/{repo['id']}/adrs", headers=self.h).json()["items"][0]
        before = ScriptedLLM.calls
        first = self.client.post(f"/api/v1/github/adrs/{doc['id']}/extract", headers=self.h).json()
        second = self.client.post(f"/api/v1/github/adrs/{doc['id']}/extract", headers=self.h).json()
        self.assertEqual((first["cached"], second["cached"]), (False, True))
        self.assertEqual(ScriptedLLM.calls - before, 1)
        self.assertEqual(first["assumptions"], second["assumptions"])

    def test_invalid_repository_and_auth(self):
        self.assertEqual(self.client.post("/api/v1/github/repositories", headers=self.h,
                                          json={"repository": "not a repo"}).status_code, 422)
        self.assertEqual(self.client.get("/api/v1/github/repositories").status_code, 401)


if __name__ == "__main__":
    unittest.main()
