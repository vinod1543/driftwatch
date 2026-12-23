"""Web-app sign-in: first-run setup, login, sessions, logout, password change."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

try:
    from fastapi.testclient import TestClient

    from driftwatch.application.accounts import hash_password, verify_password
    from driftwatch.application.api import create_app
    from driftwatch.application.config import Settings
    from driftwatch.application.database import upgrade_database

    APP_AVAILABLE = True
except ModuleNotFoundError:
    APP_AVAILABLE = False

OWNER = {"name": "Asha", "email": "Asha@Example.com", "password": "correct horse"}


@unittest.skipUnless(APP_AVAILABLE, "Install the app extras to test accounts")
class AccountTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        url = "sqlite:///" + (Path(self.temp.name) / "acc.db").as_posix()
        self.settings = Settings(url, "test-key-" + "a" * 40, workspace_id="t-" + str(uuid4()))
        upgrade_database(url)
        self.app = create_app(self.settings)
        self.client = TestClient(self.app)
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.temp.cleanup()

    def test_password_hash_round_trip(self):
        stored = hash_password("s3cret-pass")
        self.assertTrue(stored.startswith("scrypt$"))
        self.assertNotIn("s3cret-pass", stored)
        self.assertTrue(verify_password("s3cret-pass", stored))
        self.assertFalse(verify_password("wrong", stored))
        self.assertFalse(verify_password("x", "garbage"))

    def test_protected_routes_need_sign_in(self):
        self.assertEqual(self.client.get("/api/v1/runtime/assumptions").status_code, 401)
        ok = self.client.get(
            "/api/v1/runtime/assumptions",
            headers={"Authorization": "Bearer " + self.settings.api_key},
        )
        self.assertEqual(ok.status_code, 200)

    def test_first_run_setup_then_login_logout(self):
        status = self.client.get("/api/v1/auth/status").json()
        self.assertTrue(status["setup_required"])
        self.assertIsNone(status["user"])

        made = self.client.post("/api/v1/auth/setup", json=OWNER)
        self.assertEqual(made.status_code, 201)
        self.assertEqual(made.json()["user"]["email"], "asha@example.com")
        cookie = made.headers["set-cookie"].lower()
        self.assertIn("httponly", cookie)
        self.assertIn("samesite=strict", cookie)
        # The cookie now opens protected routes.
        self.assertEqual(self.client.get("/api/v1/runtime/assumptions").status_code, 200)

        # Setup cannot run twice.
        self.assertEqual(self.client.post("/api/v1/auth/setup", json=OWNER).status_code, 409)

        self.client.post("/api/v1/auth/logout")
        self.assertEqual(self.client.get("/api/v1/runtime/assumptions").status_code, 401)
        self.assertIsNone(self.client.get("/api/v1/auth/status").json()["user"])

        bad = self.client.post("/api/v1/auth/login", json={"email": OWNER["email"], "password": "nope"})
        self.assertEqual(bad.status_code, 401)
        good = self.client.post("/api/v1/auth/login", json={"email": "asha@example.com", "password": OWNER["password"]})
        self.assertEqual(good.status_code, 200)
        self.assertEqual(self.client.get("/api/v1/auth/status").json()["user"]["name"], "Asha")

    def test_repeated_wrong_passwords_are_slowed(self):
        self.client.post("/api/v1/auth/setup", json=OWNER)
        self.client.post("/api/v1/auth/logout")
        codes = [
            self.client.post("/api/v1/auth/login", json={"email": OWNER["email"], "password": "bad"}).status_code
            for _ in range(6)
        ]
        self.assertEqual(codes[:5], [401] * 5)
        self.assertEqual(codes[5], 429)

    def test_team_member_and_password_change(self):
        self.client.post("/api/v1/auth/setup", json=OWNER)
        added = self.client.post(
            "/api/v1/auth/users", json={"name": "Ravi", "email": "ravi@example.com", "password": "another pass"}
        )
        self.assertEqual(added.status_code, 201)
        dup = self.client.post(
            "/api/v1/auth/users", json={"name": "R2", "email": "RAVI@example.com", "password": "another pass"}
        )
        self.assertEqual(dup.status_code, 409)
        self.assertEqual(len(self.client.get("/api/v1/auth/users").json()["items"]), 2)

        wrong = self.client.post(
            "/api/v1/auth/password", json={"current_password": "nope", "new_password": "brand new pass"}
        )
        self.assertEqual(wrong.status_code, 400)
        changed = self.client.post(
            "/api/v1/auth/password",
            json={"current_password": OWNER["password"], "new_password": "brand new pass"},
        )
        self.assertEqual(changed.status_code, 200)
        # This browser stays signed in; the new password works for a fresh login.
        self.assertEqual(self.client.get("/api/v1/runtime/assumptions").status_code, 200)
        self.client.post("/api/v1/auth/logout")
        relog = self.client.post(
            "/api/v1/auth/login", json={"email": OWNER["email"], "password": "brand new pass"}
        )
        self.assertEqual(relog.status_code, 200)


if __name__ == "__main__":
    unittest.main()
