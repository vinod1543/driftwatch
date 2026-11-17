"""Engineering tests: truth-v1 assigns the designed reference for each scenario shape.

Count series are built from the scenario phase designs; they are not observations.
"""

import unittest

from driftwatch.experiment.truth import derive

S = 1_000_000


def phases(*parts):
    out = []
    for rate, seconds in parts:
        out += [float(rate)] * seconds
    return out


def check(counts, unobserved=()):
    result = derive(counts=counts, window_start=S, threshold=100, upper=True, unobserved=unobserved)
    return result.scenario_truth, result.warranted_status


class TruthDesignTests(unittest.TestCase):
    def test_designed_scenarios(self):
        self.assertEqual(check(phases((50, 600))), ("HOLDS", "SUPPORTED"))
        self.assertEqual(check(phases((50, 180), (200, 300), (50, 120))), ("VIOLATED", "CONTRADICTED"))
        self.assertEqual(check(phases((50, 270), (200, 30), (50, 300))), ("AMBIGUOUS", "AMBIGUOUS"))
        self.assertEqual(
            check(phases((50, 120), (200, 480)), [(S + 150, S + 600)]), ("VIOLATED", "UNCERTAIN")
        )
        self.assertEqual(check(phases((50, 600)), [(S + 420, S + 600)]), ("HOLDS", "UNCERTAIN"))
        self.assertEqual(check(phases((200, 240), (50, 360))), ("VIOLATED", "CONTRADICTED"))

    def test_violation_observed_before_outage_still_contradicts(self):
        self.assertEqual(
            check(phases((200, 400), (50, 200)), [(S + 300, S + 600)]), ("VIOLATED", "CONTRADICTED")
        )


if __name__ == "__main__":
    unittest.main()
