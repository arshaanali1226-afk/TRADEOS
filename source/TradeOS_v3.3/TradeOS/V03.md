# TradeOS 0.3 | Paper research
Open reports/TradeOS_Portfolio.html offline. Expand each timeframe for all rules. V02.md covers installation and legacy routes. Python 3.12, install requirements.txt in a virtual environment. From project root:
```
python -m unittest discover -s tests -v
python -m tradeos.portfolio
python -m tradeos.report
python -m tradeos.platform
python -m uvicorn tradeos.api:app --host 127.0.0.1
```
Use /portfolio for the new review, / for v0.2 replays, /api/monitor for latest poll status. No authentication. Keep loopback binding.

## Data and decisions
history/ contains 16,996 closed BTCUSDT and ETHUSDT candles from the Binance connector. Extended each prior series backwards by 2000 daily and 5000 intraday bars and omitted the last possibly unfinished bar per series. Timestamps in UTC milliseconds. No independent feed verification. Original samples in data/ for regression. For each timeframe one independent 10,000 USDT account shares cash across the assets. No real INR conversion. Signal at close, fill at next open. Each asset targets 19.9% at entry, trims above 19.98% at opens. Two positions maximum, gross exposure checked at opens against 40%. Price movement between checks can exceed limits. Fees 15 bps and slippage 5 bps each side. Unrealized positions marked at last close. Intraday positions flatten at UTC midnight. 5% drawdown halt at close, exits next open if available. Loss can exceed threshold.

16 rule templates per timeframe generated deterministically. Chronological 60/20/20 with indicator warm-up and fresh cash per window. Require fills and no halt on train and validation. No passing candidates. Final window for best validation score is diagnostic only. History was viewed during development and includes prior sample data. No profitability inference or autonomous rule promotion. No AI generation or Qlib.

## Optional local services
python -m tradeos.monitor polls public Binance every five minutes via CCXT and writes aligned Parquet histories and status under monitor/. Stop via Ctrl-C. Alternatively docker compose --profile monitor up --build, stop with docker compose --profile monitor down. Monitor calculates shadow signals only, remains cash and never places orders. One 500-bar batch per interval per poll. Check last_close_ms for lag. Feed failures publish error status. No scheduler or external host provisioned. Docker untested. Direct exchange access failed here, mock feeds tested.
Indian daily import uses local UPSTOX_ACCESS_TOKEN and python -m tradeos.equities 'NSE_EQ|ISIN1' 'NSE_EQ|ISIN2' YYYY-MM-DD YYYY-MM-DD with actual keys and dates through yesterday. Requires 250+ matching sessions. Writes private/nse.csv. Whole shares, nominal 10,000 INR, generic costs, no corporate action adjustment or official trading calendar verification. Exploratory full-sample only. Mock tested. No broker auth or cloud changes. Supabase optional backup described in V02.md covers legacy snapshots only.
