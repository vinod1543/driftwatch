"""Exercise the local UI with real API/worker/DB services already running."""

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from playwright.sync_api import expect, sync_playwright


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8010")
    parser.add_argument(
        "--channel", default=None, help="Use chrome for an installed Chrome browser"
    )
    args = parser.parse_args()
    load_dotenv()
    key = os.environ["DRIFTWATCH_API_KEY"]
    artifacts = Path("artifacts")
    artifacts.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=args.channel)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(args.base_url, wait_until="networkidle")
        expect(page.get_by_role("heading", name="Follow the evidence.")).to_be_visible()
        page.get_by_label("Local API key").fill("incorrect-key")
        page.get_by_role("button", name="Connect workspace").click()
        expect(page.get_by_role("alert")).to_contain_text("not accepted")
        page.get_by_label("Local API key").fill(key)
        page.get_by_role("button", name="Connect workspace").click()
        page.get_by_role("button", name="Import committed repository").click()
        detail = page.get_by_role("region", name="Selected repository import")
        expect(detail.get_by_text("SUCCEEDED", exact=True)).to_be_visible(timeout=20000)
        expect(detail.get_by_text("REAL_LOCAL_GIT", exact=True)).to_be_visible()
        expect(detail.get_by_text("NOT_REVIEWED", exact=True)).to_be_visible()
        expect(detail.get_by_role("heading", name="Decision documents")).to_be_visible()
        with page.expect_download() as downloaded:
            detail.get_by_role("button", name="Export real snapshot").click()
        downloaded.value.save_as(str(artifacts / "browser-real-snapshot.json"))
        import json

        snapshot = json.loads(
            (artifacts / "browser-real-snapshot.json").read_text(encoding="utf-8")
        )
        assert snapshot["input_kind"] == "REAL_LOCAL_GIT"
        assert snapshot["aggregate_status"] is None
        assert snapshot["review_state"] == "NOT_REVIEWED"
        assert snapshot["snapshot_sha"] == snapshot["commits"][0]["sha"]
        assert snapshot["files"]
        review_panel = page.get_by_role("region", name="Source review workflow")
        expect(review_panel).to_be_visible()
        review_panel.get_by_text("Record a source interpretation", exact=True).click()
        expect(
            review_panel.get_by_role("button", name="Save source interpretation")
        ).to_be_disabled()
        with page.expect_download() as review_download:
            review_panel.get_by_role("button", name="Export review history").click()
        review_download.value.save_as(str(artifacts / "browser-real-reviews.json"))
        reviews = json.loads((artifacts / "browser-real-reviews.json").read_text(encoding="utf-8"))
        assert reviews["aggregate_status"] is None and reviews["independence_verified"] is False

        page.screenshot(path=str(artifacts / "assessment-desktop.png"), full_page=True)
        page.set_viewport_size({"width": 390, "height": 844})
        if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
            raise AssertionError("Mobile viewport has horizontal overflow")
        page.screenshot(path=str(artifacts / "assessment-mobile.png"), full_page=True)
        page.get_by_role("button", name="Disconnect", exact=True).click()
        expect(page.get_by_label("Local API key")).to_have_value("")
        if errors:
            raise AssertionError(errors)
        browser.close()
    print(
        "Browser workflow passed: auth rejection, real Git import/source/export, mobile layout, disconnect."
    )


if __name__ == "__main__":
    main()
