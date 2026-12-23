"""Checks on the independent Docker smoke-test scorer, using small fixtures."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/research"))
try:
    from recovery_power import conditional_power, critical, power
    from verify_recovery_check import certificate, full_reference, inspect_reads, ledger_reference
finally:
    sys.path.pop(0)


class CheckRecoveryAudit(unittest.TestCase):
    def test_exact_sign_sensitivity(self):
        self.assertEqual(critical(5), -1)
        self.assertEqual(critical(6), 0)
        self.assertAlmostEqual(conditional_power(6, 0.5), 2 / 64)
        self.assertEqual(power(100, 1, 1), 0)
        self.assertEqual(power(10, 1, 0), 1)
        self.assertAlmostEqual(power(6, 1, 0.5), 1 / 64)
        for n in range(1, 100):
            self.assertLessEqual(power(n, 0.5, 0.25), 0.05)

    def setUp(self):
        self.stamps = [5 * i - 0.5 for i in range(11)]
        self.rates = [2] * 11

    def test_undetermined_when_four_signs_could_breach(self):
        self.rates[4:8] = [8, 8, None, 8]
        self.stamps[6] = None
        self.assertEqual(certificate(self.rates, self.stamps), "UNCERTAIN")
        self.rates[6], self.stamps[6] = 2, 29.5
        self.assertEqual(certificate(self.rates, self.stamps), "SUPPORTED")
        self.rates[6] = 8
        self.assertEqual(certificate(self.rates, self.stamps), "CONTRADICTED")
        self.stamps[7] -= 0.1
        self.assertEqual(certificate(self.rates, self.stamps), "UNCERTAIN")

    def test_incomplete_reference_not_ground_truth(self):
        self.stamps[4] -= 4
        with self.assertRaises(ValueError):
            full_reference(dict(values=self.rates, stamps=self.stamps))

    def test_client_uses_completions_not_attempts(self):
        log = [(0, 1, 200)] * 60 + [(0, 5, 200)] * 10 + [(0, 4, 500)] * 30
        rates, label = ledger_reference(log, 10)
        self.assertEqual((rates[0], rates[1], label), (7, 0, "SUPPORTED"))

    def test_unread_evidence_cannot_justify_support(self):
        self.rates[3:7] = [9, 9, 2, 9]
        archived = dict(values=self.rates, stamps=self.stamps)
        row = dict(start=100, values=self.rates.copy(), stamps=self.stamps.copy())
        row["values"][5] = row["stamps"][5] = None
        result = dict(status="SUPPORTED", calls=0, body_bytes=0)
        inspect_reads(row, archived, result, "v2", 2, 4096)
        self.assertTrue(result["unjustified"])
        result.update(calls=2, body_bytes=220, requests=[dict(start=125, end=125, accepted=1)])
        inspect_reads(row, archived, result, "selective", 2, 4096)
        self.assertFalse(result["unjustified"])
        with self.assertRaises(ValueError):
            inspect_reads(row, archived, result, "selective", 2, 219)
        result["requests"][0]["start"] = 120
        with self.assertRaises(ValueError):
            inspect_reads(row, archived, result, "selective", 2, 4096)
