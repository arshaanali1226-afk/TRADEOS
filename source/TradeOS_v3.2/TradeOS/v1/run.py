"""Offline coordinator. A failed check aborts publication. No order routing."""

import json
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from .datafeed import HERE, ASSETS, START, N, HOUR, SPLIT, dataset, volumes, digest
from .signals import events, training_set, RULES, INPUTS
from .models import fit
from .broker import replay, review
from .books import snapshots
from .profile import profiles
from .watch import frozen_sample
from .report import render

PAIRS = [ASSETS[i : i + 2] for i in (0, 2, 4)]
LEARNERS = ["LightGBM", "XGBoost"]
ARMS = ["Raw", *LEARNERS, "Mean"]


def utc(i):
    return pd.Timestamp(START + int(i) * HOUR, unit="ms", tz="UTC").isoformat()


def orders(test, pair, rule, arm):
    group = test[test.asset.isin(pair) & (test.rule == rule)]
    if arm != "Raw":
        group = group[group[arm] >= 0.60]
    book = {}
    for r in group.itertuples():
        book.setdefault(r.i - SPLIT, []).append((pair.index(r.asset), r.atr))
    return book


def simulation(frames, test, path):
    table = []
    ledger = []
    curves = {}
    for pair in PAIRS:
        op, cl = [
            np.column_stack([frames[a][col].to_numpy()[SPLIT:] for a in pair])
            for col in ("open", "close")
        ]
        for rule in RULES:
            for arm in ARMS:
                signals = orders(test, pair, rule, arm)
                for mult in (1, 2):
                    tag = dict(pair="/".join(pair), rule=rule, arm=arm, cost=mult)
                    fills, curve, halt = replay(op, cl, signals, mult)
                    for r in fills:
                        i = r["entry_i"] + SPLIT
                        j = r["exit_i"] + SPLIT
                        ledger.append(
                            dict(
                                **tag,
                                asset=pair[r["j"]],
                                signal_close_ms=START + i * HOUR - 1,
                                entry=utc(i),
                                exit=utc(j + int(r["reason"] == "terminal")),
                                **r,
                            )
                        )
                    curves["|".join(map(str, tag.values()))] = curve
                    pnl = np.array([r["pnl"] for r in fills])
                    gains = pnl[pnl > 0].sum()
                    losses = -pnl[pnl < 0].sum()
                    pf = gains / losses if losses else None
                    dd = (
                        1 - curve / np.maximum.accumulate(np.r_[10000, curve])[1:]
                    ).max()
                    info = dict(
                        **tag,
                        candidates=sum(map(len, signals.values())),
                        trades=len(pnl),
                        wins=int((pnl > 0).sum()),
                        win_rate=(pnl > 0).mean() if len(pnl) else None,
                        profit_factor=pf,
                        avg=pnl.mean() if len(pnl) else None,
                        net=curve[-1] - 10000,
                        drawdown=dd,
                        halted=halt,
                        fees=sum(r["entry_fee"] + r["exit_fee"] for r in fills),
                    )
                    table.append(info)
    out = pd.DataFrame(table)
    cash = pd.DataFrame(
        curves,
        index=pd.to_datetime(
            START + (np.arange(SPLIT, N) + 1) * HOUR - 1, unit="ms", utc=True
        ),
    )
    cash.index.name = "marked_at"
    cash.to_parquet(path / "equity.parquet")
    cash.groupby(cash.index.strftime("%Y-%m")).tail(1).to_csv(
        path / "monthly_marks.csv"
    )
    pd.DataFrame(ledger).to_csv(path / "trades.csv", index=False)
    out.to_csv(path / "all_runs.csv", index=False)
    return out


def critic(table):
    key = ["pair", "rule", "arm"]
    x = table[table.cost == 1].merge(
        table[table.cost == 2][key + ["net"]].rename(columns={"net": "stress"}),
        on=key,
        validate="1:1",
    )
    if len(x) != 48 or len(table) != 96:
        raise ValueError("Incomplete comparisons")
    x["pass"] = [
        review(r.trades, r.win_rate, r.profit_factor, r.avg, r.drawdown, r.stress)
        for r in x.itertuples()
    ]
    return x


def execute(path):
    trace = []

    def record(role, **metrics):
        trace.append(dict(role=role, **metrics))
        print(trace[-1], flush=True)

    frames = volumes(dataset())
    record(
        "Data QA",
        assets=len(frames),
        bars=sum(map(len, frames.values())),
        matched_old=2 * (N - SPLIT),
    )
    volume, totals = profiles()
    volume.to_csv(path / "volume_by_price.csv")
    totals.to_csv(path / "tape.csv", index=False)
    record(
        "Trade audit",
        aggregates=int(totals.aggregates.sum()),
        fills=int(totals.fills.sum()),
        matched=len(totals),
    )
    books = snapshots()
    if set(books.symbol) != {a + "USDT" for a in ASSETS}:
        raise ValueError("Snapshot coverage")
    books.to_csv(path / "depth.csv", index=False)
    record("Liquidity", snapshots=len(books), unique=int((~books.repeat).sum()))
    flow = []
    for a, d in frames.items():
        for name in ["volume", "buy", "sell", "delta", "quote", "trades"]:
            if not np.isfinite(d[name]).all():
                raise ValueError(name)
        day = (
            d.assign(date=pd.to_datetime(d.timestamp, unit="ms", utc=True).dt.date)
            .groupby("date")[["volume", "buy", "sell", "delta", "quote", "trades"]]
            .sum()
        )
        flow.append(day.assign(asset=a, cvd=day.delta.cumsum()))
    pd.concat(flow).to_csv(path / "daily_volume.csv")
    pool = pd.concat([events(a, d) for a, d in frames.items()], ignore_index=True)
    train = training_set(pool)
    test = pool[pool.i >= SPLIT].copy()
    if set(train.asset) != set(ASSETS[:4]) or train.exit_i.max() >= test.i.min() - 24:
        raise ValueError("Isolation violation")
    record(
        "Signals",
        training=len(train),
        test=len(test),
        last_train_exit=utc(train.exit_i.max()),
        first_test_signal_open=utc(test.i.min()),
    )
    train.to_parquet(path / "training.parquet", index=False)
    with ThreadPoolExecutor(max_workers=2) as workers:
        jobs = {
            n: workers.submit(fit, n, train, test[INPUTS].copy(), path)
            for n in LEARNERS
        }
        for n, job in jobs.items():
            test[n], importance = job.result()
            record(
                n,
                top_features=sorted(importance, key=importance.get, reverse=True)[:5],
                reload_checked=True,
            )
    test["Mean"] = test[LEARNERS].mean(axis=1)
    test.to_parquet(path / "scores.parquet", index=False)
    settled = test.dropna(subset=["net"])
    quality = []
    for pair in PAIRS:
        g = settled[settled.asset.isin(pair)]
        y = (g.net > 0).astype(int)
        for n in [*LEARNERS, "Mean"]:
            quality.append(
                dict(
                    pair="/".join(pair),
                    model=n,
                    episodes=len(g),
                    auc=roc_auc_score(y, g[n]),
                    brier=((g[n] - y) ** 2).mean(),
                    constant_brier=(((train.net > 0).mean() - y) ** 2).mean(),
                )
            )
    pd.DataFrame(quality).to_csv(path / "diagnostics.csv", index=False)
    extra = frozen_sample(path)
    extra.to_csv(path / "forward_sample.csv", index=False)
    record(
        "Shadow scoring",
        additional_bars=72,
        setups=len(extra),
        clearing_score=int(extra.clears_score.sum()),
        orders=0,
    )
    results = simulation(frames, test, path)
    record(
        "Replay",
        accounts=len(results),
        closed=int(results.trades.sum()),
        halted=int(results.halted.sum()),
    )
    summary = critic(results)
    summary.to_csv(path / "summary.csv", index=False)
    record(
        "Risk review",
        passed=int(summary["pass"].sum()),
        tested=len(summary),
        decision="CASH",
        order_routing=False,
    )
    payload = dict(
        start=utc(SPLIT),
        end_exclusive=utc(N),
        trace=trace,
        inputs=INPUTS,
        comparisons=json.loads(summary.to_json(orient="records", double_precision=12)),
    )
    (path / "run.json").write_text(json.dumps(payload, indent=2, allow_nan=False))
    render(path, payload)
    files = [
        *sorted(f for f in (HERE / "data").rglob("*") if f.is_file()),
        *sorted(path.iterdir()),
    ]
    hashes = {
        str(f.relative_to(HERE))
        if f.parent == HERE / "data" or HERE / "data" in f.parents
        else "results/" + f.name: digest(f)
        for f in files
    }
    (path / "checksums.json").write_text(json.dumps(hashes, indent=2))
    return payload


def main():
    dest = HERE / "results"
    dest.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=HERE) as tmp:
        folder = Path(tmp)
        execute(folder)
        for f in sorted(folder.iterdir()):
            f.replace(dest / f.name)


if __name__ == "__main__":
    main()
