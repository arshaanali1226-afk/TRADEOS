"""Reconcile actual aggregate prints with exchange 5m candles, then group by exact trade price."""

import json
import numpy as np
import pandas as pd
from .datafeed import ASSETS, HERE, START, N, HOUR


def profiles():
    tables = []
    totals = []
    for asset in ASSETS:
        symbol = asset + "USDT"
        folder = HERE / "data/tape"
        d = pd.read_csv(folder / (symbol + ".csv"))
        k = json.loads((folder / (symbol + ".json")).read_text())
        if not (
            k[0] == START + N * HOUR - 300000
            and k[6] == k[0] + 299999
            and d.ms.between(k[0], k[6]).all()
            and (d.id.diff().dropna() == 1).all()
            and d.ms.is_monotonic_increasing
            and d.buyer_maker.isin([0, 1]).all()
            and (d["last"] >= d["first"]).all()
            and (d.quantity > 0).all()
            and (d.price > 0).all()
        ):
            raise ValueError("Tape integrity " + symbol)
        d["buy"] = d.quantity.where(d.buyer_maker == 0, 0.0)
        d["sell"] = d.quantity - d.buy
        d["delta"] = d.buy - d.sell
        d["fills"] = d["last"] - d["first"] + 1
        np.testing.assert_allclose(
            [
                d.price.iloc[0],
                d.price.max(),
                d.price.min(),
                d.price.iloc[-1],
                d.quantity.sum(),
                (d.price * d.quantity).sum(),
                d.fills.sum(),
                d.buy.sum(),
                (d.price * d.buy).sum(),
            ],
            [float(k[j]) for j in (1, 2, 3, 4, 5, 7, 8, 9, 10)],
            atol=1e-6,
            rtol=1e-10,
            err_msg=symbol,
        )
        p = d.groupby("price")[["quantity", "buy", "sell", "delta", "fills"]].sum()
        tables.append(p.assign(symbol=symbol))
        totals.append(
            dict(
                symbol=symbol,
                aggregates=len(d),
                fills=int(d.fills.sum()),
                poc=p.quantity.idxmax(),
                buy=d.buy.sum(),
                sell=d.sell.sum(),
                delta=d.delta.sum(),
                prices=len(p),
            )
        )
    return pd.concat(tables), pd.DataFrame(totals)
