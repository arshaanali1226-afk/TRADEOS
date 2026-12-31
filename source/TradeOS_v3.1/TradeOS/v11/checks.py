"""Evaluate the frozen candidate. Data and outcomes stay separate."""

import json
import numpy as np
import pandas as pd
from .data import ROOT, STEP, ms, dataset
from .candidates import candidates
from .swing import combine, trailing, replay
from .verify import crosscheck
from v1.broker import review

OUT = ROOT / "results"
START = "2024-01-01"
END = "2026-12-29"


def confidence(g):
    """Resample all trades starting in a calendar week as one block."""
    week = (g.entry_ms - ms(START)) // (7 * 86400000)
    b = g.assign(win=g.pnl > 0, n=1).groupby(week)[["win", "n", "pnl"]].sum()
    count = (ms(END) - ms(START) + 604799999) // 604800000
    t = b.reindex(range(count), fill_value=0).to_numpy()
    rng = np.random.default_rng(17)
    trials = t[rng.integers(0, count, size=(10000, count))].sum(axis=1)
    rate = trials[:, 0] / trials[:, 1]
    by_day = g.groupby(g.entry_ms // 86400000).pnl.sum()
    return dict(
        weeks=len(b),
        days=len(by_day),
        win_ci=np.quantile(rate, [0.025, 0.975]).tolist(),
        pnl_ci=np.quantile(trials[:, 2], [0.025, 0.975]).tolist(),
        ex_best_week=g.pnl.sum() - b.pnl.max(),
        ex_best5_weeks=g.pnl.sum() - b.pnl.nlargest(5).sum(),
        best_week=b.pnl.max(),
        ex_best5_dates=g.pnl.sum() - by_day.nlargest(5).sum(),
        worst_week=b.pnl.min(),
    )


def reconcile(x, g, curve):
    """Rebuild every account mark independently and stress all positions at each bar low."""
    mark = x["close"].loc[ms(START) : ms(END) - 1]
    low = x["low"].loc[mark.index]
    adj = np.zeros(len(mark))
    qty = pd.DataFrame(0.0, index=mark.index, columns=mark.columns)
    for t in g.itertuples():
        i, j = mark.index.searchsorted([t.entry_ms, t.exit_ms])
        if t.reason == "terminal":
            j = len(mark)
        if t.entry_ms <= t.signal_ms or t.exit_ms < t.entry_ms:
            raise AssertionError("Timestamp")
        col = mark.columns.get_loc(t.asset)
        if qty.iloc[i:j, col].any():
            raise AssertionError("Overlapping position")
        qty.iloc[i:j, col] = t.units
        adj[i] -= t.paid
        if j < len(mark):
            adj[j] += t.units * t.exit * (1 - 0.0015)
    cash = 10000 + adj.cumsum()
    value = cash + (mark * qty).sum(axis=1).to_numpy()
    worst = cash + (low * qty).sum(axis=1).to_numpy()
    if (cash < 0).any() or (qty.gt(0).sum(axis=1) > 10).any():
        raise AssertionError("Risk")
    np.testing.assert_allclose(value[:-1], curve[:-1], atol=1e-6, rtol=0)
    if (
        abs(
            value[-1]
            - (qty.iloc[-1] * mark.iloc[-1]).sum() * (1 - 0.9995 * 0.9985)
            - curve[-1]
        )
        > 1e-6
    ):
        raise AssertionError("Terminal settlement")
    low_dd = 1 - worst / np.maximum.accumulate(np.r_[10000, curve])[:-1]
    return float(low_dd.max()), str(
        pd.Timestamp(mark.index[low_dd.argmax()], unit="ms", tz="UTC")
    )


def main():
    checks = crosscheck()
    x = dataset(True)
    f = trailing(x)
    rules = candidates()["mixed"]
    m = combine(x, f, rules)
    rows = []
    ledgers = []
    idx = x["close"].loc[ms(START) : ms(END) - 1].index
    marks = pd.DataFrame(index=pd.to_datetime(idx + STEP - 1, unit="ms", utc=True))
    marks.index.name = "close_utc"
    for name, mult, delay in [
        ("normal", 1, 0),
        ("double", 2, 0),
        ("delayed", 1, 1),
        ("both", 2, 1),
    ]:
        r, l, e, w = replay(x, rules, m, START, END, mult, delay)
        rows.append(dict(scenario=name, wins=int(sum(t["pnl"] > 0 for t in l)), **r))
        marks[name] = e
        g = pd.DataFrame(l)
        ledgers.append(g.assign(scenario=name))
        if name == "normal":
            stats = confidence(g)
            stats["low_dd"], stats["low_dd_at"] = reconcile(x, g, e)
            stats["matched_daily"] = checks
            stats["assets"] = g.asset.nunique()
            stats["positive_assets"] = int((g.groupby("asset").pnl.sum() > 0).sum())
            stats["best_asset_removed"] = float(
                g.pnl.sum() - g.groupby("asset").pnl.sum().max()
            )
            stats["peak_allocation"] = float(w.max())
            stats["distinct_timestamps"] = int(g.entry_ms.nunique())
            stats["annualized"] = float((e[-1] / 10000) ** (365 / (len(e) / 6)) - 1)
            # Frictionless constant-weight exposure comparison, reset to target every 4h.
            changes = x["close"].pct_change().loc[idx].mean(axis=1).to_numpy()
            marks["equal_weight"] = 10000 * np.cumprod(1 + w.mean() * changes)
            marks["cash"] = 10000.0
            marks["allocation"] = w
            stats["matched_return"] = float(marks.equal_weight.iloc[-1] / 10000 - 1)
            for key in ["setup", "asset"]:
                g.assign(win=g.pnl > 0).groupby(key).agg(
                    trades=("pnl", "size"), wins=("win", "sum"), net=("pnl", "sum")
                ).to_csv(OUT / (key + ".csv"))
            g.assign(
                entry_day=pd.to_datetime(g.entry_ms, unit="ms", utc=True).dt.date
            ).groupby("entry_day").pnl.sum().to_csv(OUT / "entry_days.csv")
    alltrades = pd.concat(ledgers, ignore_index=True)
    for col in ["signal", "entry", "exit"]:
        alltrades[col + "_utc"] = pd.to_datetime(
            alltrades[col + "_ms"], unit="ms", utc=True
        )
    alltrades.to_csv(OUT / "portfolio_ledger.csv", index=False)
    marks.to_csv(OUT / "equity.csv")
    years = (
        marks[["normal", "double", "delayed", "both", "equal_weight"]]
        .groupby(marks.index.year)
        .tail(1)
    )
    (years / years.shift(fill_value=10000.0) - 1).to_csv(OUT / "years.csv")
    for k in range(1, 4):
        side = rules[k - 1]
        r, _, _, _ = replay(x, (side,), combine(x, f, (side,)), START, END)
        pd.DataFrame([r]).to_csv(OUT / ("control_" + side.family + ".csv"), index=False)
    base = rows[0]
    stats["screen"] = review(
        base["n"], base["win"], base["pf"], base["mean"], base["dd"], rows[1]["pnl"]
    )
    stats["position_fraction"] = 0.015
    stats["live"] = False
    stats["decisions"] = "Paper only"
    stats["standard"] = base
    stats["tests"] = rows
    pd.DataFrame(rows).to_csv(OUT / "stress.csv", index=False)
    (OUT / "findings.json").write_text(json.dumps(stats, indent=2, allow_nan=False))
    print(str(stats).split("'standard'")[0])


if __name__ == "__main__":
    main()
