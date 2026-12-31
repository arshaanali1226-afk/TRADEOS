# TradeOS 0.2 • Private research
Open reports/TradeOS_Replay.html offline to explore the bundled historical simulation. Use a browser with JavaScript enabled. No credentials or network required for that file.

## Local service
From this directory, with Python 3.12 installed, run on Linux/macOS:
```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m tradeos.platform
python -m tradeos.api
python -m tradeos.lab
python -m uvicorn tradeos.api:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000/ or GET /api/snapshot. Keep local, no authentication. Docker alternative: docker compose up --build. Stop with docker compose down. Keep the research volume. Container build untested. Direct package versions pinned from the working environment, which included preinstalled packages. Fresh installation and transitive dependencies unverified.

## Scope
Data flow: Binance CSV → closed crypto bars before 2026-12-29 UTC → TA-Lib and Pandas TA Classic RSI/EMA/ATR Parquet columns → six original strategy replays per dataset → DuckDB ledger → JSON snapshot → FastAPI and offline HTML. Original rules use their own indicators. External columns are for comparison. Replay persists positions between batches. The state hash rejects historical revisions. Use a new state directory after rule or input changes. Use a single writer. The app does not submit orders.

Each book starts with 10,000 simulated USDT independently, no INR conversion. Fractional quantities, 25% allocation at entry, 15 bps fees and 5 bps slippage per side. Drawdown at 5% blocks new entries and exits at the next available open. Losses may exceed this level. Signals use completed bars. Daily trades can remain open, UTC intraday sessions flatten at the final close. Fill timestamps identify bars. No tax, liquidity, partial fills or exchange minimums. No consolidated portfolio.

reports/walkforward.csv uses daily data only. Three expanding windows per asset, a two-day label horizon with one bar excluded between training and evaluation. Optuna searches EMA 8/12/20 against 50 on training only. PurgedCV splits time and QuantStats computes drawdown. The reference simulator and VectorBT close at the last close for comparison. VectorBT has no drawdown halt in this comparison. Six matched results are a software check. Data already examined, no independent profitability claim. Earlier v0.1 results and dependency notes are archival. VectorBT has Commons Clause restrictions. Review upstream terms before redistribution.

## Optional integrations
- python -m tradeos.worker requests one batch of public Binance bars per source, continuing from bundled history. Re-run sequentially to catch up. TRADEOS_STATE=forward python -m uvicorn tradeos.api:app serves that snapshot. Refresh the page after each batch. This is delayed candle replay, with inherited historical positions and halts. No scheduler was enabled.
- tradeos.feeds.nse(key,start,end,interval) reads Upstox history with UPSTOX_ACCESS_TOKEN in the local environment. Keep secrets outside source control. Data adapter only. NSE calendar, corporate actions, charges and integer sizing remain pending. Do not feed equities to the crypto simulator.
- Optional Supabase backup requires supabase.sql in a separate private project, server-only TRADEOS_PROJECT_REF and TRADEOS_SERVICE_ROLE_JWT, then python -m tradeos.archive. Writes historical snapshots only. No migration or upload was run.
- CCXT and Upstox tested with mocks. No live network, hosted deployment or real brokerage testing. Qlib, SMC and GPT auto-generation deferred. Dashboard uses FastAPI and plain HTML.
