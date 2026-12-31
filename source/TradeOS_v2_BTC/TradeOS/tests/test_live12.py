import unittest
import numpy as np
import pandas as pd
from live12.run import read_capture, START
from v11.data import STEP
from v12.batch import replay, Rule


class LiveSnapshot(unittest.TestCase):
    def test_capture(self):
        bars, quotes, end = read_capture()
        self.assertEqual(quotes.asset.nunique(), 57)
        self.assertEqual(len(bars), 171)
        self.assertEqual(end, START + 3 * STEP)
        self.assertTrue((quotes.ask >= quotes.bid).all())

    def test_paper_no_forced_exit(self):
        t = START + np.arange(3) * STEP
        d = pd.DataFrame(100.0, index=t, columns=["X"])
        m = np.zeros((3, 1), bool)
        m[1] = True
        p = replay(
            dict(open=d, high=d, low=d, close=d),
            m,
            Rule("test", 0.02, 5),
            "2026-12-29",
            "2026-12-29 12:00:00",
            paper=True,
        )
        self.assertEqual(len(p["closed"]), 0)
        self.assertEqual(len(p["positions"]), 1)
        self.assertEqual(p["positions"][0]["entry_ms"], t[2])
        self.assertLess(p["equity"], 107)
        self.assertFalse(p["routing"])

    def test_current_signal_not_filled(self):
        t = START + np.arange(3) * STEP
        d = pd.DataFrame(100.0, index=t, columns=["X"])
        m = np.zeros((3, 1), bool)
        m[2] = True
        p = replay(
            dict(open=d, high=d, low=d, close=d),
            m,
            Rule("test", 0.02, 5),
            "2026-12-29",
            "2026-12-29 12:00:00",
            paper=True,
        )
        self.assertEqual(p["pending_signals"], ["X"])
        self.assertFalse(p["positions"])
        self.assertEqual(p["equity"], 107)
