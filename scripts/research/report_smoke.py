"""Exercise portable study files in Edge with temporary automated responses."""

from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright
from report_study import EVIDENCE, analyse, bank, export, schedule


def run():
    with TemporaryDirectory() as tmp, sync_playwright() as playwright:
        packets = Path(tmp) / "packets"
        results = Path(tmp) / "simulated"
        results.mkdir()
        export(packets, 4)
        browser = playwright.chromium.launch(channel="msedge")
        errors = []
        page = browser.new_page(viewport={"width": 1366, "height": 920})
        page.set_default_timeout(5000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "request", lambda req: errors.append(req.url) if req.url.startswith("http") else None
        )
        page.on("dialog", lambda dialog: dialog.accept())
        for slot in range(1, 5):
            page.goto((packets / f"study-{slot:03}.html").as_uri())
            expect(page.locator("#start")).to_be_disabled()
            page.check("#consent")
            page.click("#start")
            page.click("#next")
            for _, key in schedule(slot):
                page.click("#open")
                c = bank()[key]
                if "points" in c[0]:
                    expect(page.locator("svg")).to_be_visible()
                    page.click("summary")
                    expect(page.locator("tbody tr")).to_have_count(41)
                else:
                    expect(page.locator("tbody tr")).to_have_count(10)
                page.select_option("#verdict", c[1])
                page.select_option("#evidence", EVIDENCE[key])
                page.select_option("#confidence", "4")
                page.click("form button")
            with page.expect_download() as download:
                page.click("#download")
            download.value.save_as(results / f"{slot}.json")
            page.click("#stop")
            expect(page.locator("h1")).to_have_text("Session ended")
        scores = analyse(results)
        assert scores["participants"] == 4
        for pair in scores["paired"].values():
            for arm in pair.values():
                assert arm["both"] == 5 and arm["cache"] == 1 and arm["cache_evidence"] == 1
        page.goto((packets / "practice.html").as_uri())
        expect(page.locator("#start")).to_be_enabled()
        page.click("#start")
        page.click("#next")
        page.click("#open")
        page.click("#stop")
        expect(page.locator("#download")).to_have_count(0)
        browser.close()
        assert not errors, errors
        print("Passed 48 simulated tasks, four exports, scoring, withdrawal and offline checks.")


if __name__ == "__main__":
    run()
