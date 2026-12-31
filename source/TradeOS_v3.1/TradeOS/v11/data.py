from pathlib import Path
from hashlib import sha256
import pandas as pd
import numpy as np
from tradeos.engine import validate
# Grid validation is small and avoids importing optional research dependencies.
def validate_grid(t, step):
    if len(t) < 2 or not np.all(np.diff(t) == step) or t[0] % step:
        raise ValueError("Unexpected time grid")

ROOT = Path(__file__).resolve().parent
COLS = "timestamp open high low close volume quote trades buy".split()
CORE = "BTC ETH SOL XRP ADA LINK LTC BNB DOGE DOT BCH ETC ATOM XLM TRX VET FIL UNI AAVE NEAR".split()
RESERVE = "AVAX ALGO THETA CRV GRT ZEC DASH COMP SNX XTZ EGLD HBAR ICP INJ CHZ ZIL BAT 1INCH SUSHI QTUM".split()
STEP = 14400000


def ms(day):
    return int(pd.Timestamp(day, tz="UTC").timestamp() * 1000)


def check(f, first):
    validate(f)
    validate_grid(f.timestamp.to_numpy(), STEP)
    if f.timestamp.iloc[0] != ms(first) or f.timestamp.iloc[-1] + STEP != ms(
        "2026-12-29"
    ):
        raise ValueError("Coverage")
    if (
        not np.isfinite(f[COLS]).all().all()
        or (f[["quote", "trades", "buy"]] < 0).any().any()
        or (f.buy > f.volume).any()
        or (f.trades % 1 != 0).any()
    ):
        raise ValueError("Volume")


def dataset(reserve=False, folder=None):
    name = "reserve" if reserve else "core"
    first = "2023-09-01" if reserve else "2022-01-01"
    assets = RESERVE if reserve else CORE
    path = ROOT / (name + ".parquet")
    receipt = path.with_suffix(".sha256")
    if folder:
        data = []
        for symbol in assets:
            pages = sorted(
                Path(folder).glob(symbol + "_*.csv"),
                key=lambda f: int(f.stem.split("_")[1]),
            )
            d = pd.concat(
                [pd.read_csv(p, names=COLS) for p in pages], ignore_index=True
            )
            d = d[d.timestamp >= ms(first)].reset_index(drop=True)
            check(d, first)
            data.append(d.assign(asset=symbol))
        pd.concat(data, ignore_index=True).to_parquet(
            path, index=False, compression="zstd"
        )
        receipt.write_text(sha256(path.read_bytes()).hexdigest() + "\n")
    if sha256(path.read_bytes()).hexdigest() != receipt.read_text().strip():
        raise ValueError("File integrity")
    df = pd.read_parquet(path)
    for a, d in df.groupby("asset"):
        check(d, first)
    return {
        k: df.pivot(index="timestamp", columns="asset", values=k)[assets]
        for k in COLS[1:]
    }


if __name__ == "__main__":
    import sys

    print(dataset(sys.argv[1] == "reserve", sys.argv[2])["close"].shape)
