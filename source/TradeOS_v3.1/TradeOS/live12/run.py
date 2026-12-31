from pathlib import Path
import json
import numpy as np
import pandas as pd
from v11.data import dataset, RESERVE, STEP, COLS, ms
from v11.paper import forward, sample
from v12.batch import read_new, signals, replay, Rule, FAMILIES
from tradeos.engine import validate

ROOT = Path(__file__).resolve().parent
START = ms("2026-12-29")


def read_capture():
    out = []
    quotes = []
    ends = set()
    for file in sorted((ROOT / "capture").glob("*.json")):
        d = json.loads(file.read_text())
        a = d["asset"]
        end = d["end_ms"]
        ends.add(end)
        raw = d["bars"]
        if any(v[6] != v[0] + STEP - 1 or v[6] >= d["requested_asof_ms"] for v in raw):
            raise ValueError("Unclosed bar " + a)
        z = pd.DataFrame(
            [[r[i] for i in (0, 1, 2, 3, 4, 5, 7, 8, 9)] for r in raw], columns=COLS
        ).apply(pd.to_numeric)
        validate(z)
        if (
            not np.array_equal(z.timestamp, np.arange(START, end, STEP))
            or (z.buy > z.volume).any()
            or (z.buy < 0).any()
            or (z.quote < 0).any()
            or (z.trades < 0).any()
            or not np.isfinite(z[COLS]).all().all()
        ):
            raise ValueError("Malformed market " + a)
        z["asset"] = a
        out.append(z)
        b = d["book"]
        bid, ask, bq, aq = map(
            float, (b["bidPrice"], b["askPrice"], b["bidQty"], b["askQty"])
        )
        if b["symbol"] != a + "USDT" or not (0 < bid <= ask and min(bq, aq) >= 0):
            raise ValueError("Invalid quote")
        quotes.append(
            dict(
                asset=a,
                bid=bid,
                ask=ask,
                bid_qty=bq,
                ask_qty=aq,
                received_ms=d["received_ms"],
                spread_bps=(ask - bid) / ((ask + bid) / 2) * 10000,
                ask_value=ask * aq,
                bid_value=bid * bq,
                last_close=z.close.iloc[-1],
            )
        )
    if len(ends) != 1:
        raise ValueError("Different candle ends")
    return pd.concat(out, ignore_index=True), pd.DataFrame(quotes), ends.pop()


def extend(x, live):
    assets = x["close"].columns
    return {
        k: pd.concat(
            [v, live.pivot(index="timestamp", columns="asset", values=k)[assets]]
        )
        for k, v in x.items()
    }


def main():
    live, quotes, end = read_capture()
    sets = {"core": dataset(), "reserve": dataset(True), "new": read_new()}
    expected = set(a for x in sets.values() for a in x["close"].columns)
    if expected != set(live.asset):
        raise ValueError("Incomplete coverage")
    saved = sample()
    prior = live[
        live.asset.isin(RESERVE) & live.timestamp.isin(saved.timestamp.unique())
    ]
    old = saved.sort_values(["asset", "timestamp"]).reset_index(drop=True)
    cur = prior.sort_values(["asset", "timestamp"]).reset_index(drop=True)
    pd.testing.assert_frame_equal(
        old[COLS + ["asset"]],
        cur[COLS + ["asset"]],
        check_dtype=False,
        rtol=1e-12,
        atol=1e-8,
    )
    live.to_parquet(ROOT / "candles.parquet", index=False)
    quotes.to_csv(ROOT / "quotes.csv", index=False)
    # Prior v1.1 shadow account uses its frozen 10k-USDT research size.
    mixed = forward(live[live.asset.isin(RESERVE)].copy())
    universe = {
        name: extend(x, live[live.asset.isin(x["close"].columns)])
        for name, x in sets.items()
    }
    masks = {name: signals(x) for name, x in universe.items()}
    today = []
    rules = []
    for name, x in universe.items():
        for family, m in masks[name].items():
            times = x["close"].index
            for i, j in zip(*np.where(m[times >= START])):
                time = int(times[times >= START][i]) + STEP - 1
                today.append(
                    dict(
                        panel=name,
                        family=family,
                        asset=x["close"].columns[j],
                        signal_close_ms=time,
                    )
                )
        for family in FAMILIES:
            for stop in (0.01, 0.02, 0.03, 0.04, 0.06):
                for ratio in (5, 7, 9):
                    r = Rule(family, stop, ratio)
                    p = replay(
                        x,
                        masks[name][family],
                        r,
                        "2026-12-29",
                        str(pd.Timestamp(end, unit="ms")),
                        hold=42 if stop <= 0.03 else 126,
                        paper=True,
                    )
                    rules.append(dict(panel=name, **p))
    records = pd.DataFrame(
        today, columns=["panel", "family", "asset", "signal_close_ms"]
    )
    records.to_csv(ROOT / "signals.csv", index=False)
    table = []
    for r in rules:
        q = quotes.set_index("asset")
        live_equity = r["cash"] + sum(
            p["units"] * q.at[p["asset"], "bid"] for p in r["positions"]
        )
        table.append(
            dict(
                panel=r["panel"],
                rule=r["rule"],
                closed=len(r["closed"]),
                wins=sum(t["pnl"] > 0 for t in r["closed"]),
                open=len(r["positions"]),
                pending=len(r["pending_signals"]),
                equity_close=r["equity"],
                equity_live_bid=live_equity,
                realized=sum(t["pnl"] for t in r["closed"]),
            )
        )
    pd.DataFrame(table).to_csv(ROOT / "accounts.csv", index=False)
    summary = dict(
        mode="read-only",
        routing=False,
        assets=len(expected),
        closed_bars=len(live),
        first_ms=START,
        end_ms=end,
        quotes=len(quotes),
        min_quote_ms=int(quotes.received_ms.min()),
        max_quote_ms=int(quotes.received_ms.max()),
        prior_v11_bars_matched=len(old),
        v11=mixed,
        signal_events=today,
        accounts=rules,
        prospective_started_ms=int(quotes.received_ms.max()),
        prospective_orders=0,
        note="Retrospective intraday shadow from UTC midnight; entry only at completed next-bar open. Live bids are marks, not fills. No actual prospective trade placed. All variants are separate hypothetical accounts.",
    )
    (ROOT / "snapshot.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False, default=lambda o: o.item())
    )
    print(
        "coverage:",
        len(expected),
        len(live),
        "signals:",
        len(today),
        "accounts:",
        len(rules),
    )
    print(records.to_string(index=False))
    print(pd.DataFrame(table).groupby("panel")[["closed", "open", "pending"]].sum())
    print("v1.1:", mixed)
    print("quote spread bps:", quotes.spread_bps.describe().to_dict())


if __name__ == "__main__":
    main()
