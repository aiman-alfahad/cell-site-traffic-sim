"""Basic checks. Run with:  python -m unittest discover tests"""
import unittest

import numpy as np

from celltraffic import Scenario, run, summarize
from celltraffic.cell import evaluate_cell
from celltraffic.config import TECHNOLOGIES
from celltraffic.kpis import max_subscribers
from celltraffic.traffic import expected_site_demand_mbps, service_mix


class TestModel(unittest.TestCase):
    def test_daily_volume_is_preserved(self):
        minutes = np.arange(1440)
        d = expected_site_demand_mbps(minutes, "residential", 1000, 1.0)
        gb = d.sum() * 60 / 8000
        self.assertAlmostEqual(gb, 1000.0, delta=10)  # 1000 subs x 1 GB

    def test_service_mix_sums_to_one(self):
        for h in range(24):
            for area in ("residential", "business", "university", "highway"):
                self.assertAlmostEqual(sum(service_mix(h, area, event=True).values()), 1.0)

    def test_congestion_behaviour(self):
        ok = evaluate_cell(50, 10, 100, 25, 60)
        bad = evaluate_cell(150, 50, 100, 25, 60)
        self.assertEqual(ok.unserved_mbps, 0)
        self.assertAlmostEqual(bad.unserved_mbps, 50)
        self.assertGreater(bad.latency_ms, ok.latency_ms)
        self.assertLess(bad.new_user_mbps, ok.new_user_mbps)

    def test_capacity_values(self):
        self.assertAlmostEqual(TECHNOLOGIES["4g"].site_capacity_mbps, 294, delta=1)
        self.assertGreater(TECHNOLOGIES["5g"].site_capacity_mbps, 4 * TECHNOLOGIES["4g"].site_capacity_mbps)

    def test_5g_supports_more_users(self):
        self.assertGreater(max_subscribers("5g", "residential", 0.8), max_subscribers("4g", "residential", 0.8))

    def test_simulation_runs_and_busy_hour_is_evening(self):
        df = run(Scenario(days=1, step_min=5))
        k = summarize(df)
        self.assertTrue(k["busy_hour"].startswith(("19", "20", "21")))
        self.assertGreater(k["avg_daily_served_GB"], 1000)


if __name__ == "__main__":
    unittest.main()
