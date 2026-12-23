"""Isolated developer study on port 8010. No live accounts, cloud AI or production telemetry."""

from __future__ import annotations

import argparse
import json
import math
import re
import secrets
import sys
import tempfile
import time
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import uvicorn  # noqa: E402
from fastapi import HTTPException, Request  # noqa: E402
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse  # noqa: E402

from driftwatch.application.accounts import COOKIE, Accounts, SetupInput  # noqa: E402
from driftwatch.application.api import create_app  # noqa: E402
from driftwatch.application.config import Settings  # noqa: E402
from driftwatch.application.database import upgrade_database  # noqa: E402
from driftwatch.application.runtime_checks import AssumptionInput, RuntimeChecks  # noqa: E402
from driftwatch.runtime.evaluator import QueryError  # noqa: E402

VERSION = "developer-pilot-1"
ARMS = [
    (("manual", "A"), ("assisted", "B")),
    (("assisted", "B"), ("manual", "A")),
    (("manual", "B"), ("assisted", "A")),
    (("assisted", "A"), ("manual", "B")),
]
OUTCOMES = {"SUPPORTED", "CONTRADICTED", "UNCERTAIN"}
METRICS = ["http_requests_total", "background_jobs_total"]
# form, service, subject, allowed rate, independently specified answer
CASES = [
    ("A", "inventory", "HTTP requests", 40, "CONTRADICTED"),
    ("A", "billing", "background jobs", 15, "SUPPORTED"),
    ("A", "catalogue", "HTTP requests", 70, "UNCERTAIN"),
    ("B", "search", "background jobs", 30, "UNCERTAIN"),
    ("B", "checkout", "HTTP requests", 60, "SUPPORTED"),
    ("B", "shipping", "background jobs", 25, "CONTRADICTED"),
]


def tasks(slot):
    if type(slot) is not int or not 1 <= slot <= 999:
        raise ValueError("Use a sequential allocation slot between 1 and 999")
    result = []
    for arm, form in ARMS[(slot - 1) % 4]:
        for f, service, subject, limit, truth in CASES:
            if f != form:
                continue
            metric = METRICS[int(subject == "background jobs")]
            # 41 observations over ten minutes. Only the specified series can answer the claim.
            last = 30 if truth == "UNCERTAIN" else 41
            high = 13 if truth == "CONTRADICTED" else 4
            samples = [[15 * (i - 40), *[
                (limit + 10 if 12 <= i < 12 + high else limit - 5) if m == metric else limit + 6
                for m in METRICS]] for i in range(last)]
            result.append(dict(arm=arm, form=f, service=service, limit=limit, metric=metric,
                               answer=truth, samples=samples,
                               text=f"One worker pool is sufficient while {subject} stay at most "
                                    f"{limit} per second in production."))
    return result


class Fixture:
    """A fixed, single-service trace of derived 60 s rates and raw scrape times."""

    def __init__(self, task):
        self.task = task

    def describe(self):
        return "synthetic-developer-study"

    def metric_catalog(self, **kwargs):
        return [dict(name=m, type="counter", labels=["env", "service"],
                     help="HTTP requests" if i == 0 else "Background jobs") for i, m in enumerate(METRICS)]

    def series_exists(self, match, start, end):
        service = self.task["service"]
        return any(match in (m + f'{{env="prod",service="{service}"}}',
                             m + f'{{service="{service}",env="prod"}}') for m in METRICS)

    def query_range(self, query, start, end, step):
        if step == 3600:
            return []  # no forecast fixture
        match = next((i for i, m in enumerate(METRICS) if m + "{" in query), None)
        if match is None or step != 15 or end - start != 600:
            raise QueryError("Use the guided setup and standard timing for this task.")
        if query.startswith("max(timestamp("):
            return [(end + row[0], end + row[0]) for row in self.task["samples"]]
        if "[60s]" not in query:
            raise QueryError("Only 60 second rates are supplied")
        return [(end + row[0], row[1 + match]) for row in self.task["samples"]]


def check_config(task, spec):
    return (spec.get("metric") == task["metric"] and spec.get("threshold") == task["limit"]
            and spec.get("comparator") == "<=" and spec.get("aggregation") == "RATE_SUM"
            and spec.get("scope") == {"env": "prod", "service": task["service"]}
            and all(spec.get(k) == v for k, v in dict(rate_window_seconds=60, step_seconds=15,
                    max_staleness_seconds=60, persistence_seconds=120, lookback_seconds=600, min_coverage=.8).items()))


def study_app(folder, slot):
    order = tasks(slot)
    url = "sqlite:///" + (folder / "anonymous.db").as_posix()
    upgrade_database(url)
    current = {"index": 0, "started": None, "aid": None, "consent": False, "withdrawn": False}
    results = []
    settings = Settings(url, secrets.token_hex(24), web_dir=ROOT / "web/dist")
    if not settings.web_dir.joinpath("index.html").exists():
        raise RuntimeError("Run npm --prefix web run build before starting the study")

    def factory(store):
        return RuntimeChecks(store, metrics=lambda: Fixture(order[current["index"]]))

    app = create_app(settings, runtime_factory=factory)
    runtime = factory(app.state.store)
    _, token = Accounts(app.state.store).setup(SetupInput(
        name="Study participant", email="participant@example.invalid", password=secrets.token_hex(16)))
    # Insert study routes before the SPA catch-all.
    static = app.router.routes.pop()
    assert getattr(static, "path", None) == ""

    @app.middleware("http")
    async def isolate(request: Request, call_next):
        path = request.url.path
        if path.startswith("/api/"):
            aid = current["aid"]
            if not aid or current["withdrawn"]:
                return JSONResponse({"detail": "No active task."}, status_code=403)
            base = f"/api/v1/runtime/assumptions/{aid}"
            permitted = path in ("/api/v1/auth/status", "/api/v1/runtime/alerts", base,
                                 base + "/measurements", base + "/specs", base + "/verdicts")
            match = re.fullmatch(r"/api/v1/runtime/specs/([\w-]+)/(approve|evaluate)", path)
            if match:
                permitted = any(s["id"] == match[1] for s in runtime.get_assumption(aid)["specs"])
            if not permitted:
                return JSONResponse({"detail": "Only the current guided task is enabled."}, status_code=403)
        response = await call_next(request)
        if path == "/":
            # Only the isolated study can host its own UI inside the same-origin task pane.
            key = "Content-Security-Policy"
            response.headers[key] = response.headers[key].replace("frame-ancestors 'none'", "frame-ancestors 'self'")
        return response

    @app.get("/participant.js")
    def javascript():
        return FileResponse(Path(__file__).with_name("participant.js"), media_type="text/javascript")

    @app.get("/participant.css")
    def stylesheet():
        return FileResponse(Path(__file__).with_name("participant.css"), media_type="text/css")

    @app.get("/study")
    def home():
        response = HTMLResponse(Path(__file__).with_name("participant.html").read_text(encoding="utf8"))
        response.set_cookie(COOKIE, token, httponly=True, samesite="strict")
        return response

    @app.post("/study/{action}")
    def advance(request: Request, action: str, data: dict):
        if request.cookies.get(COOKIE) != token or current["withdrawn"]:
            raise HTTPException(403, "Session is closed")
        if action == "withdraw":
            current["withdrawn"] = True
            results.clear()
            return {"withdrawn": True}
        if action == "consent" and data.get("consent") is True:
            current["consent"] = True
        if not current["consent"]:
            raise HTTPException(403, "Consent required")
        i = current["index"]
        if i == len(order):
            return dict(version=VERSION, slot=slot, consent=True, results=results)
        task = order[i]
        if action == "begin" and current["started"] is None:
            if task["arm"] == "assisted":
                current["aid"] = runtime.create_assumption(AssumptionInput(
                    text=task["text"], source_title="Worker capacity", service=task["service"],
                    environment="prod"))["id"]
            current["started"] = time.monotonic()
        if action == "answer":
            if (data.get("index") != i or current["started"] is None or data.get("answer") not in OUTCOMES
                    or type(data.get("confidence")) is not int or data["confidence"] not in range(1, 6)):
                raise HTTPException(422, "Complete this task first.")
            if task["arm"] == "assisted":
                state = runtime.get_assumption(current["aid"])
                if (not state["latest_verdict"] or not state["approved_spec_id"]
                        or state["latest_verdict"]["spec_id"] != state["approved_spec_id"]):
                    raise HTTPException(422, "Approve the check, then click Check now.")
                active = next(s for s in state["specs"] if s["id"] == state["approved_spec_id"])
                spec = active["spec"]
                correct = check_config(task, spec)
            else:
                if data.get("metric") not in METRICS or type(data.get("limit")) not in (int, float):
                    raise HTTPException(422, "Select a metric and enter a numeric limit.")
                spec = data
                correct = spec["metric"] == task["metric"] and spec["limit"] == task["limit"]
            results.append(dict(index=i, arm=task["arm"], form=task["form"], service=task["service"],
                                configuration_correct=correct, answer_correct=data["answer"] == task["answer"],
                                answer=data["answer"], confidence=data["confidence"],
                                seconds=round(time.monotonic() - current["started"], 3)))
            current.update(index=i + 1, started=None, aid=None)
            return {"accepted": True}
        info = dict(index=i, arm=task["arm"], total=len(order), running=current["started"] is not None)
        if info["running"]:
            info.update(text=task["text"], service=task["service"], aid=current["aid"], samples=task["samples"])
        return info

    app.router.routes.append(static)
    return app


def analyse(folder):
    """Participant is the paired unit. Reject partial, duplicated and out-of-order exports."""
    if not folder.is_dir():
        raise ValueError("Choose an existing response directory")
    people = {}
    for path in sorted(folder.glob("*.json")):
        p = json.loads(path.read_text(encoding="utf8"))
        if p.get("version") != VERSION or p.get("consent") is not True or p["slot"] in people:
            raise ValueError(f"Unrecognised, unconsented or duplicate export: {path}")
        metrics = {}
        for i, (r, t) in enumerate(zip(p["results"], tasks(p["slot"]), strict=True)):
            if (r["index"] != i or r["arm"] != t["arm"] or r["service"] != t["service"] or r["form"] != t["form"]
                    or type(r["seconds"]) not in (int, float) or not math.isfinite(r["seconds"])
                    or r["seconds"] <= 0 or r["answer"] not in OUTCOMES or type(r["answer_correct"]) is not bool
                    or type(r["confidence"]) is not int or r["confidence"] not in range(1, 6)
                    or r["answer_correct"] != (r["answer"] == t["answer"])
                    or type(r["configuration_correct"]) is not bool):
                raise ValueError(f"Inconsistent response: {path}")
        for arm in ("manual", "assisted"):
            rows = [r for r in p["results"] if r["arm"] == arm]
            metrics[arm] = dict(seconds=sum(r["seconds"] for r in rows),
                                verdicts=sum(r["answer_correct"] for r in rows),
                                configurations=sum(r["configuration_correct"] for r in rows),
                                both=sum(r["configuration_correct"] and r["answer_correct"] for r in rows),
                                confidence=sum(r["confidence"] for r in rows) / 3)
        people[p["slot"]] = metrics
    if not people:
        return {"participants": 0, "status": "No data collected"}
    return dict(participants=len(people), tasks_per_arm=3,
                median_assisted_minus_manual={k: median(x["assisted"][k] - x["manual"][k] for x in people.values())
                                               for k in ("seconds", "verdicts", "configurations", "both", "confidence")},
                paired=people)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--slot", type=int)
    choice.add_argument("--analyse", type=Path)
    args = parser.parse_args()
    if args.analyse:
        print(json.dumps(analyse(args.analyse), indent=2))
    else:
        with tempfile.TemporaryDirectory() as workspace:
            print("Open http://127.0.0.1:8010/study in a fresh private window.")
            uvicorn.run(study_app(Path(workspace), args.slot), host="127.0.0.1", port=8010,
                        access_log=False, log_level="warning")
