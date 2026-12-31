import unittest
import pandas as pd
import numpy as np
from v11.data import dataset, ROOT, STEP, ms
from v11.candidates import candidates
from v11.swing import combine, trailing, replay, Spec
from v11.paper import sample, forward
from v11.checks import START, END
from v11.verify import crosscheck


class Transfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x = dataset(True)
        cls.rules = candidates()["mixed"]
        cls.m = combine(cls.x, trailing(cls.x), cls.rules)

    def test_no_future(self):
        for i in (880, 2493, 4707):
            x = {k: v.iloc[:i] for k, v in self.x.items()}
            np.testing.assert_array_equal(
                self.m[:i], combine(x, trailing(x), self.rules)
            )

    def test_shared_account(self):
        out = pd.read_csv(ROOT / "results/stress.csv")
        for index, (cost, delay) in enumerate([(1, 0), (2, 0), (1, 1), (2, 1)]):
            r, g, e, w = replay(self.x, self.rules, self.m, START, END, cost, delay)
            self.assertAlmostEqual(e[-1], 10000 + out.pnl.iat[index])
            self.assertAlmostEqual(r["dd"], out.dd.iat[index])
            self.assertEqual(len(g), out.n.iat[index])
            self.assertTrue(
                all(t["entry_ms"] - t["signal_ms"] == 1 + delay * STEP for t in g)
            )
            self.assertAlmostEqual(sum(t["pnl"] for t in g), e[-1] - 10000)

    def test_independent_daily(self):
        self.assertEqual(crosscheck(), 24300)

    def test_forward_guard(self):
        s = forward(sample())
        self.assertFalse(s["routing"])
        self.assertEqual(s["mode"], "paper")

    def test_stop_and_limit(self):
        n = 30
        marks = pd.DataFrame(
            100.0, columns=list(range(12)), index=np.arange(n) * STEP + ms(START)
        )
        m = np.zeros((n, 12), int)
        m[1] = 1
        m[12] = 1
        close = marks.copy()
        close.iloc[3:] = 50.0
        r, g, e, w = replay(
            {"open": marks, "close": close}, Spec("test", 1, 18), m, START, END
        )
        self.assertTrue(r["halt"])
        self.assertEqual(len(g), 10)
        self.assertTrue(
            all(t["reason"] == "halt" and t["exit_ms"] == marks.index[4] for t in g)
        )

    def test_fixed_hold(self):
        d = pd.DataFrame(100.0, columns=["X"], index=np.arange(30) * STEP + ms(START))
        m = np.zeros((30, 1), int)
        m[1] = 1
        m[3] = 1
        r, g, e, w = replay({"open": d, "close": d}, Spec("test", 1, 18), m, START, END)
        self.assertEqual(len(g), 1)
        self.assertEqual(g[0]["exit_ms"], d.index[20])
        self.assertLess(e[-1], 10000)

    def test_legacy_trace(self):
        r = ROOT / "results"
        orders = pd.read_csv(r / "orders.csv")
        self.assertTrue(orders.order_id.is_unique)
        buys = orders[orders.quantity > 0]
        controlled = buys[buys.run.str.startswith(("once-", "entry-"))]
        self.assertFalse(controlled.duplicated(["run", "symbol", "episode"]).any())
        d = pd.read_parquet(r / "decisions.parquet")
        for c in ["hour_ms", "day_ms"]:
            self.assertTrue((d[c].isna() | (d[c] <= d.close_time)).all())
        self.assertTrue(set(buys.order_id) <= set(d.order_id.dropna()))
        self.assertNotIn("pnl", d.columns)
        self.assertEqual(len(pd.read_csv(r / "outcomes.csv")), len(buys))

    def test_result_endpoints(self):
        from fastapi.testclient import TestClient
        from tradeos.api import app

        with TestClient(app) as c:
            self.assertIn("Buying after sharp selloffs", c.get("/v1.1").text)
            self.assertFalse(c.get("/api/v1.1").json()["live"])
            self.assertEqual(c.post("/api/v1.1").status_code, 405)

    def test_intrabar_scope(self):
        import json

        micro = json.loads((ROOT / "results/intrabar.json").read_text())
        marks = pd.read_csv(ROOT / "results/stress.csv").iloc[0]
        self.assertEqual(micro["checked"], marks.n)
        self.assertGreaterEqual(micro["quarter_dd"], marks.dd)
        self.assertEqual(micro["bars"], len(pd.read_parquet(ROOT / "intrabar.parquet")))
