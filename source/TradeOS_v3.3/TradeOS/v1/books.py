"""Read-only liquidity diagnostics. Snapshot prices never enter the training or replay path."""

import json
from pathlib import Path
import time
import numpy as np
import pandas as pd
from .datafeed import ASSETS, HERE


def sweep(levels, quote):
    """VWAP for a fixed quote value, walking displayed size only."""
    left = quote
    base = 0
    for px, qty in levels:
        used = min(px * qty, left)
        base += used / px
        left -= used
        if left <= 1e-9:
            return quote / base
    return None


def summarize(book):
    b, a = [np.array(book[k], dtype=float) for k in ("bids", "asks")]
    if (
        book["received_ms"] < book["requested_ms"]
        or book["symbol"] not in [s + "USDT" for s in ASSETS]
        or any(
            len(m) == 0
            or m.ndim != 2
            or m.shape[1] != 2
            or not np.isfinite(m).all()
            or (m <= 0).any()
            for m in (b, a)
        )
        or (np.diff(b[:, 0]) >= 0).any()
        or (np.diff(a[:, 0]) <= 0).any()
        or b[0, 0] >= a[0, 0]
    ):
        raise ValueError("Invalid depth")
    mid = (b[0, 0] + a[0, 0]) / 2
    rec = {
        k: book[k] for k in ("symbol", "requested_ms", "received_ms", "lastUpdateId")
    }
    rec.update(bid=b[0, 0], ask=a[0, 0], spread_bp=(a[0, 0] - b[0, 0]) / mid * 10000)
    for k in (5, 20, 100):
        bid, ask = [(m[:k, 0] * m[:k, 1]).sum() for m in (b, a)]
        rec[f"bid_{k}"] = bid
        rec[f"ask_{k}"] = ask
        rec[f"imbalance_{k}"] = (bid - ask) / (bid + ask)
    for side, m in [("bid", b), ("ask", a)]:
        rec[side + "_wall"] = m[(m[:, 0] * m[:, 1]).argmax(), 0]
        for q in (100, 2000, 10000):
            px = sweep(m, q)
            rec[f"{side}_vwap_{q}"] = px
    return rec


def snapshots(folder=HERE / "data/books"):
    rows = []
    for f in sorted(Path(folder).glob("*.json")):
        b = json.loads(f.read_text())
        if any(len(b[k]) != 100 for k in ("bids", "asks")):
            raise ValueError("Incomplete depth")
        rows.append(summarize(b))
    df = pd.DataFrame(rows).sort_values(["symbol", "received_ms"])
    df["repeat"] = df.duplicated(["symbol", "lastUpdateId"])
    return df


def record(folder):
    """Take one round of public REST observations on a network-enabled host."""
    import httpx

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with httpx.Client(base_url="https://api.binance.com", timeout=12) as client:
        for a in ASSETS:
            symbol = a + "USDT"
            start = time.time_ns() // 1000000
            r = client.get("/api/v3/depth", params=dict(symbol=symbol, limit=100))
            r.raise_for_status()
            end = time.time_ns() // 1000000
            book = dict(**r.json(), symbol=symbol, requested_ms=start, received_ms=end)
            summarize(book)
            if min(len(book[k]) for k in ("asks", "bids")) != 100:
                raise ValueError("Short depth")
            with (folder / f"{symbol}_{end}.json").open("x") as f:
                json.dump(book, f)


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--capture", action="store_true")
    p.add_argument(
        "--rounds", type=int, default=1, choices=range(1, 121), metavar="1..120"
    )
    args = p.parse_args()
    folder = Path("forward/books") if args.capture else HERE / "data/books"
    if args.capture:
        for i in range(args.rounds):
            if i:
                time.sleep(30)
            record(folder)
        snapshots(folder).to_csv(folder / "metrics.csv", index=False)
    print(
        snapshots(folder)
        .groupby("symbol")
        .last()[["spread_bp", "bid_20", "ask_20", "imbalance_20"]]
    )
