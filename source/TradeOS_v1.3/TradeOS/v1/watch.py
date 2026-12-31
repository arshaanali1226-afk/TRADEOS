"""Score additional closed hourly candles without fitting, labelling or submitting orders."""

import json
from pathlib import Path
import numpy as np
import pandas as pd
from tradeos.engine import validate
from .datafeed import COLUMNS, HERE, HOUR, N, START, dataset, volumes
from .signals import events
from .models import predict

FIRST = START + N * HOUR


def extend(d, raw, until):
    cols = COLUMNS + ["quote", "trades", "buy", "buy_quote"]
    x = pd.DataFrame([r[:11] for r in raw], columns=cols).apply(pd.to_numeric)
    if (
        until <= FIRST
        or until % HOUR
        or not np.array_equal(x.timestamp, np.arange(FIRST, until, HOUR))
        or not x.close_time.eq(x.timestamp + HOUR - 1).all()
        or not np.isfinite(x).all().all()
        or (x < 0).any().any()
        or (x.buy > x.volume).any()
        or (x.buy_quote > x.quote).any()
        or (x.trades % 1 != 0).any()
    ):
        raise ValueError("Incomplete or invalid extension")
    extended = pd.concat(
        [d, x.assign(sell=x.volume - x.buy, delta=2 * x.buy - x.volume)],
        ignore_index=True,
    )
    validate(extended)
    return extended


def score(source, until, models):
    frames = volumes(dataset())
    items = []
    for a, d in frames.items():
        m = extend(d, source(a + "USDT"), until)
        x = events(a, m, label=False)
        items.append(x[x.i >= N])
    g = pd.concat(items, ignore_index=True)
    for name in ["LightGBM", "XGBoost"]:
        g[name] = predict(name, models, g) if len(g) else np.nan
    g["Mean"] = (g.LightGBM + g.XGBoost) / 2
    g["clears_score"] = g.Mean >= 0.6
    g["decision"] = "CASH"
    g["available_utc"] = pd.to_datetime(START + (g.i + 1) * HOUR, unit="ms", utc=True)
    return g[
        [
            "available_utc",
            "asset",
            "rule",
            "LightGBM",
            "XGBoost",
            "Mean",
            "clears_score",
            "decision",
        ]
    ].sort_values("available_utc")


def frozen_sample(models):
    return score(
        lambda symbol: json.loads(
            (HERE / "data/forward_sample" / f"{symbol}.json").read_text()
        ),
        FIRST + 12 * HOUR,
        models,
    )


def refresh():
    import httpx, time

    until = (time.time_ns() // 1000000 - 5000) // HOUR * HOUR
    with httpx.Client(base_url="https://api.binance.com", timeout=15) as client:

        def read(symbol):
            records = []
            for t in range(FIRST, until, 1000 * HOUR):
                r = client.get(
                    "/api/v3/klines",
                    params=dict(
                        symbol=symbol,
                        interval="1h",
                        limit=1000,
                        startTime=t,
                        endTime=until - 1,
                    ),
                )
                r.raise_for_status()
                records.extend(r.json())
            return records

        g = score(read, until, HERE / "results")
    folder = Path("forward")
    folder.mkdir(exist_ok=True)
    g.to_csv(folder / f"shadow_{until}.csv", index=False)
    return g


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--refresh", action="store_true")
    print(
        (refresh() if p.parse_args().refresh else frozen_sample(HERE / "results"))
        .tail(20)
        .to_string(index=False)
    )
