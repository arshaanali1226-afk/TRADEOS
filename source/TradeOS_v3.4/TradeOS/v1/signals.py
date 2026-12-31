"""Causal inputs and isolated, fully settled hypothetical trades for supervised learning."""

import pandas as pd
import numpy as np
from tradeos.engine import features
from .datafeed import SPLIT, ASSETS

RULES = ("EWMAC", "BB-MACD", "Donchian", "EMA")
INPUTS = [
    "r1",
    "r6",
    "r24",
    "r72",
    "r168",
    "r360",
    "r720",
    "four_hour",
    "daily",
    "atr_pct",
    "rv",
    "buy_share",
    "delta6",
    "trade_activity",
    "stdev",
    "osc",
    "band",
    "hist",
    "rsi",
    *RULES,
]


def make(d):
    c = d.close
    f = features(d)

    def ema(span):
        return c.ewm(span=span, adjust=False).mean()

    x = pd.DataFrame(index=c.index)
    for period in (1, 6, 24, 72, 168, 360, 720):
        x[f"r{period}"] = c.pct_change(period)
    idx = pd.to_datetime(d.close_time + 1, unit="ms", utc=True)
    closed = pd.Series(c.to_numpy(), index=idx)
    for duration, key in [("4h", "four_hour"), ("1D", "daily")]:
        x[key] = (
            closed.resample(duration, label="right", closed="right")
            .last()
            .pct_change()
            .reindex(idx, method="ffill")
            .to_numpy()
        )
    x["atr"] = f.atr
    x["atr_pct"] = f.atr / c
    x["rv"] = f.relative_volume
    x["buy_share"] = d.buy / d.volume
    x["delta6"] = d.delta.rolling(6).sum() / d.volume.rolling(6).sum()
    x["trade_activity"] = d.trades / d.trades.rolling(24).mean()
    x["stdev"] = x.r1.rolling(24).std()
    x["osc"] = (ema(16) - ema(64)) / c.diff().ewm(span=32, adjust=False).std()
    x["band"] = (c - f.bb_lower) / (f.bb_upper - f.bb_lower)
    x["hist"] = (f.macd - f.macd_signal) / c
    x["rsi"] = f.rsi
    signals = [
        x.osc > 1,
        (x.band < 0.20) & (x["hist"] > 0) & (f.macd < 0),
        c > f.donchian_high,
        ema(8) > ema(40),
    ]
    for name, s in zip(RULES, signals):
        x[name] = s & ~s.shift(fill_value=False)
    return x.replace([np.inf, -np.inf], np.nan)


def events(a, d, *, label=True):
    x = make(d)
    op = d.open.to_numpy()
    cl = d.close.to_numpy()
    groups = []
    for rule in RULES:
        g = x.loc[x[rule] & (x.atr > 0)].dropna().copy()
        g = g.loc[(g.index >= 720) & (g.index < len(d) - int(label))]
        for name in RULES:
            g[name] = int(name == rule)
        g["asset"] = a
        g["rule"] = rule
        g["i"] = g.index
        if not label:
            groups.append(g)
            continue
        stops = []
        for i, atr in zip(g.index, g.atr):
            t = i + 1
            entry = op[t] * 1.0005
            u = next(
                (
                    k + 1
                    for k in range(t, min(t + 24, len(d)))
                    if cl[k] <= entry - 2 * atr
                ),
                t + 24,
            )
            net = (
                op[u] * 0.9995 * 0.9985 / (entry * 1.0015) - 1 if u < len(d) else np.nan
            )
            stops.append((u, net))
        g["exit_i"] = [u for u, _ in stops]
        g["net"] = [p for _, p in stops]
        groups.append(g)
    return pd.concat(groups, ignore_index=True)


def training_set(x):
    return x[x.asset.isin(ASSETS[:4]) & (x.exit_i < SPLIT - 24)].copy()
