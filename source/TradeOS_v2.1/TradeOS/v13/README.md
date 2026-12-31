# TradeOS v1.3 — tutorial strategy research and durable paper orders

This is a private, additive research extension to v1.1 + v12 high-payoff + live12 snapshot. All original strategy code and results are retained. One small compatibility change in v11/data.py copies the existing identical grid check locally so data loading does not import optional DuckDB / ML libraries. No Internet access, broker credentials, API order methods, deployment, or real-money routing are implemented in v13.

## Run locally

Python 3.12 with NumPy, pandas, pyarrow (tested with the installed versions) is sufficient for this study. The legacy app still has its own requirements.txt; optional dependencies are NOT silently emulated.

```sh
python -m unittest discover -s tests -p test_v13.py -v
python -m v13.study
```

The study writes comparison.csv, trades.csv, equity.parquet and one SQLite account per new-strategy run into v13/results. Rerunning the same frozen simulation resumes from the persisted cursor; identical order keys and per-asset active-order constraints prevent duplicate fills. For a clean rerun use a fresh output folder or copy the project (do not delete the delivered evidence). SQLite accounts bind to rule parameters, risk settings, historical interval, asset order, exact OHLCV arrays and paper flag, so changed inputs are refused rather than silently mixed. Transactions commit per completed 4h bar and atomically update cash, state, protection, marks and cursor. No actual broker connection exists; the Broker protocol describes the paper execution interface. Pending orders and positions are available in SQL tables. No long-running scheduler or incremental new-data ingestion is supplied. The checkpoint supports restart of the same immutable historical replay, not appending a new feed to the existing account.

## Rules and assumptions

- Daily UTC bars aggregate 6 complete Binance 4h candles; volume is summed. No signal acts before its daily candle closes.
- SMA: configurable 6 and 30 daily SMA, true crossover only, bullish next-open buys, bearish cross next-open closes. Both strategies are long spot only. A 5% stop and 30-day holding cap are extra research assumptions for SMA.
- Breakout: close > previous 20 daily candle highs AND volume > 3× average previous 20 daily volumes. At least one subsequent daily close must stay within ±1% of the breakout candle HIGH; require all confirmation closes within tolerance; then submit a buy limit at the breakout candle low. Seven-day order lifetime, 5% protective stop and 30-day maximum holding period; no default profit target because the tutorial did not define one. Confirmation period, timeout, stop and optional profit target are configurable. The seven-day lifetime and cap are assumptions, not copied rules. A GTT is represented as a simulated resting buy limit; no real broker GTT semantics are promised.
- 107 USDT illustrative balance; 6% of equity per position, three positions max, 18% entry-time gross exposure limit, 0.5% nominal equity risk per new position including modeled friction, 5 USDT minimum plus 10% entry buffer, cash-only. Exposure may drift between entries. 5% close-to-peak drawdown halt with next-open liquidation; gaps can exceed limits. Manual irreversible halt persists in the account; liquidation requires next bar. No real orders.
- Explicit 15 bp fees plus 5 bp adverse slippage per side at normal costs; doubled stress. Resting buy limit never fills above limit; price-touch fill assumed (not proof of queue position or depth). Stops gap at next open; same-bar ambiguous exit takes adverse stop first; no same-bar favorable target after intrabar entry. No actual tick rounding, spread history, volume queue, partial fills, taxes, exchange restrictions or actual stop guarantees. Four-hour OHLC gives no true execution sequence; intrabar timestamps are bar labels. These are conservative approximations in some dimensions, optimistic in others.
- Frozen historical panels: development core 2022-04-01 to 2024-12-31, later core 2025-01-01 to 2026-12-28, prior reserve and newer asset reserve 2024-01-01 to 2026-12-28. All dates are UTC; end arguments exclusive. These are chronological/asset holdouts relative to the development slice but all already exist in prior project archives; correlated markets and prior exposure mean NOT prospective or independently untouched evidence. No parameters were fit or optimized. Stored dataset hashes checked by existing data readers.
- v12 diagnostic comparison uses its original 107 USDT account, 6% size, 3 positions, same fee assumptions; its stop and target are different. v11 mixed uses original 10,000 USDT research account, 1.5% allocation/10 slots, and its own exits. Returns can be compared directionally, but risk and fill semantics differ. The v11 rule's 1.5% of 107 USDT would fail the modeled $5 minimum; do not scale its results directly to ₹10,000. No capital recommendation.

## Safety and results

New strategy modules are research candidates only, not approved deployment. SQLite models full simulated fills; partial fills, exchange reconciliation, real order rejection handling, authentication, internet outage and prospective continuous paper trading remain future work. Existing UI and older archived reports are unchanged. See the results and verification report for exact test evidence.
