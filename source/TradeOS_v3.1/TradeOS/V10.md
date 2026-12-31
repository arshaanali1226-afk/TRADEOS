# TradeOS 1.0 | Paper research release

Open **v1/results/TradeOS_v1_Report.html** in a browser. It works offline with JavaScript enabled. The tabs cover rule comparisons, 48 selectable accounts, their equity and trades, market depth, volume by price and model diagnostics. There is no trading endpoint. No account keys, subscription, remote deployment or deposit are needed.

## Decision

Keep the screened account in cash. No configuration passed. The test covers 29 December 2025 through 28 December 2026 UTC. All capital is simulated in USDT. The 10,000 USDT baseline makes percentages comparable across accounts. It does not convert a rupee budget into USDT.

| Model filter | Closed | Won | Win rate | Average return | Double costs |
|---|---:|---:|---:|---:|---:|
| None | 443 | 163 | 36.79% | −2.38% | −3.57% |
| LightGBM | 18 | 7 | 38.89% | −0.25% | −0.35% |
| XGBoost | 15 | 6 | 40.00% | −0.17% | −0.24% |
| Equal-weight score | 13 | 6 | 46.15% | −0.06% | −0.12% |

Each row combines 12 separate accounts. Trade counts are pooled and returns are simple account averages including idle cash. Runs share observations. The 792 ledger rows across both cost levels include repeated setups. They do not represent 792 independent trials. All unfiltered accounts reached their drawdown stop. A later exit may move the loss beyond 5%. The best combined account by net result, SOL/XRP BB-MACD, made 252.53 simulated USDT on just four trades. Eight of twelve combined accounts took no trades.

The constant forecast based on training win frequency had a lower Brier score than either learner in all three pairs. The combined AUC ranged from 0.484 to 0.531. These models show little ranking ability. Their score threshold is a filter, never a promise of the corresponding win rate.

## Reproduce

Tested with CPython 3.12 on Linux x86-64. Use a virtual environment and an OpenMP runtime such as libgomp1. Installation needs a package index. The study then runs offline from the project root.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m unittest discover -s tests -v
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m v1.run
python -m v1.watch
python -m v1.books
```

The tests check the included run. The coordinator rebuilds v1/results from frozen data and replaces the generated files after all stages succeed. Do not run concurrent writers. The Linux CPU-only XGBoost distribution is pinned. Numerical results on other builds may differ slightly. To view via HTTP, run `python -m uvicorn tradeos.api:app --host 127.0.0.1 --port 8000` and open http://127.0.0.1:8000/v1 or /api/v1. The older root dashboard has a separate bootstrap in V08.md and the earlier version notes.

## Workflow and evidence

The coordinator in v1/run.py delegates to deterministic Python workers. Data QA, tape reconciliation and liquidity checks run first. Signals produce candidate trades. LightGBM and XGBoost train concurrently and reload their saved models. The replay worker manages accounts. The risk reviewer applies the joint criteria and records the decision in run.json. There are no LLM calls, discretionary overrides or broker orders.

See v1/PROTOCOL.md for the study plan and v1/EVIDENCE.md for the named sources. The four rules are volatility-scaled EWMAC, BB-MACD, a 20-hour Donchian breakout and an 8/40 EMA crossover. All use a common long-only exit policy. Inputs include momentum at several horizons, completed 4h and daily changes, volatility, RSI, price bands and volume pressure. A 720-hour warmup precedes eligibility. The label is whether an isolated hypothetical trade would earn positive net profit. Training episodes can overlap. The simulation permits one position per asset. A trigger consumed while already held is skipped.

Fit on 4,607 settled episodes in BTC/ETH/SOL/XRP with a minimum 24-hour gap. The later year supplied 3,354 setups including two with incomplete outcomes excluded from classifier diagnostics. ADA and LINK were withheld from fitting. Earlier studies saw some of the same periods. Market selection, overlapping time windows and limited observations constrain inference. No changes to thresholds followed the test. The frozen models also scored 72 additional bars from 00:00 through 11:59 UTC on 29 December 2026. None of eight setups met the threshold. This is a scoring smoke test.

Risk sizing uses the smaller of 0.5% nominal risk to a two-ATR stop, 19.9% of account equity and remaining entry capacity under 40%. These are entry limits. Price drift, gaps and fees can produce larger losses. Orders use next-open estimates, with final liquidation at the last close. Taxes, queue priority, tick sizes, exchange minimums and changing spreads are outside the simulation.

## Market data and files

- v1/data holds 157,680 closed hourly Binance spot candles from 30 December 2023 to 28 December 2026 UTC, plus a matched volume table. Timestamps are Unix milliseconds. Prices and quote volumes are USDT. Base volume is in asset units. The importer checks hourly continuity, price consistency, duplicate timestamps and the 17,520 overlapping BTC/ETH candles against the previous five-minute aggregates. Earlier multi-timeframe CSVs remain in candles/csv.
- v1/results/daily_volume.csv includes taker buys, inferred taker sells, delta and cumulative delta per asset in base units. In Python use `from v1.datafeed import dataset, volumes` then `volumes(dataset())['BTC']` for aligned hourly OHLCV and flow.
- v1/data/books holds five snapshots per symbol with 100 bid and 100 ask levels, observed over roughly two minutes on 29 December. Request and receipt times are local capture times. depth.csv includes 5/20/100 level notional imbalance, largest displayed levels, spreads and static execution estimates. These snapshots cannot reconstruct historical liquidity or predict order cancellations.
- v1/data/tape covers 23:55–23:59 UTC on 28 December. Across six markets, 5,234 aggregate records reconcile to 19,596 underlying trades. volume_by_price.csv uses exact executed price and infers aggressor side from the buyer-maker flag. tape.csv gives the price with the most traded base volume. Neither the tape sample nor the depth snapshots entered historical features.
- v1/results includes training.parquet, scores.parquet, both fitted models, diagnostics.csv, all_runs.csv, summary.csv, trades.csv, equity.parquet, monthly_marks.csv, forward_sample.csv and checksums.json. Ledger cost is 1 or 2 for standard or doubled costs. Entry and exit indices are relative to the test window. Candidate indices are relative to the full data. Timestamps use UTC.
- For optional read-only collection on a network-enabled host, run `python -m v1.watch --refresh` for closed hourly extensions or `python -m v1.books --capture --rounds 10` for ten rounds roughly 30 seconds apart. Both use unauthenticated public Binance REST endpoints and write under forward/. They do not alter the frozen study. Availability depends on connectivity and venue access. No background process starts on installation.

## Maintenance

Regression fixes prevent infinite capital, string-valued trade signals, timezone-ambiguous Upstox candles, mismatched paper account state and a false cash status following a feed error. The pre-existing screened monitor stays in cash. Its separate EMA demo ledger and India adapter are not part of this study. New collection and testing should preserve the frozen baseline. Use a fresh forward period before reassessing any changed strategy.
