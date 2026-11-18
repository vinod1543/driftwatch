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
        self.assertEqual(check(phases((50, 270), (200, 30), (50, 300))), ("HOLDS", "SUPPORTED"))  # tolerated
        self.assertEqual(
            check(phases((50, 120), (200, 480)), [(S + 150, S + 600)]), ("VIOLATED", "UNCERTAIN")
        )
        self.assertEqual(check(phases((50, 600)), [(S + 420, S + 600)]), ("HOLDS", "UNCERTAIN"))
        self.assertEqual(check(phases((200, 240), (50, 360))), ("VIOLATED", "CONTRADICTED"))

    def test_violation_observed_before_outage_still_contradicts(self):
        self.assertEqual(
            check(phases((200, 400), (50, 200)), [(S + 300, S + 600)]), ("VIOLATED", "CONTRADICTED")
        )



class RatioTruthTests(unittest.TestCase):
    def test_error_ratio_designs(self):
        from driftwatch.experiment.truth import derive_ratio

        def run(err_parts, unobserved=()):
            errors = []
            for share, seconds in err_parts:
                errors += [50.0 * share] * seconds
            totals = [50.0] * len(errors)
            r = derive_ratio(server_errors=errors, all_failures=errors, totals=totals,
                             window_start=S, threshold=0.01, unobserved=unobserved)
            return r.scenario_truth, r.warranted_status

        self.assertEqual(run([(0, 600)]), ("HOLDS", "SUPPORTED"))
        self.assertEqual(run([(0, 180), (1.0, 300), (0, 120)]), ("VIOLATED", "CONTRADICTED"))
        self.assertEqual(run([(0, 600)], [(S + 420, S + 600)]), ("HOLDS", "UNCERTAIN"))



class LatencyTruthTests(unittest.TestCase):
    def test_latency_designs(self):
        from driftwatch.experiment.truth import derive_latency

        def run(parts, unobserved=()):
            durations = []
            for seconds_value, n in parts:
                durations += [[seconds_value] * 10 for _ in range(n)]
            r = derive_latency(durations=durations, window_start=S, threshold=1.0, unobserved=unobserved)
            return r.scenario_truth, r.warranted_status

        self.assertEqual(run([(0.05, 600)]), ("HOLDS", "SUPPORTED"))
        self.assertEqual(run([(0.05, 180), (2.05, 300), (0.05, 120)]), ("VIOLATED", "CONTRADICTED"))
        self.assertEqual(run([(0.05, 600)], [(S + 420, S + 600)]), ("HOLDS", "UNCERTAIN"))


if __name__ == "__main__":
    unittest.main()
