"""Integration and integrity checks. All answers in these tests are artificial."""

import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/research"))
try:
    from collect_replication import capture, join
    from independent_recovery import (
        lock,
        locked,
        measurement,
        read,
        reconcile,
        run,
        save,
        score,
        unseal,
    )
    from recovery_inference import agreement, check_evidence, exact_sign
    from rehearse_recovery import demo
    from test_recovery import archive_server
finally:
    sys.path.pop(0)


def response(name, reviewer, mapping, code, disagree=False):
    rows = []
    for token, key in mapping.items():
        status = "CONTRADICTED" if key == "sample-0" else "SUPPORTED"
        rows.append(dict(token=token, telemetry=status, ledger="UNCERTAIN" if disagree and key == "sample-0"
                         else status, recoverable="YES", reason="Software fixture"))
    save(name, dict(final=True, study=code, reviewer=reviewer, ratings=rows))
    return name


class TestIndependent(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.folder = demo(self.base / "practice")
        self.plan, self.trial, self.code = measurement(self.folder)

    def votes(self, disagree=False):
        return [response(self.base / (role + ".json"), self.plan[role], self.trial["mapping"][role],
                         self.code, disagree and role == "reviewer_b") for role in ("reviewer_a", "reviewer_b")]

    def test_distinct_packets_and_adjudication(self):
        a, b = self.votes(disagree=True)
        self.assertFalse(set(self.trial["mapping"]["reviewer_a"]) & set(self.trial["mapping"]["reviewer_b"]))
        text = (self.folder / "reviewer_a.html").read_text(encoding="utf8")
        for secret in ("selective_batch", "body_bytes", "test-B", "sample-0", "test-host"):
            self.assertNotIn(secret, text)
        self.assertEqual(reconcile(self.folder, a, b)["disputes"], 1)
        with self.assertRaises(ValueError):
            score(self.folder)
        reviews, _ = unseal(self.folder / "private/reviews.json")
        self.assertEqual(reviews["agreement"]["ledger"]["observed"], 0.5)
        third = response(self.base / "third.json", self.plan["adjudicator"], reviews["disputed"], self.code)
        score(self.folder, third)
        result, _ = unseal(self.folder / "private/report.json")
        self.assertEqual(len(result["blocks"]), 1)
        self.assertEqual(result["blocks"]["test-block"]["opportunities"], 4)
        self.assertIsNone(result["test"])
        self.assertEqual(result["budgets"]["0"]["selective_batch"]["resolved"], 2)
        self.assertEqual(result["budgets"]["0"]["span"]["resolved"], 2)
        with self.assertRaises(FileExistsError):
            score(self.folder, third)

    def test_refuse_partial_duplicate_or_wrong_reviewer(self):
        a, b = self.votes()
        for incorrect in (a, b):
            with self.assertRaises(ValueError):
                reconcile(self.folder, incorrect, incorrect)
        for i, change in enumerate((dict(final=False), dict(ratings=[]),
                                    dict(ratings=read(b)["ratings"][:1]*2), dict(study="different"))):
            path = self.base / f"invalid{i}.json"
            save(path, read(b) | change)
            with self.assertRaises(ValueError):
                reconcile(self.folder, a, path)
        self.assertEqual(reconcile(self.folder, a, b)["disputes"], 0)
        score(self.folder)

    def test_changed_records_and_time_travel(self):
        for case in self.plan["cases"]:
            case.update(live_source="live", witness_source="witness", ledger_source="ledger",
                        archive_snapshot="snapshot")
        for i, change in enumerate((dict(mode="prospective"), dict(reviewer_b=self.plan["reviewer_a"]),
                                    dict(block_count=2))):
            path = self.base / f"plan{i}.json"
            save(path, self.plan | change)
            with self.assertRaises(ValueError):
                lock(self.base / f"session{i}", path)
        path = self.folder / "private/attempts.jsonl"
        with path.open("a") as f:
            f.write("{}\n")
        with self.assertRaises(ValueError):
            measurement(self.folder)
        path = self.folder / "lock.json"
        data = read(path)
        data["record"]["seed"] += 1
        path.write_text(json.dumps(data), encoding="utf8")
        with self.assertRaises(ValueError):
            locked(self.folder)

    def test_duplicate_blocks_rejected(self):
        self.plan["cases"][1]["block"] = "new-block"
        self.plan["block_count"] = 2
        save(self.base / "changed.json", self.plan)
        with self.assertRaises(ValueError):
            lock(self.base / "another-run", self.base / "changed.json")

    def test_missing_evidence_and_unbought_read(self):
        item = self.trial["packets"]["sample-0"]
        case = dict(item["live"], spec=item["rule"], start=1000)
        result = self.trial["cases"]["sample-0"][0]["selective_batch"]
        self.assertEqual(check_evidence(case, result), "CONTRADICTED")
        self.assertEqual(check_evidence(case, dict(calls=0)), "UNCERTAIN")
        result["requests"][0]["start"] += 1
        with self.assertRaises(ValueError):
            check_evidence(case, result)

    def test_statistics(self):
        self.assertIsNone(exact_sign([0, 0])["exact_p"])
        result = exact_sign([1]*6 + [0]*90)
        self.assertAlmostEqual(result["exact_p"], 0.03125)
        self.assertAlmostEqual(result["conditional_win_ci95"][0], 0.025**(1/6))
        self.assertEqual(exact_sign([1, -1])["exact_p"], 1)
        self.assertAlmostEqual(exact_sign([-1]*6)["conditional_win_ci95"][1], 1-0.025**(1/6))
        a = {"a": {"key": "yes"}, "b": {"key": "yes"}}
        self.assertIsNone(agreement(a, a, "key")["kappa"])

    def test_collector_join_and_endpoint_binding(self):
        folder = self.base / "captured"
        case = self.plan["cases"][0]
        start = int(time.time()) + 10
        case.update(start=start, live_source="live", witness_source="witness",
                    archive_snapshot="snapshot", ledger_source="ledger")
        self.plan.update(cases=[case], intake="collector", settle_seconds=1)
        save(self.base / "plan.json", self.plan)
        lock(folder, self.base / "plan.json")

        def point(t, raw):
            return t if raw else 0

        def partial(t, raw):
            return None if t <= start + 60 else point(t, raw)

        with archive_server(partial) as (live, _), archive_server(point) as (witness, _), archive_server(
                point) as (archive, _):
            urls = self.base / "urls.json"
            save(urls, {"snapshot": dict(live=live, witness=witness, archive=archive, deployment=case["deployment"])})
            with patch("collect_replication.time") as clock:
                clock.time.return_value = start - 2
                capture(folder, urls)
            ledger = self.base / "ledger.jsonl"
            ledger.write_text(json.dumps(dict(id=case["id"], deployment=case["deployment"], start=start,
                                              source="ledger", unit="jobs", values=[0]*9)), encoding="utf8")
            join(folder, ledger)
            observed = folder / "observations.jsonl"
            self.assertEqual(read(observed)["values"], [None]*5 + [0]*4)
            bad = self.base / "different.json"
            bad.write_text(urls.read_text() + " ", encoding="utf8")
            with self.assertRaisesRegex(ValueError, "endpoints changed"):
                run(folder, observed, bad)
            run(folder, observed, urls)
            _, trial, _ = measurement(folder)
            self.assertEqual(trial["cases"][case["id"]][0]["full"]["status"], "SUPPORTED")
