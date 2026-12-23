"""Exercise the web UI against real running services (API, worker, database).

Signs in with DRIFTWATCH_SMOKE_EMAIL / DRIFTWATCH_SMOKE_PASSWORD (from .env).
On a fresh install with no account yet, it creates that account first.
"""

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from playwright.sync_api import expect, sync_playwright


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8010")
    parser.add_argument("--channel", default="msedge", help="Installed browser: msedge or chrome")
    args = parser.parse_args()
    load_dotenv()
    email = os.environ["DRIFTWATCH_SMOKE_EMAIL"]
    password = os.environ["DRIFTWATCH_SMOKE_PASSWORD"]
    artifacts = Path("artifacts")
    artifacts.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=args.channel)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(args.base_url, wait_until="networkidle")
        expect(page.get_by_role("heading", name="Know when your architecture decisions stop being true.")).to_be_visible()
        if page.get_by_role("button", name="Get started").count():
            page.get_by_role("button", name="Get started").click()
            page.get_by_label("Your name").fill("Smoke Test")
            page.get_by_label("Work email").fill(email)
            page.get_by_label("Password (at least 8 characters)").fill(password)
            page.get_by_label("Type the password again").fill(password)
            page.get_by_role("button", name="Create account and continue").click()
        else:
            page.get_by_role("button", name="Sign in").first.click()
            page.get_by_label("Password").fill("wrong-password")
            page.get_by_label("Email").fill(email)
            page.get_by_role("button", name="Sign in").click()
            expect(page.get_by_role("alert")).to_contain_text("Wrong email or password")
            page.get_by_label("Password").fill(password)
            page.get_by_role("button", name="Sign in").click()
        expect(page.get_by_role("link", name="Decisions")).to_be_visible()
        for name in ["Decisions", "Assumptions", "Help & guide", "Settings", "Home"]:
            page.get_by_role("link", name=name).first.click()
            page.wait_for_timeout(800)
        page.screenshot(path=str(artifacts / "ui-desktop.png"), full_page=True)
        page.set_viewport_size({"width": 390, "height": 844})
        if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
            raise AssertionError("Mobile viewport has horizontal overflow")
        page.screenshot(path=str(artifacts / "ui-mobile.png"), full_page=True)
        page.set_viewport_size({"width": 1440, "height": 1000})
        page.get_by_role("button", name="Sign out").click()
        expect(page.get_by_role("heading", name="Know when your architecture decisions stop being true.")).to_be_visible()
        if errors:
            raise AssertionError(errors)
        browser.close()
    print("Browser workflow passed: sign-in (and rejection), every page, mobile layout, sign-out.")


if __name__ == "__main__":
    main()
