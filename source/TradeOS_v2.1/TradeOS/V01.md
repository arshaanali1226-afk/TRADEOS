# TradeOS v0.1 — private research prototype
Paper-only. No broker account, secret, order endpoint, cloud deployment, or paid service. No authorization to place live trades.

## Quick start
Python 3.12; create a virtual environment and install requirements.txt if needed.
```sh
python -m unittest discover -s tests -v
python -m tradeos.research data/*.csv --asof 2026-12-29T00:00:00Z
```
Output: reports/research.csv. See UPSTREAM.md for external libraries and current integration status.

## What works
- OHLCV CSV validation, closed candle filtering, original reference features (EMA, RSI, MACD, Bollinger, ATR, Donchian, ROC, relative volume).
- Six predeclared long-only strategy hypotheses plus cash and periodic-entry benchmark. Signals are from completed bars and filled at the next open; fractional shares and simulated fills only.
- Independent 50/25/25 chronological evaluation windows. Every strategy is evaluated on every split; holdout is now exposed and must not be reused as untouched data after further tuning.
- Daily data for swing tests; 15m crypto data with UTC daily flattening for intraday tests. No future bars in tested strategy features.
- Conservative illustrative configuration: 10,000 notional units, 25% per-position allocation, 15 bps fee plus 5 bps slippage each side, 5% portfolio drawdown halt checked at candle close and exited at next open. These are test defaults, not advice, actual broker costs, guaranteed stop levels, or tax-adjusted results.
- Optional indicator library interfaces (not installed/tested). No underlying open-source code vendored.

## Data and limitations
Private research samples retrieved through the Binance read-only connector on 2026-12-29. BTCUSDT and ETHUSDT, 500 daily and 1000 fifteen-minute bars requested each. Incomplete candles are excluded at the conservative UTC cutoff. Prices are USDT; initial capital is nominal simulation units, not an INR conversion. 15m sample covers only about ten days. Samples are correlated and not sufficient to establish an edge.
The benchmark enters a 25% allocation after the first bar and can halt on drawdown; it is not a 100% buy-and-hold benchmark. Session flattening also applies to it on intraday samples. Simulation has no order book, spreads beyond assumed slippage, liquidity/market impact, INR conversion, crypto taxes, exchange-specific minimums, gap guarantees, or portfolio-wide multi-asset allocation. No exchange-specific equity calendar or integer share sizing yet.

## Next milestones
1. Obtain permitted NSE historical OHLCV and adapt to verified exchange calendar, corporate actions, integer shares, transaction charges and market hours. Do not repurpose crypto-specific UTC session logic.
2. Retrieve and pin optional libraries with normal certificate verification, check licenses, test parity and inspect source for look-ahead bias. No unreviewed strategies in execution.
3. Add longer and diverse datasets; reserve a brand-new untouched evaluation period and complete walk-forward testing with costs, sensitivity, and multiple-testing controls.
4. Add a persistent simulated broker, storage, alerting and dashboard. Keep broker secrets in an external secret store if later approved.
5. Any live deployment requires separate user approval, regulatory/broker checks, compliance and risk review. Never enable live execution solely based on this report.
