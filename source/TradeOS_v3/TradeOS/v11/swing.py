"""Long spot portfolio with forward-only level orders and next-open entry controls."""

from dataclasses import dataclass, asdict
import numpy as np
import pandas as pd
from .data import ms, ROOT, STEP


@dataclass(frozen=True)
class Spec:
    family: str
    level: float
    hold: int
    target: float = 0.0
    stop: float = 0.0

    def key(self):
        return "_".join(map(str, asdict(self).values()))


def trailing(x):
    c = x["close"]
    r = c.pct_change()
    vol = r.rolling(42).std()
    rel = x["volume"] / x["volume"].shift().rolling(42).mean()
    day = c[c.index % 86400000 == 5 * STEP]
    trend = (
        (day > day.rolling(60).mean())
        .astype(int)
        .reindex(c.index, method="ffill")
        .eq(1)
    )
    low = x["low"]
    recent = c.pct_change(6)
    gain = c.pct_change(42)
    noise = vol.clip(lower=0.012, upper=0.05)
    liquid = x["quote"].rolling(42).median().ge(300000) & x["trades"].rolling(
        42
    ).median().ge(200)
    return dict(
        r=r,
        vol=vol,
        rel=rel,
        trend=trend,
        low=low,
        day=recent,
        week=gain,
        noise=noise,
        upper=x["high"].shift().rolling(42).max(),
        liquid=liquid,
    )


def signal(x, f, spec):
    c = x["close"]
    r = f["r"]
    k = spec.level
    if spec.family == "panic":
        mask = (f["day"] < -k) & (f["rel"] >= 1.5) & (r < 0)
    elif spec.family == "shock":
        mask = (r < -k * f["noise"].shift()) & (f["rel"] >= 2)
    elif spec.family == "pullback":
        mask = f["trend"] & (r < -k * f["noise"].shift()) & (f["week"] > 0)
    elif spec.family == "breakout":
        mask = f["trend"] & (c > f["upper"]) & (f["rel"] >= k)
    elif spec.family == "wick":
        mask = (
            (f["low"] / c.shift() - 1 < -k)
            & (c / f["low"] > 1 + k * 0.35)
            & (f["rel"] >= 2)
        )
    elif spec.family == "flush":
        mask = (f["day"] < -k) & (x["buy"] / x["volume"] < 0.45) & (f["rel"] >= 1.5)
    else:
        raise ValueError(spec.family)
    return (mask & ~mask.shift(fill_value=False) & f["liquid"]).to_numpy()


def replay(x, spec, mask, start, end, mult=1, delay=0, size=0.015, paper=False):
    variants = spec if isinstance(spec, tuple) else (spec,)
    ts = x["close"].index.to_numpy()
    a, b = np.searchsorted(ts, [ms(start), ms(end)])
    op, cl = [x[k].to_numpy() for k in ("open", "close")]
    cols = list(x["close"].columns)
    candidates = np.flatnonzero(mask.any(axis=1))
    candidates = candidates[
        (candidates >= a) & (candidates + 1 + delay < b - int(not paper))
    ]
    asks = {}
    for i in candidates:
        asks[i + 1 + delay] = np.flatnonzero(mask[i])
    held = {}
    ledger = []
    cash = peak = 10000.0
    halted = False
    fee = 0.0015 * mult
    slip = 0.0005 * mult
    curve = np.full(b - a, 10000.0)
    weights = np.zeros(b - a)

    def sell(j, i, why):
        nonlocal cash
        t, q, paid, px, rule = held.pop(j)
        out = (cl if why == "terminal" else op)[i, j] * (1 - slip)
        net = out * q * (1 - fee)
        cash += net
        ledger.append(
            dict(
                setup=rule.family,
                asset=cols[j],
                signal_ms=int(ts[t - delay - 1] + STEP - 1),
                entry_ms=int(ts[t]),
                exit_ms=int(ts[i] + (STEP - 1 if why == "terminal" else 0)),
                entry=px,
                exit=out,
                paid=paid,
                units=q,
                reason=why,
                fees=(px + out) * q * fee,
                pnl=net - paid,
            )
        )

    for i in range(a, b):
        for j in list(held):
            t, q, paid, px, rule = held[j]
            ret = cl[i - 1, j] / px - 1
            why = (
                "halt"
                if halted
                else "stop"
                if rule.stop and ret <= -rule.stop
                else "target"
                if rule.target and ret >= rule.target
                else "time"
                if i - t >= rule.hold
                else ""
            )
            if why:
                sell(j, i, why)
        if i in asks and not halted:
            nav = cash + sum(v[1] * op[i, j] for j, v in held.items())
            for j in asks[i]:
                if j in held or len(held) >= 10:
                    continue
                cost = size * nav
                if cost > cash:
                    raise ValueError("Leverage")
                price = op[i, j] * (1 + slip)
                held[j] = (
                    i,
                    cost / (price * (1 + fee)),
                    cost,
                    price,
                    variants[int(mask[i - delay - 1, j]) - 1],
                )
                cash -= cost
        if i == b - 1 and not paper:
            for j in list(held):
                sell(j, i, "terminal")
        gross = sum(v[1] * cl[i, j] for j, v in held.items())
        nav = cash + gross
        weights[i - a] = gross / nav
        curve[i - a] = nav
        peak = max(peak, nav)
        if nav <= 0.95 * peak:
            halted = True
        if halted and not held:
            curve[i - a :] = cash
            break
    if paper:
        return dict(
            mode="paper",
            routing=False,
            last_closed_ms=int(ts[b - 1] + STEP - 1),
            equity=float(curve[-1]),
            cash=float(cash),
            halted=bool(halted),
            closed=ledger,
            positions=[
                dict(
                    asset=cols[j],
                    entry_ms=int(ts[t]),
                    quantity=float(q),
                    price=float(px),
                    setup=rule.family,
                )
                for j, (t, q, paid, px, rule) in held.items()
            ],
            raw_signals=[]
            if halted
            else [
                dict(asset=cols[j], setup=variants[mask[-1, j] - 1].family)
                for j in np.flatnonzero(mask[-1])
            ],
        )
    return (
        summarize("+".join(v.key() for v in variants), ledger, curve, weights, halted),
        ledger,
        curve,
        weights,
    )


def summarize(name, ledger, curve, weights, halted):
    p = np.array([r["pnl"] for r in ledger])
    if abs(10000 + p.sum() - curve[-1]) > 1e-6:
        raise AssertionError("Ledger")
    win = (p > 0).mean() if len(p) else 0
    pf = p[p > 0].sum() / (-p[p < 0].sum()) if (p < 0).any() else np.nan
    return dict(
        name=name,
        n=len(p),
        win=win,
        pf=pf,
        pnl=p.sum(),
        mean=p.mean() if len(p) else 0,
        dd=(1 - curve / np.maximum.accumulate(np.r_[10000, curve])[1:]).max(),
        halt=bool(halted),
        fees=sum(t["fees"] for t in ledger),
        exposure=weights.mean(),
        no_best5=np.sort(p)[:-5].sum(),
    )


def grid():
    for family, levels in [
        ("panic", [0.08, 0.12, 0.16]),
        ("shock", [2.5, 3.5, 4.5]),
        ("pullback", [1.5, 2.5]),
        ("breakout", [2, 4]),
        ("wick", [0.06, 0.10, 0.14]),
        ("flush", [0.08, 0.12]),
    ]:
        for k in levels:
            for hold, target, stop in [
                (6, 0, 0),
                (18, 0, 0),
                (18, 0.04, 0.08),
                (42, 0.06, 0.12),
            ]:
                yield Spec(family, k, hold, target, stop)


def combine(x, f, rules):
    codes = np.zeros(x["close"].shape, dtype=int)
    for k, rule in enumerate(rules, 1):
        codes[signal(x, f, rule) & (codes == 0)] = k
    return codes


def explore():
    from .data import dataset

    x = dataset()
    f = trailing(x)
    data = []
    for spec in grid():
        mask = signal(x, f, spec)
        row = replay(x, spec, mask, "2022-04-01", "2026-12-29")[0]
        for y in range(2022, 2027):
            start = "2022-04-01" if y == 2022 else f"{y}-01-01"
            end = "2026-12-29" if y == 2026 else f"{y + 1}-01-01"
            r = replay(x, spec, mask, start, end)[0]
            row[str(y)] = round(r["pnl"], 2)
        row["double"] = replay(x, spec, mask, "2022-04-01", "2026-12-29", mult=2)[0][
            "pnl"
        ]
        row["delay"] = replay(x, spec, mask, "2022-04-01", "2026-12-29", delay=1)[0][
            "pnl"
        ]
        data.append(row)
    t = pd.DataFrame(data).sort_values("pnl", ascending=False)
    t.to_csv(ROOT / "results/development.csv", index=False)
    print(
        t.drop(columns=["fees", "exposure", "mean"])
        .head(10)
        .round(3)
        .to_string(index=False)
    )


if __name__ == "__main__":
    explore()
