# TradeOS Elite v0.2 — UpDown research adapter
2026-12-30. Standalone read-only public connector inside the Elite branch (core v4.3 inherited from Elite v0.1, not later separately developed core releases). No authentication, key storage, order method, real-money execution, or external scheduler. All HTTP calls are GETs to documented market paths. Local benchmark is not the Elite trained model; insufficient overlapping trader labels and actual UpDown observations to train/validate that model.

## Run (Python 3.10+, standard library)
From TradeOS/updown:
- python -m unittest -v test_paper
- python replay.py # use frozen snapshot
- python direction.py # previous-round direction benchmark
- python collect.py # new snapshot of recent markets and anonymous tape; overwrites snapshot, copy first if preserving original
- python archive.py --cycles 120 --seconds 30 # bounded local archive, no background service
- python live_paper.py --cycles 120 --seconds 30 # bounded paper only, one hypothetical contract per ticker, no real orders
Archive and paper persistence use SQLite. Paper uses actual snapshot best asks from opposite-side bids, requires adequate depth, strict quote freshness <=10 seconds, both sides uncrossed, at least 15 seconds before close, no duplicate ticker. Assumes immediate one-contract fill of shown depth, not guaranteed; does not model latency, impact, quote cancellation, partial fills, fundability, currency conversion or taxes. Uses 0.095 * p * (1-p) assumed new-account taker fee; effective fee varies; no account queried. Settlement comes from the authoritative API result, not Binance proxy.
The archive records repeated REST market observations (including top-of-book fields if included), not a continuous order-book feed. Websocket integration is a future enhancement. A host must run the collector; this ZIP cannot run continuously by itself. No deployment performed.

## Data
Official https://docs.updown.fast/api/introduction.md and https://docs.updown.fast/api/markets.md
- Public snapshot returned 25 series, 18 open markets and 148 settled markets.
- 68 crypto rounds were requested individually for anonymous trades. All 68 histories returned, but only 9 actual trade prints; none early enough for the fixed 30%-of-window replay. No historical quote-level profitability conclusion.
- 59 previous-consecutive-round predictions, only using results published before fixed decision point: repeat previous direction 34/59 (57.63%); 5m 30/44 (68.18%); 15m 4/15 (26.67%); always-down 47/59 (79.66%). Regime imbalance and overlapping assets/rounds, tiny sample; no evidence of edge. No 60m pairs.
- 166 distinct observed markets persisted in first archive cycle (open + settled). Separate snapshot and live cycles are different timestamps.
- The market listing retains approximately one hour after settlement. Public trade tape does not publish trader account identity. Neither supports learning five years of profitable individual UpDown trades. Historical Elite Hyperliquid records remain in elite/ with their own limitations.
- Actual settlement uses series-specific reference data: crypto Chainlink 60-second TWAP, ties resolved Up per official rules, not Binance spot close. Keep recorded reference source and official outcome.
- Private research only; API terms restrict redistribution of market data. No data shared publicly.
- Docs: https://docs.updown.fast/api/rate-limits.md (20 requests/s IP; client throttles to 5/s and backs off 429), https://docs.updown.fast/api/authentication.md (practice environment unavailable during check).

- First live-paper cycle recorded 4 one-contract benchmark positions from genuine quotes, all pending settlement at the time of packaging. No performance claimed.
