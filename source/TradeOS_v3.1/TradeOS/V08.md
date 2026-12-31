# TradeOS 0.8 | One-year market data
See candles/README.md for exact periods, assumptions and verification. The 14 OHLCV files in candles/csv are ready for testing. See candles/replay.csv for nine initial checks. V07.md documents the existing model, which remains unchanged.
From the project root using Python 3.12 with requirements.txt installed:
```
python -m tradeos.candles
python -m tradeos.year_test
python -m unittest discover -s tests -v
```
The importer rebuilds the aggregated CSVs and writes the 14 tables into state/year.duckdb. Table names are BTCUSDT_5m, ETHUSDT_1h, etc., with month instead of 1M. Query in timestamp order. The database is regenerated locally. Prior datasets remain separate. No live broker, remote database or hosted service is required.
