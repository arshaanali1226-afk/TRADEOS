# TradeOS 0.6 | Daily rotation research
Open reports/TradeOS_Rotation.html offline. See DESIGN.md for the fixed protocol and reports/regimes.csv for every result. V04.md covers local installation on Python 3.12. Reproduce the study in the project directory:
```
python -m tradeos.regimes
python -m tradeos.regime_report
python -m unittest discover -s tests -v
python -m uvicorn tradeos.api:app --host 127.0.0.1
```
Open /rotation. The bundled narrative describes this fixed dataset. The daily BTC and ETH monitor includes regime_shadow in that asset order. No orders consume those signals. Continuous hosting remains offline. External inputs are Binance spot daily candles for ADA, LINK, LTC and BNB quoted in USDT. No credentials needed for replay.

Each pair has a separate simulated account. Signals use closed bars only. Ties stay in cash. Matched passive splits the single-position budget. Passive controls trim at open and do not rebalance upward while invested. Daily close drawdown can exceed the trigger before liquidation. Every window closes outstanding positions at its final close. Arithmetic mean across windows differs from continuous returns because accounts reset, including the risk halt. Prior rule FT001 is described in STRATEGIES.md. Historical observations are correlated. Results do not include taxes, FX or order book constraints. No Indian equity data was used.
