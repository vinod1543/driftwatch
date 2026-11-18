"""Engineering tests for read-only GitHub ADR discovery (fake HTTP; no network)."""

import base64
import io
import json
import unittest

from driftwatch.runtime.github import GitHubClient, GitHubError, is_adr_path, line_of, parse_repo


class FakeOpener:
    def __init__(self, routes):
        self.routes, self.seen = routes, []

    def __call__(self, request, timeout=30):
        path = request.full_url.removeprefix("https://api.github.com")
        self.seen.append((path, request.headers.get("Authorization")))
        return io.BytesIO(json.dumps(self.routes[path]).encode())


class GitHubTests(unittest.TestCase):
    def test_parse_repo(self):
        self.assertEqual(parse_repo("https://github.com/acme/shop.git"), ("acme", "shop"))
        self.assertEqual(parse_repo("acme/shop"), ("acme", "shop"))
        with self.assertRaises(GitHubError):
            parse_repo("acme/shop/../../x")

    def test_adr_path_detection(self):
        for path in ("docs/adr/0001-use-postgres.md", "doc/architecture/decisions/0002-x.md",
                     "decisions/0003-queue.md", "adr-007-cache.md"):
            self.assertTrue(is_adr_path(path), path)
        for path in ("docs/adr/README.md", "src/app.py", "docs/guide.md", "docs/adr/template.md"):
            self.assertFalse(is_adr_path(path), path)

    def test_line_of_quote(self):
        doc = "# ADR 1\n\n## Context\nWe expect   low\ntraffic for now.\n"
        self.assertEqual(line_of(doc, "We expect low traffic"), 4)
        self.assertIsNone(line_of(doc, "not present at all"))

    def test_discovery_at_pinned_commit(self):
        content = base64.b64encode(b"## Context\nTraffic will stay low.\n").decode()
        opener = FakeOpener({
            "/repos/acme/shop": {"default_branch": "main"},
            "/repos/acme/shop/commits/main": {"sha": "c0ffee"},
            "/repos/acme/shop/git/trees/c0ffee?recursive=1": {"truncated": False, "tree": [
                {"path": "docs/adr/0001-db.md", "type": "blob", "sha": "b1", "size": 40},
                {"path": "docs/adr/README.md", "type": "blob", "sha": "b2", "size": 10},
                {"path": "src/main.py", "type": "blob", "sha": "b3", "size": 10},
            ]},
            "/repos/acme/shop/git/blobs/b1": {"encoding": "base64", "content": content},
        })
        client = GitHubClient("tok", opener=opener)
        branch, commit = client.head("acme", "shop")
        files = client.adr_files("acme", "shop", commit)
        self.assertEqual([f.path for f in files], ["docs/adr/0001-db.md"])
        self.assertIn("Traffic will stay low.", client.read("acme", "shop", "b1"))
        self.assertEqual(opener.seen[0][1], "Bearer tok")
        self.assertEqual(GitHubClient.blob_url("acme", "shop", commit, files[0].path, 2),
                         "https://github.com/acme/shop/blob/c0ffee/docs/adr/0001-db.md#L2")


if __name__ == "__main__":
    unittest.main()
