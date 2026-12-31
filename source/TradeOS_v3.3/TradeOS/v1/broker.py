"""Long-only account replay. Fees charged on slipped execution prices."""

import numpy as np


def review(count, win, pf, avg, dd, stress):
    return bool(
        count >= 300
        and win >= 0.6
        and pf >= 1.5
        and avg > 0
        and dd <= 0.05
        and stress > 0
    )


def replay(op, cl, signals, mult=1):
    fee = 0.0015 * mult
    slip = 0.0005 * mult
    cash = peak = 10000.0
    held = {}
    fills = []
    curve = []
    halt = False

    def value(prices):
        return sum(pos["qty"] * prices[j] for j, pos in held.items())

    def sell(j, i, raw, reason):
        nonlocal cash
        pos = held.pop(j)
        px = raw * (1 - slip)
        gross = pos["qty"] * px
        cash += gross * (1 - fee)
        fills.append(
            dict(
                **pos,
                exit_i=i,
                exit_price=px,
                reason=reason,
                exit_fee=gross * fee,
                pnl=gross * (1 - fee) - pos["entry_cost"],
            )
        )

    for i in range(len(op)):
        for j, p in list(held.items()):
            reason = (
                "halt"
                if halt
                else "stop"
                if cl[i - 1, j] <= p["floor"]
                else "time"
                if i - p["entry_i"] >= 24
                else None
            )
            if reason:
                sell(j, i, op[i, j], reason)
        if not halt and i > 0:
            for j, atr in signals.get(i - 1, ()):
                if j in held:
                    continue
                marked = value(op[i])
                nav = cash + marked
                px = op[i, j] * (1 + slip)
                spend = min(
                    nav * 0.199, nav * 0.005 * px / (2 * atr), 0.4 * nav - marked
                )
                if spend <= 0:
                    continue
                qty = spend / (px * (1 + fee))
                held[j] = dict(
                    j=j,
                    entry_i=i,
                    entry_price=px,
                    entry_fee=qty * px * fee,
                    entry_cost=spend,
                    qty=qty,
                    floor=px - 2 * atr,
                )
                cash -= spend
                if cash < 0 or value(op[i]) > 0.4 * (value(op[i]) + cash) + 1e-7:
                    raise ArithmeticError("Exposure on entry")
        if i == len(op) - 1:
            for j in list(held):
                sell(j, i, cl[i, j], "terminal")
        equity = cash + value(cl[i])
        curve.append(equity)
        peak = max(peak, equity)
        halt = halt or equity <= peak * 0.95
    if abs(10000 + sum(r["pnl"] for r in fills) - cash) > 1e-6 or held:
        raise ArithmeticError("Ledger mismatch")
    return fills, np.array(curve), bool(halt)
