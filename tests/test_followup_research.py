"""Checks for the follow-up pilot. Synthetic responses never leave temporary directories."""

import csv
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from driftwatch.runtime.acs import AssumptionCheckSpec
from driftwatch.runtime.comparison import Observation, compare_reduction
from driftwatch.runtime.evaluator import evaluate
from driftwatch.runtime.extract import FAMILIES, infer_assumptions
from scripts.research import heldout_review as review
from scripts.research.score_cache_pilot import score

try:
    from fastapi.testclient import TestClient

    from scripts.research import developer_study as study
except ModuleNotFoundError:
    study = None


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.base = [Observation(str(i), "keys", 20, 20, "digest") for i in range(2)]

    def compare(self, rows):
        return compare_reduction(self.base, rows, expected_blocks=2, minimum_reduction=0.5)

    def test_effect_and_abstention(self):
        low = [replace(r, value=1) for r in self.base]
        self.assertEqual(self.compare(low[::-1])["status"], "SUPPORTED")
        self.assertEqual(self.compare(self.base)["status"], "CONTRADICTED")
        self.assertEqual(self.compare([low[0], self.base[1]])["reason"], "INTERVAL_CROSSES_TARGET")
        for bad in (
            low[:1],
            low[:1] * 2,
            [replace(r, exposure=1) for r in low],
            [replace(r, workload="other") for r in low],
            [replace(r, response_digest="different") for r in low],
            [replace(r, value=float("nan")) for r in low],
        ):
            self.assertEqual(self.compare(bad)["status"], "UNCERTAIN")
        self.base[0] = replace(self.base[0], value=0)
        self.assertEqual(self.compare(low)["reason"], "UNUSABLE_MEASUREMENT")

    def test_live_capture_replays_offline(self):
        folder = review.BASE / "cache_run"
        self.assertEqual(score(folder), json.loads((folder / "summary.json").read_text()))

    def test_blind_forms_and_coverage(self):
        docs = review.documents()
        self.assertEqual(len(docs), 28)
        self.assertEqual(len(review.screening()), len(docs))
        orders = []
        for n in (1, 2):
            path = review.BASE / f"review/reviewer_{n}.csv"
            with path.open(encoding="utf8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(list(rows[0]), review.FIELDS)
            self.assertCountEqual([r["id"] for r in rows], docs.keys())
            self.assertTrue(all(not r[field] for r in rows for field in review.FIELDS[3:]))
            orders.append([r["id"] for r in rows])
            with self.assertRaises(ValueError):
                review.labels(path)
        self.assertNotEqual(*orders)

    def test_agreement(self):
        a = dict(x=True, y=False)
        self.assertEqual(review.agreement(a, a)["kappa"], 1)
        self.assertEqual(review.agreement(a, dict(x=False, y=True))["kappa"], -1)
        self.assertIsNone(review.agreement({"a": True}, {"a": True})["kappa"])

    def test_classification_evidence(self):
        folder = review.BASE / "heldout"
        predictions = [
            json.loads(x) for x in (folder / "predictions.jsonl").read_text().splitlines()
        ]
        repair = [json.loads(x) for x in (folder / "exploratory.jsonl").read_text().splitlines()]
        verified = [x for x in predictions if x["quote_verified"]]
        self.assertEqual(len(predictions), 29)
        self.assertEqual(sum(x["evidence_source"] == "INVALID" for x in predictions), 27)
        self.assertEqual(len(verified), 18)
        self.assertEqual(sum(x["label"] in FAMILIES for x in repair), 3)
        empty = review.score(dict.fromkeys(review.documents(), False))
        self.assertIsNone(empty["original"]["recall"])
        self.assertEqual(empty["exploratory"]["fp"], 3)
        self.assertCountEqual(
            [(x["id"], x["index"], x["quote_sha256"]) for x in verified],
            [(x["id"], x["index"], x["quote_sha256"]) for x in repair],
        )

    def test_invalid_inference_stays_unclassified(self):
        from unittest.mock import Mock

        client = Mock()
        quote = "A single database is enough for now."
        client.complete.return_value.text = json.dumps(
            {
                "inferred": [
                    dict(
                        statement="Traffic is low",
                        anchor_quote=quote,
                        runtime_family="LATENCY | THROUGHPUT",
                    )
                ]
            }
        )
        items, _ = infer_assumptions(client, quote)
        self.assertTrue(items[0]["anchor_verified"])
        self.assertIsNone(items[0]["runtime_family"])


@unittest.skipUnless(study, "Install the app and dev extras")
class DeveloperTests(unittest.TestCase):
    def test_counterbalance_and_fixture(self):
        first = [study.tasks(slot)[0] for slot in range(1, 5)]
        self.assertEqual(len({(r["arm"], r["form"]) for r in first}), 4)
        for t in study.tasks(1):
            spec = AssumptionCheckSpec(
                spec_id="test",
                assumption_id="task",
                assumption_text=t["text"],
                metric=t["metric"],
                aggregation="RATE_SUM",
                comparator="<=",
                threshold=t["limit"],
                unit="events/s",
                scope={"service": t["service"], "env": "prod"},
                lookback_seconds=600,
            )
            self.assertTrue(study.check_config(t, spec.to_dict()))
            self.assertEqual(evaluate(spec, study.Fixture(t), 1800000000).status.value, t["answer"])

    def test_no_data_partial_duplicates_and_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.assertEqual(study.analyse(folder)["participants"], 0)
            results = [
                dict(
                    index=i,
                    arm=t["arm"],
                    service=t["service"],
                    form=t["form"],
                    answer=t["answer"],
                    configuration_correct=True,
                    answer_correct=True,
                    seconds=15,
                    confidence=3,
                )
                for i, t in enumerate(study.tasks(1))
            ]
            data = dict(slot=1, consent=True, version=study.VERSION, results=results)
            path = folder / "first.json"
            for wrong in (
                dict(data, consent=False),
                dict(data, results=results[:-1]),
                dict(data, results=[dict(results[0], confidence=6), *results[1:]]),
            ):
                path.write_text(json.dumps(wrong))
                with self.assertRaises(ValueError):
                    study.analyse(folder)
            path.write_text(json.dumps(data))
            self.assertEqual(study.analyse(folder)["median_assisted_minus_manual"]["both"], 0)
            (folder / "copy.json").write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                study.analyse(folder)

    @unittest.skipUnless((review.ROOT / "web/dist/index.html").exists(), "Build web first")
    def test_consent_and_withdrawal(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = study.study_app(Path(tmp), 2)
            with TestClient(app, base_url="http://127.0.0.1:8010") as client:
                client.get("/study")
                self.assertEqual(client.post("/study/begin", json={}).status_code, 403)
                self.assertEqual(
                    client.post("/study/consent", json={"consent": True}).status_code, 200
                )
                task = client.post("/study/begin", json={}).json()
                self.assertNotIn("answer", task)
                route = "/api/v1/runtime/assumptions/" + task["aid"]
                self.assertEqual(client.get(route).status_code, 200)
                self.assertEqual(client.post(route + "/draft", json={}).status_code, 403)
                self.assertEqual(client.post("/study/withdraw", json={}).status_code, 200)
                self.assertEqual(client.get(route).status_code, 403)
                self.assertEqual(client.post("/study/next", json={}).status_code, 403)
