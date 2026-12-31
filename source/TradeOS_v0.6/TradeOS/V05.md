# TradeOS 0.5 | Strategy comparison
Open reports/TradeOS_Strategies.html. Full data in reports/strategy_windows.csv and reports/strategy_summary.csv. See V04.md for local setup. In the project directory with dependencies installed:
```
python -m tradeos.library_rules
python -m tradeos.comparison
python -m unittest discover -s tests -v
python -m uvicorn tradeos.api:app --host 127.0.0.1
```
Visit /strategies. The existing monitor calculates library_shadow for BTC and ETH in that order. Each boolean describes a research holding signal only. No changes to paper accounts, approval logic or live orders. Existing /algo is the previous EMA demo. See STRATEGIES.md for definitions.
