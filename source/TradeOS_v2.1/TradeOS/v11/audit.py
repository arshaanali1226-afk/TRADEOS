"""Reconcile the archived state masks, then vary only entry gating."""

from pathlib import Path
import hashlib

import numpy as np
import pandas as pd
from tradeos.candles import COINS, read
from tradeos.portfolio import simulate
from tradeos.ml import closed
from tradeos.year_test import replay
from tradeos.candles import SIZES

OUT = Path(__file__).resolve().parent / "results"
ARMS = ("base", "agreement", "once", "entry")


def validate_grid(t, step):
    if len(t) < 2 or not np.all(np.diff(t) == step) or t[0] % step:
        raise ValueError("Unexpected time grid")


def ema(d):
    return [d.close.ewm(span=n, adjust=False, min_periods=n).mean() for n in (8, 40)]


def align_gate(base, h):
    f, s = ema(h)
    mapped = pd.DataFrame(dict(available=h.close_time, valid=s.notna(), passed=f > s))
    r = pd.merge_asof(
        base[["close_time"]],
        mapped,
        left_on="close_time",
        right_on="available",
        direction="backward",
    )
    for col in ("valid", "passed"):
        r[col] = r[col].eq(True)
    return r


def choose(base, gate, flat, arm):
    if arm == "base":
        return base.copy()
    if arm == "agreement":
        return base & gate
    if arm not in ("once", "entry"):
        raise ValueError(arm)
    # No carry-in. A day boundary consumes the episode even when it starts there.
    fresh = base & ~np.r_[True, base[:-1]]
    events = np.where(fresh | flat | ~base, np.arange(len(base)), 0)
    last = np.maximum.accumulate(events)
    return (fresh & ~flat & (gate if arm == "entry" else True))[last]


def prepare():
    frames = []
    hsh = hashlib.sha256()
    for name in COINS:
        d, h, y = [read(name, tf) for tf in ["5m", "1h", "1d"]]
        for f, step in zip((d, h, y), (300000, 3600000, 86400000)):
            validate_grid(f.timestamp.to_numpy(), step)
            if not (f.close_time == f.timestamp + step - 1).all():
                raise ValueError("Malformed bar")
            hsh.update(pd.util.hash_pandas_object(f, index=False).values.tobytes())
        a, b = align_gate(d, h), align_gate(d, y)
        d["hour_ms"] = a.available
        d["day_ms"] = b.available
        d["ready"] = a.valid & b.valid
        d["hour_up"] = a.passed
        d["day_up"] = b.passed
        d["gate"] = a.passed & b.passed
        d["fast"], d["slow"] = ema(d)
        d["base"] = d.fast > d.slow
        d["fresh"] = d.base & ~d.base.shift(fill_value=True)
        d["episode"] = d.fresh.cumsum()
        d["flat"] = (d.close_time + 1) % 86400000 == 0
        d["symbol"] = name
        frames.append(d)
    if not frames[0].timestamp.equals(frames[1].timestamp):
        raise ValueError("Alignment")
    return frames, hsh.hexdigest()


def run(frames, digest, arm, mult, end, period):
    key = f"{arm}-{mult}-{period}"
    flat = frames[0].flat.to_numpy()[:end].copy()
    flat[-1] = True
    target = np.column_stack(
        [
            choose(d.base.to_numpy()[:end], d.gate.to_numpy()[:end], flat, arm)
            for d in frames
        ]
    )
    op, cl = [
        np.column_stack([d[k].to_numpy()[:end] for d in frames])
        for k in ["open", "close"]
    ]
    result = simulate(op, cl, target, flat, friction=mult)
    curve = np.array(result["curve"])
    hits = np.flatnonzero(
        1 - curve / np.maximum.accumulate(np.r_[10000, curve])[1:] >= 0.05
    )
    halt = int(hits[0]) if len(hits) else end
    if (halt < end) != result["halted"]:
        raise AssertionError("Halt timing")
    entries = {}
    active = {}
    log = []
    exposure = 0
    gross = 0
    time = frames[0].timestamp.to_numpy()
    for num, (i, j, q, px, phase) in enumerate(result["fills"]):
        e = int(frames[j].episode.iat[i - 1]) if q > 0 else active[j][0]
        reason = "entry"
        if q > 0:
            if i <= 0 or j in active or i > halt:
                raise AssertionError("Invalid buy")
            if (j, e) in entries:
                reason = "reentry"
            entries[(j, e)] = entries.get((j, e), 0) + 1
            active[j] = [e, q, i]
        else:
            active[j][1] += q
            if abs(active[j][1]) > 1e-9:
                reason = "trim"
            else:
                exposure += i - active.pop(j)[2] + int(phase == "close")
                reason = (
                    "terminal"
                    if i == end - 1 and phase == "close" and not frames[j].flat.iat[i]
                    else "midnight"
                    if phase == "close"
                    else "risk"
                    if i > halt
                    else "lost_agreement"
                    if frames[j].base.iat[i - 1]
                    else "trend_end"
                )
        t = int(time[i]) + int(phase == "close") * 299999
        gross += abs(q) * px
        log.append(
            dict(
                run=key,
                symbol=COINS[j],
                episode=e,
                order_id=key + "-" + str(num),
                bar=i,
                index=j,
                decision_ms=int(time[i]) - 1 if phase == "open" else t,
                fill_ms=t,
                action=reason,
                quantity=q,
                price=px,
                fee=abs(q) * px * 0.0015 * mult,
                slippage=abs(q) * abs(px - (op if phase == "open" else cl)[i, j]),
            )
        )
    if active or (arm in ("once", "entry") and max(entries.values(), default=0) > 1):
        raise AssertionError("Episode ownership")
    fills = pd.DataFrame(
        log,
        columns="run symbol episode order_id bar index decision_ms fill_ms action quantity price fee slippage".split(),
    )
    trades = closed(result["fills"], mult)
    if abs(sum(r[-1] for r in trades) - result["change"] * 100) > 0.0002:
        raise AssertionError("Reconcile")
    decisions = []
    missed = []
    for j, d in enumerate(frames):
        d = d.iloc[:end]
        mask = target[:, j]
        change = np.r_[False, mask[1:] != mask[:-1]]
        action = (
            d.fresh.to_numpy()
            | change
            | (flat & d.base.to_numpy())
            | (np.r_[False, flat[:-1]] & d.base.to_numpy())
        )
        local = fills[fills["index"] == j]
        act = {int(r.decision_ms): r.action for r in local.itertuples()}
        ids = {int(r.decision_ms): r.order_id for r in local.itertuples()}
        action |= d.close_time.isin(act).to_numpy()
        cols = "symbol episode close_time hour_ms day_ms ready hour_up day_up gate fast slow close volume base fresh flat".split()
        z = d.loc[action, cols].copy()
        z["run"] = key
        z["risk_blocked"] = z.index >= halt
        z["target"] = mask[z.index]
        z["action"] = z.close_time.map(act)
        z["order_id"] = z.close_time.map(ids)
        z["reason"] = np.select(
            [
                z.risk_blocked,
                z.flat,
                z.fresh & ~z.ready & (arm in ("entry", "agreement")),
                z.fresh & ~z.gate & (arm in ("entry", "agreement")),
                z.fresh,
                ~z.base,
                z.target,
            ],
            [
                "risk",
                "boundary",
                "warmup",
                "higher_veto",
                "candidate",
                "trend_end",
                "continue",
            ],
            default="no_entry",
        )
        z["action"] = z.action.astype("string").fillna("none")
        decisions.append(z)
        if arm == "entry" and period == "full":
            # One shadow position per rejected episode, independent of the real ledger.
            exits = np.flatnonzero(~d.base.to_numpy() | flat)
            for i in z.index[z.reason.isin(["higher_veto", "warmup"])]:
                stop = exits[np.searchsorted(exits, i)]
                last = stop if flat[stop] else stop + 1
                if last >= end:
                    last = end - 1
                # First rejected entry at i+1. A trend exit is executed one bar after its signal.
                span = last - i + 1
                sig = np.ones((span, 1), bool)
                if not flat[stop]:
                    sig[stop - i :] = False
                boundary = np.zeros(span, bool)
                boundary[-1] = True
                isolated = simulate(
                    op[i : last + 1, j : j + 1],
                    cl[i : last + 1, j : j + 1],
                    sig,
                    boundary,
                    friction=mult,
                )
                missed.append(
                    dict(
                        run=key,
                        symbol=COINS[j],
                        episode=int(d.episode.iat[i]),
                        decision_ms=int(d.close_time.iat[i]),
                        reason=z.at[i, "reason"],
                        counterfactual_pnl=isolated["change"] * 100,
                    )
                )
    decisions = pd.concat(decisions, ignore_index=True)
    fresh = decisions[decisions.fresh & ~decisions.risk_blocked & ~decisions.flat]
    stats = dict(
        run=key,
        first_ms=time[0],
        last_ms=time[end - 1] + 299999,
        strategy="EMA8_40_v11",
        data_sha256=digest,
        config_sha256=hashlib.sha256(
            f"{key}|{end}|0.0015|0.0005|0.05|ema8_40".encode()
        ).hexdigest(),
        eligible=len(fresh),
        warmup=int((fresh.reason == "warmup").sum()),
        veto=int((fresh.reason == "higher_veto").sum()),
        trades=len(trades),
        wins=sum(r[-1] > 0 for r in trades),
        unique=len(entries),
        reentries=len(trades) - len(entries),
        gate_exits=int((fills.action == "lost_agreement").sum()),
        trims=int((fills.action == "trim").sum()),
        asset_hours=exposure / 12,
        turnover=gross,
        fees=fills.fee.sum(),
        slippage=fills.slippage.sum(),
        avg=sum(r[-1] for r in trades) / max(1, len(trades)),
        net_pct=result["change"],
        dd_pct=result["dd"] * 100,
        halt_bar=halt,
        first_halt_utc=str(pd.Timestamp(int(time[halt]) + 299999, unit="ms", tz="UTC"))
        if halt < end
        else "",
    )
    buys = fills[fills.quantity > 0].set_index(["index", "bar"])
    outcomes = [
        dict(
            run=key,
            symbol=COINS[j],
            episode=int(buys.at[(j, i), "episode"]),
            order_id=buys.at[(j, i), "order_id"],
            entry=i,
            exit=u,
            pnl=pnl,
        )
        for i, u, j, pnl in trades
    ]
    return stats, fills, decisions, outcomes, missed


def main():
    OUT.mkdir(exist_ok=True)
    archived = pd.read_csv(OUT.parent / "baseline.csv")
    rebuilt = pd.DataFrame(
        [replay(tf, 3, 8) for tf in [*SIZES, "1M"]]
        + [replay("5m", 8, 40), replay("5m", 8, 40, True)]
    )
    pd.testing.assert_frame_equal(
        archived, rebuilt, check_exact=False, atol=1e-8, rtol=1e-8
    )
    rebuilt.to_csv(OUT / "baseline_verified.csv", index=False)
    frames, digest = prepare()
    runs = []
    for mult in (1, 2):
        end = len(frames[0])
        for period in ("full", "common"):
            group = [run(frames, digest, a, mult, end, period) for a in ARMS]
            end = min(end, min(t[0]["halt_bar"] for t in group) + 1)
            runs.extend(group)
            print(
                [(t[0]["run"], t[0]["trades"], t[0]["first_halt_utc"]) for t in group],
                flush=True,
            )
        start = max(int(np.flatnonzero(d.ready)[0]) + 1 for d in frames)
        ready = [d.iloc[start:].reset_index(drop=True) for d in frames]
        end = len(ready[0])
        for period in ("ready", "ready_common"):
            group = [run(ready, digest, a, mult, end, period) for a in ARMS]
            end = min(end, min(t[0]["halt_bar"] for t in group) + 1)
            runs.extend(group)
        # Descriptive matched start. First usable agreement signal in the history, selected without returns.
        usable = np.column_stack([(d.gate & d.base & ~d.flat).values for d in frames])
        start = int(np.flatnonzero(usable.any(axis=1))[0])
        shared = [d.iloc[start:].reset_index(drop=True) for d in frames]
        end = len(shared[0])
        for period in ("aligned", "aligned_common"):
            group = [run(shared, digest, a, mult, end, period) for a in ARMS]
            end = min(end, min(t[0]["halt_bar"] for t in group) + 1)
            runs.extend(group)
    stats = pd.DataFrame([r[0] for r in runs])
    for k in [0, 1]:
        row = archived.iloc[7 + k]
        np.testing.assert_allclose(
            stats.iloc[k][["trades", "wins", "net_pct", "dd_pct"]].astype(float),
            [row.trades, row.wins, row.net_pct, row.max_dd_pct],
            atol=1e-8,
        )
    stats.to_csv(OUT / "audit.csv", index=False)
    pd.concat([r[1] for r in runs]).to_csv(OUT / "orders.csv", index=False)
    pd.concat([r[2] for r in runs], ignore_index=True).to_parquet(
        OUT / "decisions.parquet", index=False, compression="zstd"
    )
    for name, k in [("outcomes", 3), ("rejected", 4)]:
        pd.DataFrame([t for r in runs for t in r[k]]).to_csv(
            OUT / (name + ".csv"), index=False
        )


if __name__ == "__main__":
    main()
