"""Recreate the frozen sample from seven-column Binance pages, or verify it offline."""

from pathlib import Path
from hashlib import sha256
import json
import numpy as np
import pandas as pd
from tradeos.engine import validate

HERE = Path(__file__).resolve().parent
HOUR = 3_600_000
N = 1095 * 24
SPLIT = N - 365 * 24
START = int(pd.Timestamp("2026-12-29", tz="UTC").timestamp() * 1000) - N * HOUR
ASSETS = ("BTC", "ETH", "SOL", "XRP", "ADA", "LINK")
COLUMNS = "timestamp open high low close volume close_time".split()


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(d):
    validate(d)
    if list(d.columns) != COLUMNS or not np.array_equal(
        d.timestamp, START + np.arange(N) * HOUR
    ):
        raise ValueError("Incomplete hourly sample")
    if not (d.close_time == d.timestamp + HOUR - 1).all():
        raise ValueError("Misaligned close")


def overlap(d, asset):
    old = pd.read_csv(HERE.parent / f"candles/csv/{asset}USDT_1h.csv")
    if len(old) != N - SPLIT or not np.array_equal(
        old.timestamp, d.timestamp.iloc[SPLIT:]
    ):
        raise ValueError("Overlap timestamps")
    prices = COLUMNS[1:6]
    mismatches = (
        ~np.isclose(old[prices], d[prices].iloc[SPLIT:], rtol=0, atol=1e-7)
    ).any(axis=1)
    if mismatches.any():
        raise ValueError(f"{asset} inconsistent overlap {mismatches.sum()}")
    return len(old)


def dataset(pages=None):
    folder = HERE / "data"
    manifest = folder / "manifest.json"
    info = {} if pages else json.loads(manifest.read_text())
    frames = {}
    for asset in ASSETS:
        path = folder / f"{asset}USDT.parquet"
        if pages:
            d = pd.concat(
                [
                    pd.read_csv(Path(pages) / f"{asset}USDT{i}.csv", names=COLUMNS)
                    for i in range(0, N, 1000)
                ],
                ignore_index=True,
            )
        else:
            if digest(path) != info[asset]["sha256"]:
                raise ValueError("File changed " + asset)
            d = pd.read_parquet(path)
        check(d)
        matches = overlap(d, asset) if asset in ASSETS[:2] else 0
        frames[asset] = d
        if pages:
            d.to_parquet(path, index=False, compression="zstd")
            info[asset] = dict(
                sha256=digest(path),
                rows=len(d),
                matched_prior=matches,
                start_ms=START,
                last_close_ms=int(d.close_time.iloc[-1]),
            )
    if pages:
        manifest.write_text(json.dumps(info, indent=2) + "\n")
    return frames


if __name__ == "__main__":
    import sys

    print({a: len(d) for a, d in dataset(*sys.argv[1:]).items()})


def volumes(frames, pages=None):
    folder = HERE / "data"
    path = folder / "flow.parquet"
    receipt = folder / "flow.sha256"
    cols = "timestamp volume quote trades buy buy_quote".split()
    if pages:
        data = pd.concat(
            [
                pd.read_csv(Path(pages) / f"{a}USDT{i}.csv", names=cols).assign(asset=a)
                for a in ASSETS
                for i in range(0, N, 1000)
            ],
            ignore_index=True,
        )
    else:
        if digest(path) != receipt.read_text().strip():
            raise ValueError("Volume file changed")
        data = pd.read_parquet(path)
    for a, d in frames.items():
        f = data.loc[data.asset == a, cols].reset_index(drop=True)
        if not (
            np.array_equal(f.timestamp, d.timestamp)
            and np.array_equal(f.volume, d.volume)
            and np.isfinite(f).all().all()
            and (f >= 0).all().all()
            and (f.buy <= f.volume).all()
            and (f.buy_quote <= f.quote).all()
            and (f.trades % 1 == 0).all()
        ):
            raise ValueError("Trade volume mismatch " + a)
        frames[a] = d.join(f.iloc[:, 2:]).assign(
            sell=f.volume - f.buy, delta=2 * f.buy - f.volume
        )
    if pages:
        data.to_parquet(path, index=False, compression="zstd")
        receipt.write_text(digest(path) + "\n")
    return frames
