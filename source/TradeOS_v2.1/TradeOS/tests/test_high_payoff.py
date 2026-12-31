import unittest
import numpy as np
import pandas as pd
from v12.batch import Rule, barrier, replay, signals, read_new, OUT
from v11.data import ms, STEP


class RiskReward(unittest.TestCase):
    def test_gap(self):
        self.assertEqual(barrier(92, 90, 112, 98, 110), (92, "gap_stop"))
        self.assertEqual(barrier(112, 90, 115, 98, 110), (110, "target"))

    def test_collision(self):
        self.assertEqual(barrier(100, 97, 111, 98, 110), (98, "stop_both"))
        self.assertEqual(barrier(100, 99, 111, 98, 110), (110, "target"))

    def test_same_bar_stop(self):
        t = ms("2024-01-01") + np.arange(6) * STEP
        d = pd.DataFrame(100.0, index=t, columns=["X"])
        low = d.copy()
        high = d.copy()
        low.iloc[1] = 97
        high.iloc[1] = 112
        s = np.zeros(d.shape, bool)
        s[0] = True
        r, l, c = replay(
            dict(open=d, low=low, high=high, close=d),
            s,
            Rule("test", 0.02, 5),
            "2024-01-01",
            "2024-01-02",
        )
        self.assertEqual(l[0]["reason"], "stop_both")
        self.assertEqual(l[0]["entry_ms"], t[1])
        self.assertEqual(l[0]["exit_bar_ms"], t[1])
        self.assertAlmostEqual(c[-1], 107 + r["net"])

    def test_below_minimum(self):
        t = ms("2024-01-01") + np.arange(6) * STEP
        d = pd.DataFrame(100.0, index=t, columns=["X"])
        s = np.zeros(d.shape, bool)
        s[0] = True
        r, l, c = replay(
            dict(open=d, low=d, high=d, close=d),
            s,
            Rule("test", 0.02, 5),
            "2024-01-01",
            "2024-01-02",
            fraction=0.015,
        )
        self.assertEqual(len(l), 0)
        self.assertEqual(r["below_buy"], 1)

    def test_prefix(self):
        x = read_new()
        for k, m in signals(x).items():
            y = {a: d.iloc[:1400] for a, d in x.items()}
            np.testing.assert_array_equal(signals(y)[k], m[:1400])

    def test_release(self):
        x = pd.read_csv(OUT / "validation.csv")
        l = pd.read_csv(OUT / "trades.csv")
        for r in x.itertuples():
            g = l[(l.panel == r.panel) & (l.cost == r.cost) & (l.delay == r.delay)]
            self.assertEqual(len(g), r.trades)
            self.assertAlmostEqual(g.pnl.sum(), r.net)
            self.assertTrue((g.entry_ms - g.signal_ms == 1 + r.delay * STEP).all())
            self.assertTrue((g.exit_bar_ms >= g.entry_ms).all())
        self.assertEqual(len(pd.read_csv(OUT / "development.csv")), 108)
        self.assertEqual(len(pd.read_csv(OUT / "wider.csv")), 72)
