# TradeOS v1.3 — Zerodha tutorial integration and verification
30 December 2026 | Historical research only | No order routing

## Decision
**Keep v1.1 mixed as the research benchmark; reject both new default strategies as standalone candidates.** The new durable execution layer is the useful engineering upgrade. The existing v1.1 mixed benchmark led all four panels at both cost levels, but it uses a different account model and previously studied samples; this does not prove future returns.

The crossover hit the 5% drawdown halt on every panel at both cost levels. The breakout made +4.82% on just five development trades, had six expired orders and no fills on later core, and lost money on both reserve panels (zero winners on ten trades). No parameter was tuned on the evaluation panels.

## Measured comparisons
Net return after modeled fees/slippage, before tax; drawdown is close-to-peak. Dashes mean no completed trades or undefined profit factor. Each row is an independent account; do not pool results across repeated assets/periods/cost scenarios. Normal 15 bp fee + 5 bp adverse slippage per side; double 30 + 10 bp. Limit fills capped at limit. Each panel starts fresh.

### Development · 20 assets · Apr 2022–Dec 2024

| Strategy | Costs | Trades | Wins | Win rate | Net return | Profit factor | Max DD | Halt |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 6/30 SMA | 1× | 16 | 1 | 6.2% | -3.77% | 0.01 | 5.10% | Yes |
| 20d volume breakout | 1× | 5 | 2 | 40.0% | +4.82% | 6.00 | 2.92% | No |
| v12 high-payoff diagnostic | 1× | 144 | 27 | 18.8% | -1.43% | 0.91 | 5.05% | Yes |
| v1.1 mixed (native) | 1× | 485 | 301 | 62.1% | +11.55% | 1.62 | 3.33% | No |
| 6/30 SMA | 2× | 15 | 2 | 13.3% | -3.91% | 0.01 | 5.21% | Yes |
| 20d volume breakout | 2× | 5 | 2 | 40.0% | +4.70% | 5.59 | 2.92% | No |
| v12 high-payoff diagnostic | 2× | 139 | 27 | 19.4% | -3.59% | 0.80 | 5.17% | Yes |
| v1.1 mixed (native) | 2× | 485 | 290 | 59.8% | +8.27% | 1.43 | 3.52% | No |

### Later core · 20 assets · Jan 2025–Dec 2026

| Strategy | Costs | Trades | Wins | Win rate | Net return | Profit factor | Max DD | Halt |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 6/30 SMA | 1× | 19 | 1 | 5.3% | -4.70% | 0.06 | 5.13% | Yes |
| 20d volume breakout | 1× | 0 | 0 | — | +0.00% | — | 0.00% | No |
| v12 high-payoff diagnostic | 1× | 242 | 49 | 20.2% | -4.19% | 0.84 | 5.10% | Yes |
| v1.1 mixed (native) | 1× | 257 | 178 | 69.3% | +10.60% | 2.55 | 1.75% | No |
| 6/30 SMA | 2× | 18 | 1 | 5.6% | -4.64% | 0.05 | 5.04% | Yes |
| 20d volume breakout | 2× | 0 | 0 | — | +0.00% | — | 0.00% | No |
| v12 high-payoff diagnostic | 2× | 142 | 29 | 20.4% | -4.83% | 0.73 | 5.05% | Yes |
| v1.1 mixed (native) | 2× | 257 | 171 | 66.5% | +9.15% | 2.26 | 1.85% | No |

### Prior reserve · 20 assets · Jan 2024–Dec 2026

| Strategy | Costs | Trades | Wins | Win rate | Net return | Profit factor | Max DD | Halt |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 6/30 SMA | 1× | 22 | 3 | 13.6% | +7.73% | 2.20 | 5.13% | Yes |
| 20d volume breakout | 1× | 6 | 0 | 0.0% | -1.90% | 0.00 | 2.08% | No |
| v12 high-payoff diagnostic | 1× | 67 | 6 | 9.0% | -5.00% | 0.41 | 5.02% | Yes |
| v1.1 mixed (native) | 1× | 374 | 248 | 66.3% | +14.44% | 1.93 | 3.38% | No |
| 6/30 SMA | 2× | 22 | 3 | 13.6% | +7.49% | 2.15 | 5.15% | Yes |
| 20d volume breakout | 2× | 6 | 0 | 0.0% | -2.02% | 0.00 | 2.16% | No |
| v12 high-payoff diagnostic | 2× | 55 | 5 | 9.1% | -5.16% | 0.35 | 5.17% | Yes |
| v1.1 mixed (native) | 2× | 374 | 244 | 65.2% | +11.88% | 1.74 | 3.61% | No |

### Newer reserve · 17 assets · Jan 2024–Dec 2026

| Strategy | Costs | Trades | Wins | Win rate | Net return | Profit factor | Max DD | Halt |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 6/30 SMA | 1× | 20 | 3 | 15.0% | +2.87% | 1.53 | 5.04% | Yes |
| 20d volume breakout | 1× | 4 | 0 | 0.0% | -1.04% | 0.00 | 1.44% | No |
| v12 high-payoff diagnostic | 1× | 80 | 12 | 15.0% | -2.62% | 0.73 | 5.20% | Yes |
| v1.1 mixed (native) | 1× | 347 | 222 | 64.0% | +6.84% | 1.41 | 2.93% | No |
| 6/30 SMA | 2× | 19 | 3 | 15.8% | +2.64% | 1.48 | 5.15% | Yes |
| 20d volume breakout | 2× | 4 | 0 | 0.0% | -1.12% | 0.00 | 1.51% | No |
| v12 high-payoff diagnostic | 2× | 73 | 12 | 16.4% | -3.15% | 0.68 | 5.05% | Yes |
| v1.1 mixed (native) | 2× | 346 | 219 | 63.3% | +4.74% | 1.27 | 3.02% | No |

## Implementation
- Configurable closed-daily 6/30 SMA and 20-day prior-high/3× previous average volume breakout with tolerance confirmation, resting entry at breakout candle low, expiry, stop, optional target and time cap.
- SQLite transaction per bar; durable cursor, order keys, unique active asset, atomic cash/fill/stop, cancellation/expiry/closure, equity marks, restart and idempotence checks. Local paper-only broker abstraction and manual halt; no real order capability.
- Cash-only, 107 USDT experimental account, 6% max entry allocation, 3 positions, 18% entry-time exposure cap, 0.5% nominal risk per new trade, 5 USDT minimum with buffer, 5% close drawdown halt; liquidation at next modeled open.
- preserved all 368 unchanged legacy files from the merged archives; only v11/data.py dependency isolation changed, behavior of the grid check identical. Legacy UI and archived results unchanged.

## Verification
- Seven focused v1.3 tests passed (signal timing, config, limit and cost behavior, restart, duplicate suppression, atomic rollback, expiration, minimum order, manual halt, replay idempotence).
- Full suite: 59 discovered, 48 passed, 11 import errors due to unavailable optional legacy dependencies (DuckDB, TA-Lib, LightGBM, CCXT, Upstox SDK). Before changes: 37 discovered, 14 import errors. The dependency isolation enabled additional tests; full regression cannot be declared green.
- All 16 SQLite accounts passed integrity_check; no outstanding positions or pending orders at terminal; all closed orders had stops. 32 unique comparison rows. Code and test results are in the archive.

## Assumptions and caveats
The videos concern NSE daily equities, whereas saved data consists of Binance spot crypto. No Nifty 100 historical data was supplied, so this is a crypto transfer test only. The transcript is ambiguous about confirmation and exit details: one post-breakout in-band daily close, seven-day resting order expiry, 30-day time cap, and a 5% stop for SMA are explicit research choices. No target is used by default. OHLC touch is not a guarantee of execution; no historical depth, tick/lot size, queue priority, actual fees, partial fills, tax or TDS modeled. Four-hour bar labels are not exact intrabar execution times. The drawdown halt is not a guaranteed cap; gaps and next-open liquidation permit overshoot.
The v12 diagnostic has comparable initial capital and allocation rules but different exits. v1.1 native has 10,000 USDT, 1.5% entries and ten slots; at 107 USDT the normal 1.5% order is below the modeled $5 minimum. Do not scale returns to a ₹10,000 real account. The historical time and asset slices are retrospective and overlap earlier research and market regimes; they are not prospective validation.
Restart is for the same immutable input and configuration. No continuous monitoring, incremental data ingestion, live broker reconciliation, paper order partial fills, or external service is enabled. No fees were paid and no account was connected.

## Reproduction
Extract the consolidated archive and run from TradeOS root:
```sh
python -m unittest discover -s tests -p test_v13.py -v
python -m v13.study
```
See v13/README.md and v13/results/ for protocol, full comparison CSV, simulated trade ledger, equity file, SQLite audit databases, test logs and verification. Preserve the original archives for rollback.
