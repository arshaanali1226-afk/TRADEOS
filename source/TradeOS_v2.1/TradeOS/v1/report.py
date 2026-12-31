"""Self-contained local HTML. No third-party scripts, tracking, or network dependency."""

from pathlib import Path
import json
import pandas as pd
from .datafeed import HERE


def render(path, payload):
    def rows(df):
        return json.loads(df.to_json(orient="records", double_precision=10))

    books = []
    for f in sorted((HERE / "data/books").glob("*.json")):
        books.append(json.loads(f.read_text()))
    equity = pd.read_parquet(path / "equity.parquet")
    curves = {k: [10000] + list(v.iloc[23::24].round(2)) for k, v in equity.items()}
    trades = pd.read_csv(path / "trades.csv")
    view = dict(
        **payload,
        books=books,
        curves=curves,
        trades=rows(
            trades[
                [
                    "pair",
                    "rule",
                    "arm",
                    "cost",
                    "asset",
                    "entry",
                    "exit",
                    "reason",
                    "pnl",
                ]
            ]
        ),
    )
    for key in ("diagnostics", "depth", "tape", "volume_by_price"):
        view[key] = rows(pd.read_csv(path / (key + ".csv")))
    page = Path(__file__).with_name("report.html").read_text()
    data = json.dumps(view, allow_nan=False, separators=(",", ":")).replace(
        "<", r"\u003c"
    )
    (path / "TradeOS_v1_Report.html").write_text(page.replace("/*RESULTS*/null", data))
