"""Exercise the participant workflow using temporary, simulated data only. Requires Edge."""

import socket
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from developer_study import analyse, study_app, tasks
from playwright.sync_api import expect, sync_playwright


def run(slot):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        app = study_app(folder, slot)
        sock = socket.socket()
        sock.bind(("127.0.0.1", 8010))
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        try:
            for _ in range(120):
                if server.started:
                    break
                time.sleep(0.1)
            assert server.started
            with sync_playwright() as p:
                browser = p.chromium.launch(channel="msedge")
                page = browser.new_page(viewport=dict(width=1700, height=1050))
                page.set_default_timeout(9000)
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on(
                    "response",
                    lambda r: errors.append(str((r.status, r.url))) if r.status >= 400 else None,
                )
                page.goto("http://127.0.0.1:8010/study")
                page.check("#agree")
                page.click("#start")
                for t in tasks(slot):
                    page.click("#begin")
                    if t["arm"] == "manual":
                        page.select_option("#metric", t["metric"])
                        page.fill("#limit", str(t["limit"]))
                    else:
                        f = page.frame_locator("iframe")

                        def click(txt, frame=f):
                            frame.get_by_role("button", name=txt).first.click()

                        click("Guided setup")
                        f.get_by_label("What matters here").select_option("RATE_SUM")
                        f.get_by_label("Which measurement?").select_option(t["metric"])
                        f.get_by_label("Limit (events/s)").fill(str(t["limit"]))
                        f.get_by_label("Why this metric").fill("capacity policy")
                        click("Review this check")
                        f.get_by_role("checkbox").check()
                        click("Approve as Study participant")
                        click("Check now")
                        expect(f.get_by_text("History", exact=True)).to_be_visible()
                        label = f.locator(".status-card").inner_text()
                        assert t["answer"] in label, label
                    page.select_option("#verdict", t["answer"])
                    page.select_option("#confidence", "4")
                    page.get_by_role("button", name="Submit task").click()
                with page.expect_download() as dl:
                    page.locator(".download").click()
                dl.value.save_as(folder / "simulated.json")
                results = analyse(folder)
                assert results["paired"][slot]["assisted"]["both"] == 3
                assert results["paired"][slot]["manual"]["both"] == 3
                assert not errors, errors
                print("Simulated session passed all six tasks and export")
                page.on("dialog", lambda d: d.accept())
                page.click("#withdraw")
                expect(page.get_by_text("Session closed")).to_be_visible()
                browser.close()
        finally:
            server.should_exit = True
            worker.join(5)


if __name__ == "__main__":
    run(1)
    run(4)
