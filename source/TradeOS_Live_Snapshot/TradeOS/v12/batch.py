"""TradeOS high-payoff research. No broker or live order access."""

from dataclasses import dataclass
from pathlib import Path
from hashlib import sha256
import json
import numpy as np
import pandas as pd
from v11.data import dataset, ms, STEP, COLS, check
from v11.swing import trailing

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
NEW = "MANA AXS CHR CELR ONE KAVA BAND STORJ IMX APT OP ARB LDO STX ENS GMT APE MASK".split()
CAPITAL = 107.0
FX = 10000 / CAPITAL
FAMILIES = ("breakout42", "breakout120", "compression", "pullback", "panic", "shock")


@dataclass(frozen=True)
class Rule:
    family: str
    stop: float
    ratio: int

    @property
    def key(self):
        return f"{self.family}_{self.stop:.2f}_{self.ratio}"


def read_new(folder=None):
    path = ROOT / "data/reserved.parquet"
    receipt = path.with_suffix(".sha256")
    if folder:
        good, bad = [], {}
        for sym in NEW:
            try:
                files = sorted(
                    Path(folder).glob(sym + "_*.csv"),
                    key=lambda p: int(p.stem.split("_")[1]),
                )
                d = pd.concat(
                    [pd.read_csv(p, names=COLS) for p in files], ignore_index=True
                )
                check(d, "2023-09-01")
                good.append(d.assign(asset=sym))
            except Exception as e:
                bad[sym] = str(e)
        if not good:
            raise RuntimeError("No complete reserved histories")
        pd.concat(good, ignore_index=True).to_parquet(
            path, index=False, compression="zstd"
        )
        receipt.write_text(sha256(path.read_bytes()).hexdigest() + "\n")
        (ROOT / "data/coverage.json").write_text(
            json.dumps(
                {"included": [a.asset.iloc[0] for a in good], "excluded": bad}, indent=2
            )
        )
    if sha256(path.read_bytes()).hexdigest() != receipt.read_text().strip():
        raise ValueError("Data integrity")
    d = pd.read_parquet(path)
    for a, g in d.groupby("asset"):
        check(g, "2023-09-01")
    assets = [a for a in NEW if a in set(d.asset)]
    return {
        k: d.pivot(index="timestamp", columns="asset", values=k)[assets]
        for k in COLS[1:]
    }


def signals(x):
    c = x["close"]
    f = trailing(x)
    h = x["high"]
    high120 = h.shift().rolling(120).max()
    noise = f["noise"].shift()
    prev_vol = f["vol"].shift()
    masks = {
        "breakout42": f["trend"] & (c > f["upper"]) & (f["rel"] >= 1.5),
        "breakout120": f["trend"] & (c > high120) & (f["rel"] >= 1.5),
        "compression": f["trend"]
        & (c > f["upper"])
        & (prev_vol < prev_vol.rolling(120).median() * 0.75)
        & (f["rel"] >= 1.5),
        "pullback": f["trend"]
        & (f["week"] > 0)
        & (f["r"].shift() < -2.5 * noise.shift())
        & (f["r"] > 0),
        "panic": (f["day"] < -0.16) & (f["rel"] >= 1.5) & (f["r"] < 0),
        "shock": (f["r"] < -4.5 * noise) & (f["rel"] >= 2),
    }
    return {
        k: (v & ~v.shift(fill_value=False) & f["liquid"]).to_numpy()
        for k, v in masks.items()
    }


def barrier(op, low, high, stop, target):
    if op <= stop:
        return op, "gap_stop"
    if op >= target:
        return target, "target"
    if low <= stop:
        return stop, "stop_both" if high >= target else "stop"
    if high >= target:
        return target, "target"
    return None, None


def replay(
    x,
    mask,
    rule,
    start,
    end,
    mult=1,
    capital=CAPITAL,
    fraction=0.06,
    floor=5.0,
    max_positions=3,
    delay=0,
    hold=42,
    paper=False,
):
    t = x["close"].index.to_numpy()
    a, b = np.searchsorted(t, [ms(start), ms(end)])
    op, hi, lo, cl = [x[k].to_numpy() for k in ("open", "high", "low", "close")]
    names = list(x["close"].columns)
    ix = np.flatnonzero(mask.any(axis=1))
    asks = {
        i + 1 + delay: np.flatnonzero(mask[i])
        for i in ix
        if a <= i and i + 1 + delay < b - int(not paper)
    }
    cash = peak = capital
    fee = 0.0015 * mult
    slip = 0.0005 * mult
    held = {}
    ledger = []
    curve = []
    halted = False
    lowdd = 0.0
    capacity = 0
    below_buy = 0
    pending = 0
    below_sell = 0
    exposure = []

    def sell(j, i, price, reason):
        nonlocal cash, below_sell
        k, q, paid, entry, sl, tp = held.pop(j)
        out = price * (1 - slip)
        gross = q * out
        net = gross * (1 - fee)
        cash += net
        below_sell += int(gross < floor - 1e-10)
        ledger.append(
            dict(
                asset=names[j],
                signal_ms=int(t[k - delay - 1] + STEP - 1),
                entry_ms=int(t[k]),
                exit_bar_ms=int(t[i]),
                entry=entry,
                exit=out,
                units=q,
                paid=paid,
                reason=reason,
                fees=(entry + out) * q * fee,
                pnl=net - paid,
                under_min=gross < floor - 1e-10,
            )
        )

    for i in range(a, b):
        # Resolve exits known at the open before buying.
        for j, p in list(held.items()):
            k, q, paid, entry, sl, tp = p
            if halted:
                sell(j, i, op[i, j], "halt")
            elif op[i, j] <= sl:
                sell(j, i, op[i, j], "gap_stop")
            elif op[i, j] >= tp:
                sell(j, i, tp, "target")
            elif i - k >= hold:
                sell(j, i, op[i, j], "time")
        if not halted and i in asks:
            nav = cash + sum(p[1] * op[i, j] for j, p in held.items())
            for j in asks[i]:
                if j in held:
                    pending += 1
                    continue
                if len(held) >= max_positions:
                    capacity += 1
                    continue
                cost = nav * fraction
                if cost < floor * 1.1 * (1 + fee) or cost > cash:
                    below_buy += 1
                    continue
                price = op[i, j] * (1 + slip)
                held[j] = (
                    i,
                    cost / (price * (1 + fee)),
                    cost,
                    price,
                    price * (1 - rule.stop),
                    price * (1 + rule.stop * rule.ratio),
                )
                cash -= cost
        worst = cash + sum(p[1] * lo[i, j] for j, p in held.items())
        lowdd = max(lowdd, 1 - worst / peak)
        for j, p in list(held.items()):
            price, why = barrier(op[i, j], lo[i, j], hi[i, j], p[4], p[5])
            if price is not None:
                sell(j, i, price, why)
        if i == b - 1 and not paper:
            for j in list(held):
                sell(j, i, cl[i, j], "terminal")
        gross = sum(p[1] * cl[i, j] for j, p in held.items())
        nav = cash + gross
        if cash < -1e-8 or len(held) > max_positions:
            raise AssertionError("Account constraints")
        curve.append(nav)
        exposure.append(gross / nav)
        peak = max(peak, nav)
        halted = halted or nav <= peak * 0.95
        if halted and not held:
            curve.extend([cash] * (b - i - 1))
            exposure.extend([0.0] * (b - i - 1))
            break
    p = np.array([r["pnl"] for r in ledger])
    wins = p[p > 0]
    losses = -p[p < 0]
    if paper:
        open_positions = [
            dict(
                asset=names[j],
                signal_ms=int(t[k - delay - 1] + STEP - 1),
                entry_ms=int(t[k]),
                entry=float(entry),
                units=float(q),
                paid=float(paid),
                stop=float(sl),
                target=float(tp),
                last_close=float(cl[b - 1, j]),
            )
            for j, (k, q, paid, entry, sl, tp) in held.items()
        ]
        nav = cash + sum(p["units"] * p["last_close"] for p in open_positions)
        if (
            abs(nav - curve[-1]) > 1e-7
            or abs(capital + p.sum() - sum(p["paid"] for p in open_positions) - cash)
            > 1e-7
        ):
            raise AssertionError("Paper reconciliation")
        return dict(
            mode="paper",
            routing=False,
            rule=rule.key,
            capital=float(capital),
            equity=float(nav),
            cash=float(cash),
            closed=ledger,
            positions=open_positions,
            pending_signals=[names[j] for j in np.flatnonzero(mask[b - 1])]
            if not halted
            else [],
            halted=bool(halted),
            last_closed_ms=int(t[b - 1] + STEP - 1),
            below_buy=below_buy,
        )
    if abs(capital + p.sum() - curve[-1]) > 1e-7 or held:
        raise AssertionError("Ledger reconciliation")
    streak = longest = 0
    for q in p:
        streak = streak + 1 if q <= 0 else 0
        longest = max(longest, streak)
    dd = (1 - np.array(curve) / np.maximum.accumulate(np.r_[capital, curve])[1:]).max()
    tax = 0.312 * wins.sum()
    stats = dict(
        rule=rule.key,
        family=rule.family,
        stop=rule.stop,
        target=rule.stop * rule.ratio,
        ratio=rule.ratio,
        cost=mult,
        delay=delay,
        hold=hold,
        trades=len(p),
        wins=len(wins),
        win_rate=len(wins) / len(p) if len(p) else 0.0,
        avg_win=wins.mean() if len(wins) else 0.0,
        avg_loss=losses.mean() if len(losses) else 0.0,
        payoff=wins.mean() / losses.mean() if len(wins) and len(losses) else 0.0,
        pf=wins.sum() / losses.sum() if len(losses) else 0.0,
        net=p.sum(),
        return_pct=100 * p.sum() / capital,
        tax_proxy_net=p.sum() - tax,
        dd=dd,
        low_stress_dd=lowdd,
        halted=bool(halted),
        longest_loss_streak=longest,
        gap_stops=sum(r["reason"] == "gap_stop" for r in ledger),
        collisions=sum(r["reason"] == "stop_both" for r in ledger),
        target_exits=sum(r["reason"] == "target" for r in ledger),
        time_exits=sum(r["reason"] == "time" for r in ledger),
        fees=sum(r["fees"] for r in ledger),
        below_buy=below_buy,
        below_sell=below_sell,
        capacity_rejected=capacity,
        already_held=pending,
        avg_exposure=np.mean(exposure),
        no_best5=p.sum() - np.sort(wins)[-5:].sum(),
        entry_dates=len(set(r["entry_ms"] // 86400000 for r in ledger)),
    )
    return stats, ledger, np.array(curve)


def develop():
    x = dataset()
    masks = signals(x)
    rows = []
    for family, m in masks.items():
        for stop in (0.01, 0.02, 0.03):
            for ratio in (5, 7, 9):
                r = Rule(family, stop, ratio)
                for mult in (1, 2):
                    info, _, _ = replay(x, m, r, "2022-04-01", "2025-01-01", mult)
                    rows.append(info)
    d = pd.DataFrame(rows)
    d.to_csv(OUT / "development.csv", index=False)
    primary = d[d.cost == 1].merge(
        d[d.cost == 2][["rule", "return_pct", "dd"]],
        on="rule",
        suffixes=("", "_double"),
    )
    primary["robust_pct"] = primary[["return_pct", "return_pct_double"]].min(axis=1)
    primary["eligible"] = (
        (primary.trades >= 150)
        & primary.win_rate.between(0.10, 0.35)
        & (primary.payoff >= 3)
        & (primary.dd <= 0.05)
        & (primary.dd_double <= 0.05)
        & (primary.robust_pct > 0)
    )
    primary = primary.sort_values(
        ["robust_pct", "trades", "rule"], ascending=[False, False, True]
    )
    primary.to_csv(OUT / "ranking.csv", index=False)
    eligible = primary[primary.eligible]
    fallback = primary[(primary.trades >= 100) & primary.win_rate.between(0.10, 0.35)]
    if fallback.empty:
        fallback = primary[primary.trades >= 100]
    if fallback.empty:
        fallback = primary
    chosen = (eligible if len(eligible) else fallback).iloc[0]
    choice = dict(
        rule=chosen.rule,
        family=chosen.family,
        stop=float(chosen.stop),
        ratio=int(chosen.ratio),
        qualified=bool(chosen.eligible),
    )
    (OUT / "selection.json").write_text(json.dumps(choice, indent=2))
    print(choice, flush=True)
    print(
        primary[
            [
                "rule",
                "trades",
                "win_rate",
                "payoff",
                "return_pct",
                "return_pct_double",
                "dd",
                "eligible",
            ]
        ]
        .head(12)
        .round(3)
        .to_string(index=False),
        flush=True,
    )


def evaluate():
    choice = json.loads((OUT / "selection.json").read_text())
    r = Rule(choice["family"], choice["stop"], choice["ratio"])
    rows = []
    ledger = []
    curves = []
    for name, x, start, end in [
        ("development", dataset(), "2022-04-01", "2025-01-01"),
        ("later_core", dataset(), "2025-01-01", "2026-12-29"),
        ("seen_reserve", dataset(True), "2024-01-01", "2026-12-29"),
        ("new_assets", read_new(), "2024-01-01", "2026-12-29"),
    ]:
        m = signals(x)[r.family]
        for mult, delay in ((1, 0), (2, 0), (1, 1), (2, 1)):
            st, ls, curve = replay(x, m, r, start, end, mult, delay=delay)
            rows.append(dict(panel=name, **st))
            ledger.extend(dict(panel=name, cost=mult, delay=delay, **z) for z in ls)
            times = x["close"].loc[ms(start) : ms(end) - 1].index
            curves.extend(
                dict(
                    panel=name,
                    cost=mult,
                    delay=delay,
                    close_ms=int(t + STEP - 1),
                    equity=v,
                )
                for t, v in zip(times, curve)
            )
    pd.DataFrame(rows).to_csv(OUT / "validation.csv", index=False)
    pd.DataFrame(ledger).to_csv(OUT / "trades.csv", index=False)
    pd.DataFrame(curves).to_parquet(OUT / "equity.parquet", index=False)
    print(
        pd.DataFrame(rows)[
            [
                "panel",
                "cost",
                "delay",
                "trades",
                "win_rate",
                "payoff",
                "return_pct",
                "tax_proxy_net",
                "dd",
                "below_sell",
            ]
        ]
        .round(3)
        .to_string(index=False)
    )


if __name__ == "__main__":
    import sys

    if sys.argv[1] == "import":
        print(read_new(sys.argv[2])["close"].shape)
    elif sys.argv[1] == "develop":
        develop()
    else:
        evaluate()
