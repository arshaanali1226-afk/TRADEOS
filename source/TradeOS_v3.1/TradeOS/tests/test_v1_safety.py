import unittest, tempfile, json
from pathlib import Path
from unittest.mock import Mock
import pandas as pd
import numpy as np
from tradeos.engine import Config, simulate
from tradeos.feeds import nse
from tradeos.monitor import tick
from tradeos.portfolio import load
from tradeos.algo import advance


class Safety(unittest.TestCase):
    def test_infinite(self):
        with self.assertRaises(ValueError):
            Config(capital=np.inf)

    def test_malformed_signal(self):
        d = load("history", "1d")[0][0]
        with self.assertRaises(ValueError):
            simulate(d, pd.Series(["False"] * len(d)))

    def test_local_time(self):
        c = Mock()
        c.get_historical_candle_data1.return_value.data.candles = [
            ["2026-01-02T09:" + m + ":00", 100, 102, 99, 101, 20] for m in ["15", "30"]
        ]
        with self.assertRaises(ValueError):
            nse("NSE_EQ|TEST", "2026-01-02", "2026-01-02", client=c)

    def test_state_mismatch(self):
        frames = load("history", "1d")[0]
        with tempfile.TemporaryDirectory() as root:
            book = advance(root, frames, "1d")
            book["mode"] = "demo"
            (Path(root) / "screened-1d.json").write_text(json.dumps(book))
            with self.assertRaises(ValueError):
                advance(root, frames, "1d")

    def test_fail_closed(self):
        with tempfile.TemporaryDirectory() as p:
            r = tick(p, Mock(side_effect=TimeoutError))
            self.assertEqual(r["decision"], "PAUSED")
            self.assertIsNone(r["positions"])
