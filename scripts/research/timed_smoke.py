"""Browser acceptance check with a temporary workspace and local test doubles."""

import os
import secrets
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch

import uvicorn
from fastapi.testclient import TestClient
from playwright.sync_api import expect, sync_playwright

from driftwatch.application.api import create_app
from driftwatch.application.config import Settings
from driftwatch.application.database import upgrade_database
from driftwatch.application.runtime_checks import RuntimeChecks

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"tests"))
from test_recovery import archive_server  # noqa: E402
from test_runtime_app import NOW, Metrics, ScriptedLLM  # noqa: E402


class Partial(Metrics):
    def query_range(self, query, start, end, step):
        return [(t, t if "timestamp(" in query else 200 if t < start+120 else 50)
                for t in range(int(start), int(end)+1, step) if t-start not in (120, 450)]


def run(d):
    settings = Settings("sqlite:///"+(Path(d)/"demo.db").as_posix(), secrets.token_hex(25))
    upgrade_database(settings.database_url)
    app = create_app(settings, runtime_factory=lambda store: RuntimeChecks(
        store, metrics=Partial, llm=ScriptedLLM, clock=lambda: NOW))
    with TestClient(app, headers={"Authorization": "Bearer "+settings.api_key}) as client:
        base = "/api/v1/runtime"
        aid = client.post(base+"/assumptions", json=dict(text="Traffic stays below 100 requests per second.",
                          source_title="Demo ADR", service="front-end", environment="prod")).json()["id"]
        path = base+"/assumptions/"+aid
        sid = client.post(path+"/draft").json()["id"]
        route = base+"/specs/"+sid
        client.post(route+"/approve", json={"approved_by": "demo"}).raise_for_status()
        original = client.post(route+"/evaluate").json()
        assert original["recoverable"]
    with socket.socket() as sock, sync_playwright() as pw:
        sock.bind(("127.0.0.1", 5173))
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        for _ in range(100):
            if server.started:
                break
            time.sleep(.05)
        browser = pw.chromium.launch(channel="msedge")
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        url = "http://127.0.0.1:"+str(sock.getsockname()[1])
        try:
            page.goto(url, wait_until="networkidle")
            page.get_by_role("button", name="Get started").first.click(timeout=5000)
            page.get_by_label("Your name").fill("Local Test")
            page.get_by_label("Work email").fill("local@example.com")
            password = secrets.token_urlsafe(20)
            page.get_by_label("Password (at least 8 characters)").fill(password)
            page.get_by_label("Type the password again").fill(password)
            page.get_by_role("button", name="Create account and continue").click()
            expect(page.get_by_role("link", name="Decisions")).to_be_visible()
            page.goto(url+"/#/assumptions/"+aid)
            page.get_by_label("Uncertain check").select_option(original["id"], timeout=6000)
            page.get_by_label("Archive lookup").select_option("timed_range")
            page.get_by_label("Response limit").select_option("1024")
            page.get_by_role("button", name="Check archive").click()
            expect(page.get_by_text("Timing-aware range · Queried 120 s", exact=False)).to_be_visible()
            expect(page.get_by_text("1 recovered · 2 requests", exact=False)).to_be_visible()
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors, errors
            print("Temporary account, historical evidence, timing-aware lookup and mobile fit passed.")
        finally:
            browser.close()
            server.should_exit = True
            thread.join(timeout=5)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder, archive_server(
        lambda t, raw: t if raw else 200
    ) as (archive, calls), patch.dict(os.environ, {"DRIFTWATCH_ARCHIVE_URL": archive}):
        run(folder)
        assert len(calls) == 2
