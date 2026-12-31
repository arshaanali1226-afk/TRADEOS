import json
import unittest
import numpy as np
import pandas as pd
from v1.datafeed import HERE, digest, dataset, volumes, HOUR
from v1.books import snapshots
from v1.profile import profiles
from v1.watch import FIRST, extend
from v1.models import predict
from fastapi.testclient import TestClient
from tradeos.api import app

R = HERE / "results"


class Release(unittest.TestCase):
    def test_integrity(self):
        for rel, expected in json.loads((R / "checksums.json").read_text()).items():
            self.assertEqual(digest(HERE / rel), expected, rel)

    def test_price_level_reconciliation(self):
        levels, stats = profiles()
        self.assertEqual(stats.fills.sum(), 19596)
        np.testing.assert_allclose(levels.buy + levels.sell, levels.quantity)

    def test_observations(self):
        d = snapshots()
        self.assertEqual(d.repeat.sum(), 0)
        self.assertTrue((d.groupby("symbol").size() == 5).all())
        self.assertTrue((d.spread_bp > 0).all())

    def test_ledger(self):
        trades = pd.read_csv(R / "trades.csv")
        replay = pd.read_csv(R / "all_runs.csv")
        self.assertEqual(len(replay), 96)
        self.assertTrue(
            (
                pd.to_datetime(trades.entry, utc=True)
                .astype("datetime64[ms, UTC]")
                .astype("int64")
                == trades.signal_close_ms + 1
            ).all()
        )
        self.assertTrue((trades.exit_i >= trades.entry_i).all())
        self.assertTrue((trades.exit_i - trades.entry_i <= 24).all())
        for row in replay.itertuples():
            g = trades[
                (trades.pair == row.pair)
                & (trades.rule == row.rule)
                & (trades.arm == row.arm)
                & (trades.cost == row.cost)
            ]
            self.assertEqual(len(g), row.trades)
            self.assertAlmostEqual(g.pnl.sum(), row.net)
            self.assertAlmostEqual((g.entry_fee + g.exit_fee).sum(), row.fees)

    def test_frozen_models(self):
        g = pd.read_parquet(R / "scores.parquet")
        for n in ["LightGBM", "XGBoost"]:
            np.testing.assert_allclose(predict(n, R, g), g[n], atol=1e-7)

    def test_extension(self):
        raw = json.loads((HERE / "data/forward_sample/BTCUSDT.json").read_text())
        d = volumes(dataset())["BTC"]
        with self.assertRaises(ValueError):
            extend(d, raw[1:], FIRST + 12 * HOUR)
        g = pd.read_csv(R / "forward_sample.csv")
        self.assertTrue((g.decision == "CASH").all())
        self.assertTrue(
            (
                pd.to_datetime(g.available_utc)
                > pd.Timestamp(FIRST, unit="ms", tz="UTC")
            ).all()
        )

    def test_endpoints(self):
        with TestClient(app) as c:
            self.assertIn("Research desk", c.get("/v1").text)
            r = c.get("/api/v1").json()
            self.assertFalse(r["trace"][-1]["order_routing"])
            self.assertEqual(len(r["comparisons"]), 48)
            self.assertEqual(c.post("/api/v1").status_code, 405)
