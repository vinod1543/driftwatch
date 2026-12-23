"""Build portable participant reports and score returned files offline."""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import zipfile
from collections import Counter
from functools import lru_cache
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.research import monitoring_replay as replay  # noqa: E402
from scripts.research.score_cache_pilot import score  # noqa: E402

BASE = replay.BASE
CACHE = BASE.parent / "validation2/cache_run"
VERSION = "report-pilot-1"
CONDITIONS = ("alerts", "decision")
FORMS = {
    "A": ("tp-s3", "lt-s2", "er-s6", "memory-A", "connections-A", "repeated"),
    "B": ("tp-s6", "lt-s1", "er-s7", "memory-B", "connections-B", "unique"),
}
METRICS = {
    "tp": (
        "Request rate",
        "requests/s",
        1,
        "One front-end pool is sized for at most 100 requests per second.",
    ),
    "lt": (
        "P95 response time",
        "ms",
        1000,
        "The interactive front end needs its 95th percentile response time to stay at or below 1,000 ms.",
    ),
    "er": (
        "HTTP 5xx share",
        "%",
        100,
        "The catalogue service can meet its reliability target while at most 1% of requests return HTTP 5xx.",
    ),
    "memory": (
        "Peak heap usage",
        "%",
        1,
        "The indexer can stay on its current instance size while heap usage is at most 80%.",
    ),
    "connections": (
        "Active connections",
        "connections",
        1,
        "The database can keep its current connection pool while active connections stay at or below 100.",
    ),
}
VERDICTS = {"SUPPORTED": "Supported", "CONTRADICTED": "Contradicted", "UNCERTAIN": "Uncertain"}
REASONS = {
    "WITHIN_BOUND": "No sustained excess was observed.",
    "TRANSIENT_EXCURSIONS_ONLY": "Above-limit readings lasted less than two minutes.",
    "VIOLATION_PERSISTED": "The excess lasted at least two minutes.",
    "STALE": "The latest raw measurement is too old.",
    "INSUFFICIENT_COVERAGE": "Too few readings have usable raw measurements.",
}
# Predeclared qualifier for each trace. Hidden from the portable reports.
EVIDENCE = {
    "tp-s3": "brief",
    "lt-s2": "sustained",
    "er-s6": "gap",
    "memory-A": "sustained",
    "connections-A": "gap",
    "tp-s6": "gap",
    "lt-s1": "within",
    "er-s7": "sustained",
    "memory-B": "gap",
    "connections-B": "brief",
    "repeated": "95",
    "unique": "0",
}


def series_case(row, result):
    family = row["id"].split("-")[0]
    label, unit, scale, claim = METRICS[family]
    points = []
    previous = -math.inf
    for t, v, s in zip(replay.GRID, row["values"], row["stamps"], strict=True):
        usable = v is not None and s is not None and s >= 0 and s > previous and 0 <= t - s <= 22.5
        if usable:
            previous = s
        points.append(
            [
                t - 600,
                round(v * scale, 5) if v is not None else None,
                round(s - 600, 3) if s is not None else None,
                usable,
            ]
        )
    n = sum(p[3] for p in points)
    if round(n / 41, 6) != result["coverage"]:
        raise ValueError("Coverage does not reproduce")
    alerts = result["fired"]
    summary = "Limit alert fired during the window" if alerts else "Limit alert did not fire"
    missing = "fired" if result["samples"] < 33 else "clear"
    stale = "fired" if result["age"] > 60 else "clear"
    raw = replay.raw_count(row)
    raw_alert = "fired" if raw < 33 else "clear"
    return dict(
        label=label,
        unit=unit,
        claim=claim,
        scope=row["spec"]["scope"]["service"],
        bound=row["spec"]["threshold"] * scale,
        points=points,
        usable=n,
        source=row["original"],
        reports={
            "alerts": [
                summary,
                f"Derived coverage {missing} ({result['samples']}/41). Raw coverage {raw_alert} ({raw}/41). Freshness {stale}.",
            ],
            "decision": [VERDICTS[result["driftwatch"]], REASONS[result["reason"]]],
        },
    )


def cache_case(key, paired):
    data = [r for r in replay.read(CACHE / "client.jsonl") if r["kind"] == key]
    blocks = [
        [
            block + 1,
            *[
                sum(r["cache"] != "HIT" for r in data if r["arm"] == arm and r["block"] == block)
                for arm in ("bypass", "cached")
            ],
        ]
        for block in range(10)
    ]
    a, b = (sum(r[i] for r in blocks) for i in (1, 2))
    reduction = round(100 * (1 - b / a), 3)
    verdict = paired["result"]["status"]
    if (
        paired["result"]["blocks"] != 10
        or reduction != round(paired["result"]["mean_reduction"] * 100, 3)
        or [a, b] != [paired["origin_calls"][k] for k in ("bypass", "cached")]
    ):
        raise ValueError("Cache ledger mismatch")
    return dict(
        label="Origin calls",
        scope="edge cache",
        source="Nginx lab",
        blocks=blocks,
        claim="Caching should reduce origin calls by at least 50% while returning the same response bodies.",
        reports={
            "alerts": [
                "Reduction alert fired" if reduction < 50 else "Reduction alert did not fire",
                f"{reduction:g}% fewer calls across the matched requests. No body mismatch.",
            ],
            "decision": [
                VERDICTS[verdict],
                f"{reduction:g}% mean reduction across paired blocks. No body mismatch.",
            ],
        },
    )


@lru_cache(maxsize=1)
def bank():
    runs = list(replay.read(BASE / "windows.jsonl"))
    evaluated = replay.report(runs)
    if evaluated != json.loads((BASE / "replay.json").read_text(encoding="utf8")):
        raise ValueError("Regenerate and verify the replay first")
    checked = json.loads((BASE / "promtool.json").read_text(encoding="utf8"))
    rows = runs + replay.controls()
    if checked != replay.receipt(*replay.suite_data(rows, evaluated["cases"]), len(rows)):
        raise ValueError("Alert inputs or rules changed")
    extra = json.loads((BASE / "sensitivity.json").read_text(encoding="utf8"))
    if replay.sensitivity(rows, evaluated["cases"]) != extra:
        raise ValueError("Raw coverage check changed")
    scored = score(CACHE)
    if scored != json.loads((CACHE / "summary.json").read_text()):
        raise ValueError("Cache verification failed")
    records = {}
    for key in EVIDENCE:
        if key in scored["paired"]:
            paired = scored["paired"][key]
            records[key] = (
                cache_case(key, paired),
                "SUPPORTED" if key == "repeated" else "CONTRADICTED",
                key,
            )
        else:
            row = next(r for r in runs + replay.controls() if r["id"].startswith(key))
            result = next(r for r in evaluated["cases"] if r["id"] == row["id"])
            if row["reference"] not in VERDICTS:
                raise ValueError("Unscorable pilot trace")
            records[key] = (series_case(row, result), row["reference"], row["id"])
    return records


def schedule(slot):
    if type(slot) is not int or not 1 <= slot <= 999:
        raise ValueError("Slot must be 1 to 999")
    i = slot - 1
    first = ("A", "B", "B", "A")[i % 4]
    order = CONDITIONS if i % 2 == 0 else CONDITIONS[::-1]
    result = []
    for j, arm in enumerate(order):
        form = first if j == 0 else ("B" if first == "A" else "A")
        # Different positions in the two halves, balanced across report types.
        idx = [0, 3, 1, 5, 2, 4] if form == "A" else [2, 4, 5, 0, 3, 1]
        offset = (i // 4) % 6
        for k in idx[offset:] + idx[:offset]:
            result.append((arm, FORMS[form][k]))
    return result


def packet(slot):
    cases = []
    for arm, key in schedule(slot):
        data = bank()[key][0]
        case = {k: v for k, v in data.items() if k != "reports"}
        cases.append(dict(**case, arm=arm, report=data["reports"][arm]))
    return dict(version=VERSION, slot=slot, cases=cases)


def render(slot):
    body = Path(__file__).with_name("report_study.html").read_text(encoding="utf8")
    data = packet(slot)
    payload = json.dumps(dict(**data, packet=replay.fingerprint(data)), ensure_ascii=False).replace(
        "<", "\\u003c"
    )
    return body.replace("__STUDY_DATA__", payload)


def export(folder, count):
    if not 1 <= count <= 999:
        raise ValueError("Use 1 to 999 slots")
    bank()
    folder.mkdir(parents=True, exist_ok=False)
    for slot in range(1, count + 1):
        (folder / f"study-{slot:03}.html").write_text(render(slot), encoding="utf8")
    (folder / "practice.html").write_text(
        render(1).replace("const practice=false", "const practice=true"), encoding="utf8"
    )
    with zipfile.ZipFile(
        folder / "facilitator-data.zip", "x", compression=zipfile.ZIP_DEFLATED
    ) as archive:
        for key, (data, _, _) in bank().items():
            path = folder / (key + ".csv")
            with path.open("x", encoding="utf8", newline="") as f:
                w = csv.writer(f)
                if "blocks" in data:
                    w.writerow(["block", "bypass_origin_calls", "cached_origin_calls"])
                    w.writerows(data["blocks"])
                else:
                    w.writerow(
                        ["seconds_from_now", data["unit"], "scrape_seconds_from_now", "usable"]
                    )
                    w.writerows(data["points"])
            archive.write(path, path.name)
        with (folder / "sources.csv").open("x", encoding="utf8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["file", "origin", "run_or_workload", "claim"])
            for key, (data, _, source) in bank().items():
                w.writerow([key + ".csv", data["source"], source, data["claim"]])
        archive.write(folder / "sources.csv", "sources.csv")
    with zipfile.ZipFile(
        folder / "individual-packets.zip", "x", compression=zipfile.ZIP_DEFLATED
    ) as z:
        for slot in range(1, count + 1):
            filename = f"study-{slot:03}.html"
            z.write(folder / filename, filename)


def analyse(folder):
    if not folder.is_dir():
        raise ValueError("Select the private response directory")
    people = {}
    patterns = Counter()
    for path in sorted(folder.glob("*.json")):
        p = json.loads(path.read_text(encoding="utf-8-sig"))
        slot = p["slot"]
        order = schedule(slot)
        if (
            p.get("version") != VERSION
            or p.get("consent") is not True
            or slot in people
            or p.get("packet") != replay.fingerprint(packet(slot))
            or len(p["answers"]) != 12
        ):
            raise ValueError(f"Invalid, incomplete or duplicate response in {path.name}")
        scores = {
            arm: dict(
                verdict=0,
                evidence=0,
                both=0,
                seconds=0,
                confidence=0,
                cache=0,
                cache_seconds=0,
                recorded=0,
            )
            for arm in CONDITIONS
        }
        for i, ((arm, key), entry) in enumerate(zip(order, p["answers"], strict=True)):
            case, truth, _ = bank()[key]
            duration = entry["seconds"]
            choices = (
                ("0", "5", "50", "95")
                if "blocks" in case
                else ("brief", "gap", "within", "sustained")
            )
            if (
                type(entry["index"]) is not int
                or entry["index"] != i
                or entry["verdict"] not in VERDICTS
                or entry["evidence"] not in choices
                or type(duration) not in (int, float)
                or not math.isfinite(duration)
                or duration <= 0
                or type(entry["confidence"]) is not int
                or not 1 <= entry["confidence"] <= 5
            ):
                raise ValueError(f"Inconsistent response in {path.name}")
            right = truth == entry["verdict"]
            reason = entry["evidence"] == EVIDENCE[key]
            a = scores[arm]
            if "blocks" in case:
                a.update(cache=int(right), cache_seconds=duration, cache_evidence=int(reason))
            else:
                a["verdict"] += right
                a["evidence"] += reason
                a["both"] += right and reason
                a["seconds"] += duration
                a["confidence"] += entry["confidence"] / 5
                a["recorded"] += right and case["source"] == "Sock Shop"
        people[slot] = scores
        patterns[(slot - 1) % 4 + 1] += 1
    if not people:
        return dict(participants=0, status="No data collected")
    fields = list(next(iter(people.values()))["alerts"])
    totals = {
        arm: {
            name: sum(pair[arm][name] for pair in people.values())
            for name in ("verdict", "evidence", "both", "recorded", "cache", "cache_evidence")
        }
        for arm in CONDITIONS
    }
    summary = {
        arm: {k: round(median(pair[arm][k] for pair in people.values()), 4) for k in fields}
        for arm in CONDITIONS
    }
    return dict(
        participants=len(people),
        sequences=patterns,
        primary="verdict out of 5",
        totals=totals,
        median_per_arm=summary,
        median_decision_minus_alerts={
            k: round(median(pair["decision"][k] - pair["alerts"][k] for pair in people.values()), 4)
            for k in next(iter(people.values()))["alerts"]
        },
        paired=people,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build", type=Path)
    mode.add_argument("--analyse", type=Path)
    parser.add_argument("--count", type=int, default=16)
    args = parser.parse_args()
    if args.build:
        export(args.build, args.count)
    else:
        print(json.dumps(analyse(args.analyse), indent=2))
