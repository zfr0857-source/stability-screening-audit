import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run_pipeline as run


class ExpectedResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = run.compute()

    def assertClose(self, actual, expected, tol=0.002):
        self.assertLess(abs(actual - expected), tol, f"{actual} vs {expected}")

    def test_membership(self):
        m = self.r["membership"]
        self.assertEqual(m["candidates"], 9000)
        self.assertEqual(m["in_full_dataset3"], 7479)
        self.assertEqual(m["in_single_dataset3"], 7181)
        self.assertEqual(m["in_standard_test"], 0)
        self.assertEqual(m["domains_total"], 30)
        self.assertEqual(m["domains_in_full_dataset3"], 26)
        self.assertEqual(m["g0_like_domains"], 27)
        self.assertEqual(m["g0_verified_domains"], 26)
        self.assertEqual(m["dataset3_full"]["rows"], 607839)
        self.assertEqual(m["dataset3_single"]["rows"], 1836063)
        self.assertEqual(m["dataset3_single"]["unique_keys"], 271231)

    def test_interval_field(self):
        self.assertClose(self.r["interval_field"]["ratio_median"], 1.0, 1e-6)

    def test_label_contracts(self):
        expected = {
            "L0": 3.1411,
            "ddG_ML_direction": 2.6844,
            "U0": 2.8133,
            "U2": 2.6100,
            "G0_only": 3.3494,
            "Stabilizing_mut": 0.2022,
        }
        for name, value in expected.items():
            self.assertClose(self.r["label_contracts"][name]["delta"], value, 0.01)

    def test_historical_pools(self):
        pools = self.r["historical_pools"]
        self.assertClose(pools["combined_300"]["delta"], 3.9111, 0.01)
        self.assertClose(pools["evaluation_only"]["delta"], 3.2546, 0.01)
        self.assertClose(pools["combined_300_g0"]["delta"], 4.1340, 0.01)
        self.assertClose(pools["evaluation_only_g0"]["delta"], 3.3600, 0.01)

    def test_decision_metrics(self):
        expected = {
            "all_50": (0.3411, 0.3637, 0.0226),
            "g0_46": (0.3491, 0.3740, 0.0249),
            "dataset3_46": (0.3383, 0.3612, 0.0229),
        }
        for name, (t0, t3, delta) in expected.items():
            result = self.r["decision_metrics"][name]
            self.assertClose(result["mcc_T0"], t0, 0.01)
            self.assertClose(result["mcc_T3"], t3, 0.01)
            self.assertClose(result["delta"], delta, 0.01)

    def test_conservative_bound(self):
        bound = self.r["conservative_bound"]
        self.assertClose(bound["delta"], 2.3767, 0.01)
        self.assertClose(bound["ci_low"], 1.7122, 0.01)
        self.assertClose(bound["ci_high"], 3.0967, 0.01)
        self.assertClose(bound["max_delta"], 3.3980, 0.01)
        self.assertEqual(bound["unknown_hits"], 131)

    def test_effect_strata(self):
        expected = {
            "hist_30_weak": 0.6125,
            "hist_30_strong": 0.9288,
            "g0_26_weak": 0.6125,
            "g0_26_strong": 0.9665,
            "dataset3_26_weak": 0.6131,
            "dataset3_26_strong": 0.9751,
        }
        for name, value in expected.items():
            self.assertClose(self.r["effect_strata"][name]["auc"], value, 0.01)

    def test_failures(self):
        self.assertEqual(self.r["failure_domains"], ["6OBK.pdb"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
