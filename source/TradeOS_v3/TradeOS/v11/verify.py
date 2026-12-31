from .data import ROOT, COLS, RESERVE, dataset
from pathlib import Path
import numpy as np
import pandas as pd


def crosscheck(folder=None):
    path = ROOT / "daily.parquet"
    if folder:
        pd.concat(
            [
                pd.read_csv(p, names=COLS).assign(asset=a)
                for a in RESERVE
                for p in sorted(Path(folder).glob(a + "_*.csv"))
            ],
            ignore_index=True,
        ).to_parquet(path, index=False, compression="zstd")
    daily = pd.read_parquet(path)
    data = dataset(True)
    agg = {
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum",
        "buy": "sum",
        "trades": "sum",
        "quote": "sum",
    }
    errors = []
    for col, how in agg.items():
        d = data[col]
        new = d.groupby(d.index // 86400000 * 86400000).agg(how)
        old = daily.pivot(index="timestamp", columns="asset", values=col)[RESERVE]
        if not new.index.equals(old.index):
            raise ValueError("Grid mismatch")
        bad = ~np.isclose(old, new, rtol=1e-10, atol=1e-7)
        for i, j in zip(*np.where(bad)):
            errors.append(
                dict(
                    field=col,
                    asset=RESERVE[j],
                    time=int(new.index[i]),
                    reported=old.iat[i, j],
                    rolled=new.iat[i, j],
                )
            )
    if errors:
        print(len(errors), errors[:3])
        raise ValueError("Daily check")
    return len(daily)


if __name__ == "__main__":
    import sys

    print(crosscheck(*sys.argv[1:]))
