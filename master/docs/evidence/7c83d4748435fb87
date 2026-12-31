# TradeOS 4.1 | Offline research
Decision: keep in cash for deployment. The experimental switch rule trailed monthly BTC over the full sample, and recent results depend heavily on timing. No trading integration. This self-contained research folder can sit alongside v4. No v4 policy was overwritten.

From the directory containing v41, use Python 3 with numpy and pandas. Run in order
    python -m v41.weekly
    python -m v41.spot
    python -m v41.hedge
    python -m v41.verify
    python -m v41.continuous

## Reading the evidence
continuous.csv is the unbroken account. Use days 200 and rebalance_day 1. The 11 common assets gained 30.84% cumulatively on 10,000 units, compared with 57.81% in btc.csv for rebalancing 15% into BTC monthly. Max drawdown uses UTC daily opens. It misses intraday extremes. The recent subset starts flat and lost 0.65%. The 11 assets were selected by data availability across both archives, introducing survivorship bias. The benchmark and switch differ in average exposure and short risk.

sensitivity.csv and switch.csv reset accounts in each window. Earlier means 2022–23. Recent means 2025 through Dec 28 2026. Historical panels use 12 assets through 2024, recent uses 57. The switch uses 15% BTC if above the 200-day mean, otherwise 7.5% gross short spread equally over non-BTC names at or below their own mean, or cash if none. Signals use the daily close two dates before the first UTC open of each month. Positions drift until the next rebalance. Skip insufficient history. Simulated short carry 0.06% per day plus 0.20% on absolute traded value on either side. Cost 2 doubles both. No actual borrow, funding, margin calls or liquidity model. Sensitivities vary the mean over 150/200/250 and days 1/8/15/22. verify.py independently reconciles switch returns and drawdowns with hedge.py for both discovery panels.

results.csv, weekly.csv and models.csv are the six weekly diagnostics including an expanding ridge fit. Full round trips every week, net of costs. spot_results.csv and hedge_results.csv test monthly changes charged only on turnover plus applicable short carry. Hold means monthly constant weight. Late delays by one day. Some single-asset variants are duplicates. The switch rule is deterministic. The trained weekly model failed. This was an exploratory search on reused data, including overlapping opportunities. 2020–21 and 2024 were checked after selecting the rule. No untouched forward test or live orders.

Data folder contains Binance spot USDT daily open timestamp in Unix milliseconds, open and close, obtained using public klines for 2019–24. BCH and LINK have partial 2019 warmup. Recent compressed daily panels are aggregated from TradeOS v3.5 four-hour history. The two panels are spliced at Jan 2025 for the continuous comparison.
