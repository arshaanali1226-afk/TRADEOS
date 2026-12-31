import unittest
import numpy as np
import pandas as pd
from v11.audit import choose, align_gate, validate_grid


class Handoff(unittest.TestCase):
    def test_gate_loss_and_return(self):
        b = np.array([0, 1, 1, 1, 0, 1, 1, 0], bool)
        g = np.array([0, 1, 0, 1, 1, 0, 1, 1], bool)
        flat = np.zeros(8, bool)
        self.assertEqual(
            choose(b, g, flat, "agreement").tolist(), [0, 1, 0, 1, 0, 0, 1, 0]
        )
        self.assertEqual(choose(b, g, flat, "entry").tolist(), [0, 1, 1, 1, 0, 0, 0, 0])

    def test_flat_reentry(self):
        b = np.array([0, 1, 1, 1, 1, 0, 1], bool)
        flat = np.array([0, 0, 1, 0, 0, 0, 0], bool)
        self.assertEqual(choose(b, b, flat, "once").tolist(), [0, 1, 0, 0, 0, 0, 1])

    def test_prefix(self):
        x = np.array([0, 1, 0, 1, 1, 1, 0, 1], bool)
        for a in ("base", "agreement", "once", "entry"):
            np.testing.assert_array_equal(
                choose(x, x, ~x, a)[:5], choose(x[:5], x[:5], ~x[:5], a)
            )

    def test_higher(self):
        base = pd.DataFrame(dict(close_time=np.arange(1, 101)))
        h = pd.DataFrame(dict(close_time=np.arange(2, 101, 2), close=np.arange(1, 51)))
        r = align_gate(base, h)
        self.assertTrue(r.valid.iloc[79])
        self.assertFalse(r.valid.iloc[78])
        self.assertTrue(
            (r.available.dropna() <= base.close_time.loc[r.available.notna()]).all()
        )

    def test_gap(self):
        with self.assertRaises(ValueError):
            validate_grid(np.array([0, 300000, 900000]), 300000)
