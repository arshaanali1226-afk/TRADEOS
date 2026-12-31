# TradeOS 0.4 | Algorithmic paper trading
Open reports/TradeOS_Algo.html offline and expand a demo ledger. The snapshot covers the final fifth of each existing BTC/ETH dataset. Independent demo accounts use an illustrative EMA 8/40 rule. Screened accounts always stay in cash because no strategy was approved. No live order path exists.

## Run locally
From the project directory on Python 3.12 in a virtual environment:
```
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m tradeos.algo
python -m tradeos.orders
python -m tradeos.platform
python -m uvicorn tradeos.api:app --host 127.0.0.1
```
Open /algo for the historical report. /portfolio shows screening results. To reproduce from scratch move reports/algo to a backup first. The engine rejects revised processed history. V03.md and V02.md describe earlier modules.

## Forward simulation
In another terminal run python -m tradeos.monitor with the same environment. Stop with Ctrl+C. One writer only. Public CCXT access required. Alternatively docker compose --profile monitor up --build (untested). GET /api/monitor for poll health and account summaries. Inspect /api/accounts/demo/15m or /api/accounts/screened/1d for persistent ledgers. The offline report stays static. No remote host or service provisioned. Direct API access was blocked in the build environment. Monitor tests use mocked feeds.

Accounts start flat on the first successful poll per interval. Updates process subsequently received closed candles sequentially, including delayed catch-up. A signal at a close produces a simulated fill at the following bar open once that bar has closed. Session liquidation uses the UTC closing bar. No real-time fill guarantee. Synthetic fees and slippage total about 0.20% each side. Each timeframe and mode has its own 10,000 USDT simulation. Positions target 19.9% each with open-time trims, combined open exposure limited to 40%. Prices can drift between checks. A 5% peak drawdown at close blocks entries and exits next open. Actual drawdown may be larger. A halt persists. Pause the worker and back up monitor/ before starting any new experiment in a fresh directory.

Only crypto is wired into this loop. The separate Indian equities importer remains research-only. No API keys needed for the bundled report or demo. No tax, currency conversion, exchange minimum sizes or liquidity model.
