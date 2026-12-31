import unittest
import numpy as np
import pandas as pd
from v1.datafeed import dataset, SPLIT, volumes
from v1.signals import make, training_set
from v1.broker import replay, review
from v1.books import summarize, sweep


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frames = volumes(dataset())

    def test_prefix(self):
        d = self.frames["BTC"]
        full = make(d)
        for i in (980, 2777):
            pd.testing.assert_frame_equal(full.iloc[:i], make(d.iloc[:i]))

    def test_isolation(self):
        x = pd.DataFrame(
            dict(
                asset=["ADA", "BTC", "SOL", "ETH", "XRP", "LINK"],
                exit_i=[10, 100, SPLIT - 24, SPLIT - 25, SPLIT + 2, 20],
            )
        )
        self.assertEqual(list(training_set(x).asset), ["BTC", "ETH"])

    def test_stop(self):
        o = np.full((40, 2), 100.0)
        c = o.copy()
        c[2:, 0] = 90
        o[3:, 0] = 93
        rows, curve, halt = replay(o, c, {1: [(0, 1.0)]})
        self.assertEqual((rows[0]["entry_i"], rows[0]["exit_i"]), (2, 3))
        self.assertEqual(rows[0]["reason"], "stop")
        self.assertAlmostEqual(curve[-1], 10000 + rows[0]["pnl"])
        self.assertFalse(halt)

    def test_halt(self):
        o = np.full((40, 2), 100.0)
        c = o.copy()
        c[2:] = 60
        rows, curve, halt = replay(o, c, {1: [(0, 1.0), (1, 1.0)], 6: [(0, 1.0)]})
        self.assertTrue(halt)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r["reason"] == "halt" for r in rows))

    def test_expiry_and_cost(self):
        o = np.full((40, 2), 100.0)
        rows, e, _ = replay(o, o, {1: [(0, 1.0)], 2: [(0, 1.0)]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["exit_i"], 26)
        self.assertLess(e[-1], 10000)

    def test_gate(self):
        self.assertFalse(review(299, 0.8, 2, 1, 0.02, 1))
        self.assertFalse(review(300, 0.8, 2, 1, 0.02, -1))
        self.assertTrue(review(300, 0.6, 1.5, 1, 0.05, 1))

    def test_books(self):
        self.assertAlmostEqual(sweep([[10, 1], [12, 2]], 22), 11)
        self.assertIsNone(sweep([[10, 1]], 11))
        with self.assertRaises(ValueError):
            summarize(
                dict(
                    symbol="BTCUSDT",
                    bids=[[100, 1]],
                    asks=[[99, 1]],
                    lastUpdateId=1,
                    received_ms=5,
                    requested_ms=1,
                )
            )
