"""Read-only forward paper account. Recompute from a fixed anchor, verify received history."""

from pathlib import Path
import json, time
import pandas as pd
import numpy as np
from .data import STEP, ROOT, COLS, RESERVE, dataset, ms
from .swing import replay, trailing, combine
from .candidates import candidates
from tradeos.engine import validate

FIRST = ms("2026-12-29")


def extension(until, fetch):
    if until <= FIRST or until % STEP:
        raise ValueError("Invalid UTC end")
    blocks = []
    for symbol in RESERVE:
        d = fetch(symbol)
        validate(d)
        if (
            not np.array_equal(d.timestamp, np.arange(FIRST, until, STEP))
            or not np.isfinite(d[COLS]).all().all()
            or (d[COLS] < 0).any().any()
            or (d.buy > d.volume).any()
            or (d.trades % 1 != 0).any()
        ):
            raise ValueError("Missing or invalid bars for " + symbol)
        blocks.append(d.assign(asset=symbol))
    return pd.concat(blocks).sort_values(["timestamp", "asset"]).reset_index(drop=True)


def forward(data):
    x = dataset(True)
    for k in x:
        x[k] = pd.concat(
            [x[k], data.pivot(index="timestamp", columns="asset", values=k)[RESERVE]]
        )
    rules = candidates()["mixed"]
    m = combine(x, trailing(x), rules)
    end = int(data.timestamp.max()) + STEP
    return replay(
        x, rules, m, "2026-12-29", str(pd.Timestamp(end, unit="ms")), paper=True
    )


def sample():
    return extension(
        FIRST + 3 * STEP,
        lambda a: pd.read_csv(ROOT / "shadow" / f"{a}_0.csv", names=COLS),
    )


def refresh():
    import httpx

    root = Path("forward/v11")
    root.mkdir(parents=True, exist_ok=True)
    path = root / "bars.parquet"
    until = (time.time_ns() // 1000000 - 10000) // STEP * STEP
    with httpx.Client(base_url="https://api.binance.com", timeout=20) as client:

        def fetch(symbol):
            rows = []
            for start in range(FIRST, until, STEP * 1000):
                r = client.get(
                    "/api/v3/klines",
                    params=dict(
                        symbol=symbol + "USDT",
                        interval="4h",
                        limit=1000,
                        startTime=start,
                        endTime=until - 1,
                    ),
                )
                r.raise_for_status()
                for row in r.json():
                    if row[6] != row[0] + STEP - 1:
                        raise ValueError("Close mismatch")
                    rows.append([row[i] for i in (0, 1, 2, 3, 4, 5, 7, 8, 9)])
            return pd.DataFrame(rows, columns=COLS).apply(pd.to_numeric)

        new = extension(until, fetch)
    if path.exists():
        old = pd.read_parquet(path)
        pd.testing.assert_frame_equal(
            old, new.iloc[: len(old)], check_dtype=False, check_exact=True
        )
    result = forward(new)
    tmp = path.with_suffix(".tmp")
    new.to_parquet(tmp, index=False)
    tmp.replace(path)
    tmp.write_text(json.dumps(result, allow_nan=False, indent=2))
    tmp.replace(root / "status.json")
    return result


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--refresh", action="store_true")
    print(
        json.dumps(
            refresh() if p.parse_args().refresh else forward(sample()),
            indent=2,
            allow_nan=False,
        )
    )
