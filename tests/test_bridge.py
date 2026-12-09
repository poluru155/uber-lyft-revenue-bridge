import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bridge import bridge, metrics  # noqa: E402

DATA = json.loads((ROOT / "data" / "inputs.json").read_text())["companies"]


class BridgeTests(unittest.TestCase):
    def test_bridge_ties_to_reported_revenue_change(self):
        for name, c in DATA.items():
            b = bridge(c)
            reported = c["revenue_musd"]["current"] - c["revenue_musd"]["prior"]
            self.assertAlmostEqual(b["volume"] + b["spend"], reported, places=6, msg=name)

    def test_uber_known_values(self):
        b = bridge(DATA["Uber"])
        self.assertAlmostEqual(b["volume"], 2168.0, places=1)
        self.assertAlmostEqual(b["spend"], 239.0, places=1)

    def test_lyft_known_values(self):
        b = bridge(DATA["Lyft"])
        self.assertAlmostEqual(b["volume"], 282.4, places=1)
        self.assertAlmostEqual(b["spend"], -240.0, places=1)

    def test_lyft_riders_did_not_spend_less_but_kept_less(self):
        m = metrics(DATA["Lyft"])
        self.assertGreater(m["gb_per_customer"]["growth"], 0)       # bookings per rider flat/up
        self.assertLess(m["take_rate"]["current"], m["take_rate"]["prior"])  # revenue share of bookings fell

    def test_lyft_reserve_adjustment_still_negative_spend_effect(self):
        b = bridge(DATA["Lyft"], adjusted=True)
        self.assertLess(b["spend"], 0)
        self.assertAlmostEqual(b["spend"], -72.0, places=1)

    def test_percent_of_baseline_effects_sum_to_revenue_growth(self):
        for name, c in DATA.items():
            b = bridge(c)
            growth = c["revenue_musd"]["current"] / c["revenue_musd"]["prior"] - 1
            self.assertAlmostEqual(b["volume_pct"] + b["spend_pct"], growth * 100, places=6, msg=name)

    def test_percent_values_make_both_companies_comparable(self):
        self.assertAlmostEqual(bridge(DATA["Uber"])["volume_pct"], 18.1, places=1)
        self.assertAlmostEqual(bridge(DATA["Lyft"])["spend_pct"], -15.5, places=1)


if __name__ == "__main__":
    unittest.main()
