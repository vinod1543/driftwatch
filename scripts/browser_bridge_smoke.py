"""Exercise real review readiness and real imported-version lineage in the live UI."""

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from playwright.sync_api import expect, sync_playwright


def main():
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    artifacts = Path("artifacts")
    artifacts.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto("http://127.0.0.1:8010", wait_until="networkidle")
        page.get_by_label("Local API key").fill(os.environ["DRIFTWATCH_API_KEY"])
        page.get_by_role("button", name="Connect workspace").click()
        with page.expect_response(
            lambda response: (
                response.url.endswith("/api/v1/repository-imports")
                and response.request.method == "POST"
            )
        ) as submitted:
            page.get_by_role("button", name="Import committed repository").click()
        target_id = submitted.value.json()["id"]
        detail = page.get_by_role("region", name="Selected repository import")
        expect(detail).to_have_attribute("data-job-id", target_id)
        expect(detail.get_by_text("SUCCEEDED", exact=True)).to_be_visible(timeout=30000)
        assessment = page.get_by_role("region", name="Reviewed assessment workflow")
        select = assessment.get_by_label("Interpretation to assess")
        options = select.locator("option").evaluate_all(
            "options => options.map(o => ({value:o.value,text:o.textContent})).filter(o => o.value)"
        )
        if not options:
            raise AssertionError(
                "A real confirmed source interpretation is required; no test review is invented"
            )
        select.select_option(options[0]["value"])
        assessment.get_by_role("button", name="Run assessment checks", exact=True).click()
        selected = assessment.get_by_role("article", name="Selected assessment check")
        expect(selected.get_by_role("heading", name="Assessment check: BLOCKED")).to_be_visible(
            timeout=30000
        )
        expect(selected.get_by_text("none (blocked)", exact=True)).to_be_visible()
        with page.expect_download() as downloaded:
            selected.get_by_role("button", name="Export frozen assessment check").click()
        downloaded.value.save_as(str(artifacts / "bridge-frozen-assessment.json"))
        outcome = json.loads(
            (artifacts / "bridge-frozen-assessment.json").read_text(encoding="utf-8")
        )["result"]
        assert outcome["state"] == "BLOCKED" and outcome["aggregate_status"] is None
        assert "HUMAN_RELATIONS_NOT_FINALIZED" in outcome["blocking_reasons"]
        assert outcome["finalized_relations_count"] == 0
        assert outcome["descriptor"]["claim_id"] == options[0]["value"]
        # Import another real existing commit through the UI, without creating Git history.
        historical_buttons = detail.get_by_role("button", name="Import this commit", exact=True)
        if historical_buttons.count() < 2:
            raise AssertionError(
                "At least two actual committed revisions are required for this lineage check"
            )
        with page.expect_response(
            lambda response: (
                response.url.endswith("/api/v1/repository-imports")
                and response.request.method == "POST"
            )
        ) as old_submitted:
            historical_buttons.last.click()
        older_id = old_submitted.value.json()["id"]
        assert older_id != target_id
        expect(detail).to_have_attribute("data-job-id", older_id)
        expect(detail.get_by_text("SUCCEEDED", exact=True)).to_be_visible(timeout=30000)
        old_reviews = page.get_by_role("region", name="Source review workflow")
        with page.expect_download() as downloaded:
            old_reviews.get_by_role("button", name="Export review history").click()
        downloaded.value.save_as(str(artifacts / "historical-source-reviews.json"))
        assert (
            json.loads((artifacts / "historical-source-reviews.json").read_text(encoding="utf-8"))[
                "records"
            ]
            == []
        )
        page.get_by_role("button", name="Import committed repository").click()
        expect(detail).to_have_attribute("data-job-id", target_id)
        lineage = page.get_by_role("region", name="Source version comparison")
        lineage.get_by_label("Previous imported version").select_option(older_id)
        lineage.get_by_role("button", name="Compare source versions", exact=True).click()
        expect(lineage.get_by_text("PREVIOUS_IS_ANCESTOR", exact=True)).to_be_visible(timeout=30000)
        with page.expect_download() as downloaded:
            lineage.get_by_role("button", name="Export source comparison").click()
        downloaded.value.save_as(str(artifacts / "source-lineage.json"))
        comparison = json.loads((artifacts / "source-lineage.json").read_text(encoding="utf-8"))[
            "result"
        ]
        assert comparison["history_relation"] == "PREVIOUS_IS_ANCESTOR"
        assert comparison["counts"]["MODIFIED"] > 0 and comparison["labels_transferred"] is False
        assert any(
            f["target_path"] == "docs/research/RELATED_WORK_MATRIX (1).md"
            for f in comparison["files"]
        )
        page.screenshot(path=str(artifacts / "bridge-lineage-desktop.png"), full_page=True)
        page.set_viewport_size({"width": 390, "height": 844})
        assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        page.screenshot(path=str(artifacts / "bridge-lineage-mobile.png"), full_page=True)
        assert not errors, errors
        browser.close()
    print(
        "Live bridge/lineage passed: real BLOCKED check, frozen export, historical import, exact changes and no label transfer."
    )


if __name__ == "__main__":
    main()
