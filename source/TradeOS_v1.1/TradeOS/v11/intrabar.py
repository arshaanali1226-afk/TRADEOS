"""Independent finer-grained audit of the fixed portfolio's fills, prices and risk."""

from pathlib import Path
import json
import numpy as np
import pandas as pd
from .checks import OUT, START, END
from .data import ROOT, dataset, ms, STEP

QUARTER = 900000


def prices(g, folder):
    path = ROOT / "intrabar.parquet"
    if folder:
        frames = []
        for i, t in enumerate(g.itertuples()):
            d = pd.read_csv(
                Path(folder) / f"{i}.csv",
                names="timestamp open high low close volume".split(),
            )
            frames.append(d.assign(asset=t.asset))
        data = pd.concat(frames, ignore_index=True).drop_duplicates()
        if data.duplicated(["asset", "timestamp"]).any():
            raise ValueError("Conflicting overlaps")
        data.sort_values(["asset", "timestamp"]).to_parquet(
            path, index=False, compression="zstd"
        )
    return pd.read_parquet(path)


def main(folder=None):
    g = (
        pd.read_csv(OUT / "portfolio_ledger.csv")
        .query("scenario=='normal'")
        .reset_index(drop=True)
    )
    data = prices(g, folder)
    x = dataset(True)
    t = np.arange(ms(START), ms(END), QUARTER)
    delta = np.zeros(len(t))
    gross = np.zeros(len(t))
    lows = np.zeros(len(t))
    impacts = []
    groups = {k: d.set_index("timestamp") for k, d in data.groupby("asset")}
    for i, r in enumerate(g.itertuples()):
        a, b = np.searchsorted(t, [r.entry_ms, r.exit_ms])
        trade = groups[r.asset].loc[t[a] : t[b + 1]]
        np.testing.assert_array_equal(trade.index, t[a : b + 2])
        compare = (
            trade.iloc[:-2]
            .groupby(trade.index[:-2] // STEP * STEP)
            .agg(dict(open="first", high="max", low="min", close="last", volume="sum"))
        )
        for k in compare.columns:
            np.testing.assert_allclose(
                compare[k], x[k].loc[compare.index, r.asset], rtol=1e-9, atol=1e-7
            )
        op = trade.open.to_numpy()
        np.testing.assert_allclose([op[0] * 1.0005, op[-2] * 0.9995], [r.entry, r.exit])
        delta[a] -= r.paid
        delta[b] += r.exit * r.units * 0.9985
        gross[a:b] += trade.close.iloc[:-2].to_numpy() * r.units
        lows[a:b] += trade.low.iloc[:-2].to_numpy() * r.units
        # Reprice the same intended stake with both entry and exit 15 minutes later.
        changed = r.paid * (op[-1] * 0.9995 * 0.9985 / (op[1] * 1.0005 * 1.0015) - 1)
        impacts.append(
            dict(
                id=i,
                asset=r.asset,
                net=r.pnl,
                shifted=changed,
                entry_share=r.units / trade.volume.iat[0],
                exit_share=r.units / trade.volume.iat[-2],
            )
        )
    cash = 10000 + np.cumsum(delta)
    equity = cash + gross
    np.testing.assert_allclose(
        equity[15::16], pd.read_csv(OUT / "equity.csv").normal, atol=1e-6, rtol=0
    )
    peak = np.maximum.accumulate(np.r_[10000, equity])
    dd = 1 - equity / peak[1:]
    low_dd = 1 - (cash + lows) / peak[:-1]
    a = pd.DataFrame(impacts)
    a.to_csv(OUT / "execution_check.csv", index=False)
    result = dict(
        bars=len(data),
        checked=len(g),
        quarter_dd=float(dd.max()),
        quarter_worst=str(
            pd.Timestamp(t[dd.argmax()] + QUARTER - 1, unit="ms", tz="UTC")
        ),
        low_stress=float(low_dd.max()),
        shifted_net=float(a.shifted.sum()),
        shifted_wins=int((a.shifted > 0).sum()),
        peak_print_share=float(a[["entry_share", "exit_share"]].max().max()),
    )
    (OUT / "intrabar.json").write_text(json.dumps(result, indent=2, allow_nan=False))
    print(result)


if __name__ == "__main__":
    import sys

    main(*sys.argv[1:])
