# TradeOS Elite Intelligence v0.1 — 2026-12-30

Research-only extension to the unchanged TradeOS v4.3 archive. No live orders, API keys, trading account or paid requester-pays downloads.

## Reproduce
Python 3.11+ with numpy, pandas, scikit-learn. Run from this directory:
- python -m unittest -v test_reconstruct
- python reconstruct.py
- python context.py (uses included market ZIPs; can query missing archives)
- python evaluate.py

To refresh data on a separate research copy, run collect.py then expand.py. Existing saved records are the point-in-time snapshot and should not be overwritten if reproducing this experiment. Raw JSON contains public pseudonymous wallet addresses, not identified persons. Do not join to personal identity data.

## Results and sources
- 48,901 leaderboard rows; 2,319 match initial filter; 12 requested, 8 nonempty. Lower-turnover cohort: 615 match, 30 requested. Exact filters and outcomes are in data/manifest*.json.
- 69,798 unique wallet/coin/tid fills. API response segments analyzed independently, not stitched across gaps. 974 completed round trips from 26 wallets; 588 positive after recorded execution fee, 386 nonpositive. April 2024–December 2026 (episode dates); not five years. No funding, transfer or reconciliation to account equity. Not all losses due to censorship, open positions, or excluded data. The ledger's net PnL is not deployable portfolio performance.
- 242 BTC/ETH/SOL episode entries matched to completed 5-minute Binance spot candles from 63 actual downloaded archives. 238 distinct asset/round events after deduplication; zero returns excluded per horizon. Settlement proxy starts at next full 5-minute boundary, no pre-entry candle leak. The latest data available is subject to exchange publication.
- Fixed chronological 70/30 split, purge train labels overlapping test. Train logistic regression on direction, aligned momentum, volatility, range, relative volume; threshold 0.6 fixed. Compare against copying direction and always-up baseline. Test-selected outcomes are 3/4 (5m), 9/17 (15m), 8/17 (60m), not robust. Probability Brier error worse than historical prior at all horizons. No deployable model.
- Actual UpDown price source, rules, fees, payout, legal eligibility and latency not verified. No live order path. Present-day trader selection leaks survival into retrospective periods. Test assets/events overlap temporally; no independence assumed. Historical fee-adjusted episode profitability does not imply short-horizon forecast skill. Funding not captured. Precision at tiny sample is uncertain. A winning position may have many fills; zero-start, continuity-verified, flat-end episodes are required. Position flips excluded. Some valid episodes cannot be recovered due to truncation, API ordering, unsupported fills or incomplete position histories.
- Public endpoint docs: https://hyperliquid.gitbook.io/Hyperliquid-docs/for-developers/api/info-endpoint (2000 per call, 10000 most recent fills only)
- Historical archive docs: https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data (requester pays fees; no purchase performed)
- Public market archive: https://github.com/binance/binance-public-data
- Public leaderboard: https://stats-data.hyperliquid.xyz/Mainnet/leaderboard
- UpDown listing: https://play.google.com/store/apps/details?id=fast.updown.app

## Next gate
Five-year *trader-level* records are unavailable from these sources as a complete corpus. Seek authorized records from other venues, or obtain a licensed archive under a cost cap. For Hyperliquid's available years, reconstruct complete chronological wallet histories, collect funding and historical leaderboard snapshots (or rank using past-only activity), exclude market makers and mixed strategy wallets, add wallet/time-held-out evaluation and compare to market-only predictors. Require independently forward-observed signals with realistic fee/payout data and comparable market source before considering simulated profitability. Keep live execution disabled.
