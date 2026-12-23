"""Regression tests for the recorded comparison and offline study packages."""

import json
import tempfile
import unittest
import zipfile
from collections import Counter
from pathlib import Path

from scripts.research import monitoring_replay as replay
from scripts.research import report_study as study


class ReplayTests(unittest.TestCase):
    def test_recorded_alert_comparison(self):
        rows = list(replay.read(replay.BASE / "windows.jsonl"))
        report = replay.report(rows)
        self.assertEqual(
            report, json.loads((replay.BASE / "replay.json").read_text(encoding="utf8"))
        )
        self.assertEqual(len({r["id"] for r in rows}), 63)
        self.assertEqual(report["overall"]["n"], 57)
        self.assertEqual(report["overall"]["ambiguous"], 6)
        self.assertEqual(report["overall"]["guarded"]["correct"], 56)
        self.assertEqual(report["overall"]["driftwatch"]["correct"], 56)
        extra = replay.sensitivity(rows + replay.controls(), report["cases"])
        self.assertEqual(extra["outcomes"]["correct"], 57)
        self.assertEqual(len(extra["changes"]), 1)
        self.assertEqual(extra["changes"][0]["raw"], 31)

    def test_gaps_and_transients(self):
        for r in replay.controls():
            v = replay.evaluate_row(r)
            for k in ("guarded", "driftwatch"):
                self.assertEqual(v[k], r["reference"])
        r = replay.controls()[0]
        r["values"] = [90] * 8 + [72] * 33
        self.assertEqual(replay.evaluate_row(r)["fired"], [])
        r["values"][8] = 90
        self.assertEqual(replay.evaluate_row(r)["fired"], [120])
        r["values"][4] = None
        self.assertEqual(replay.evaluate_row(r)["fired"], [])


class PacketTests(unittest.TestCase):
    def test_order_and_parity(self):
        grouped = Counter()
        for slot in range(1, 17):
            order = study.schedule(slot)
            self.assertEqual(len(set(k for _, k in order)), 12)
            for arm in study.CONDITIONS:
                cases = [study.bank()[k] for a, k in order if arm == a]
                self.assertEqual(
                    Counter(c[0]["source"] for c in cases),
                    {"Sock Shop": 3, "Nginx lab": 1, "Simulated": 2},
                )
                self.assertEqual(
                    Counter(c[1] for c in cases),
                    {"SUPPORTED": 2, "CONTRADICTED": 2, "UNCERTAIN": 2},
                )
            grouped.update(order)
        self.assertEqual(set(grouped.values()), {8})
        self.assertEqual(len(grouped), 24)

    def test_published_packets_match_generator(self):
        folder = study.BASE / "packets"
        with zipfile.ZipFile(folder / "individual-packets.zip") as z:
            self.assertEqual(len(z.namelist()), 16)
            for i in range(1, 17):
                name = f"study-{i:03}.html"
                self.assertEqual((folder / name).read_text(encoding="utf8"), study.render(i))
                self.assertEqual(z.read(name).decode().replace("\r\n", "\n"), study.render(i))
        for case in study.packet(1)["cases"]:
            self.assertFalse({"reference", "id", "reports", "answer", "evidence"} & case.keys())
        self.assertIn("const practice=true", (folder / "practice.html").read_text(encoding="utf8"))

    def test_recorded_values_and_cache(self):
        bank = study.bank()
        self.assertEqual(bank["er-s6"][0]["usable"], 30)
        self.assertIn("Raw coverage fired", bank["er-s6"][0]["reports"]["alerts"][1])
        self.assertEqual(sum(b[2] for b in bank["repeated"][0]["blocks"]), 10)
        self.assertEqual(sum(b[2] for b in bank["unique"][0]["blocks"]), 200)
        for key, (data, truth, _) in bank.items():
            self.assertEqual(data["reports"]["decision"][0], study.VERDICTS[truth])
            if "points" in data:
                run = longest = 0
                for _, x, _, usable in data["points"]:
                    run = run + 1 if usable and x > data["bound"] else 0
                    longest = max(longest, run)
                self.assertEqual(
                    study.EVIDENCE[key],
                    "sustained"
                    if longest >= 9
                    else "gap"
                    if data["usable"] < 33
                    else "brief"
                    if longest
                    else "within",
                )

    def test_offline_analysis_rejects_bad_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.assertEqual(study.analyse(folder)["participants"], 0)
            path = folder / "example.json"
            rows = [
                dict(
                    index=i,
                    seconds=5,
                    verdict=study.bank()[key][1],
                    evidence=study.EVIDENCE[key],
                    confidence=4,
                )
                for i, (_, key) in enumerate(study.schedule(1))
            ]
            export = dict(
                version=study.VERSION,
                slot=1,
                packet=replay.fingerprint(study.packet(1)),
                consent=True,
                answers=rows,
            )
            for bad in [
                dict(export, consent=False),
                dict(export, answers=rows[:-1]),
                dict(export, packet="changed"),
                dict(export, answers=[dict(rows[0], seconds=float("nan")), *rows[1:]]),
            ]:
                path.write_text(json.dumps(bad))
                with self.assertRaises(ValueError):
                    study.analyse(folder)
            rows[0]["verdict"] = "UNCERTAIN"
            path.write_text(json.dumps(export))
            result = study.analyse(folder)
            self.assertEqual(result["median_decision_minus_alerts"]["verdict"], 1)
            self.assertEqual(result["totals"]["alerts"]["recorded"], 2)
            self.assertEqual(result["totals"]["decision"]["cache"], 1)
            (folder / "copy.json").write_text(json.dumps(export))
            with self.assertRaises(ValueError):
                study.analyse(folder)
