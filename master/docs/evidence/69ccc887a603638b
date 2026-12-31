# TradeOS high-payoff research batch

Paper-only experimental add-on to TradeOS v1.1. The working hypothesis was a deliberately low win rate near 20% combined with large gains relative to losses. The planned target was 5, 7 or 9 times the stop distance. No configuration is approved for deployment. Existing v1.1 models, settings and evidence are unchanged.

## Run

From the TradeOS root, using the existing pinned requirements:
```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m v12.batch develop
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m v12.batch evaluate
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m v12.wider
python -m unittest discover -s tests -v
```

This add-on uses v11 core and reserve parquet files. The new asset dataset in v12/data/reserved.parquet contains 123,930 four-hour candles for 17 additional assets, Binance spot market data. STORJ was excluded for missing history. See coverage.json and the SHA-256 receipt. Sample dates overlap previous market regimes. The new assets were excluded from rule selection but are not truly independent market conditions. All times UTC. Model uses closed-bar signals, next-open entries and OHLC stop/target fills with stop-first ambiguity handling, conditional open treatment, price-gap stops, transaction fees and slippage. The intrabar exit timestamp is known only to the four-hour bar. There is no guarantee of stop fills at the modeled prices. Exchange minimums are approximated at a 5 USDT floor and 10% buy buffer, lot increments, tick sizes and actual spread/liquidity are unmodeled. An illustrative 107 USDT balance represents ₹10,000 at 93.46 INR/USDT (rounded). Position fraction 6%; max 3 concurrent, long-only, no leverage. The 5% halt triggers at the close and sells at the next open. The lower-bound mark across all held lows within each bar can overstate realized drawdown due to different low timestamps and prior stop exits; it is a stress indicator only.

## Study results

54 initial rule configurations (1/2/3% stop, 5/7/9R target, six entry families, 7-day time cap) and 36 exploratory wider configurations (4/6% stop, 5/7/9R target, six entry families, 21-day holding cap). Every configuration was tested at standard and double costs. Five of 90 were positive at standard costs, zero at doubled costs. All results are recorded. None passed selection. The primary candidate is therefore absent. A diagnostic chosen mechanically before evaluation is breakout120_0.02_5, 2% stop and 10% target.

| Diagnostic panel | Trades | Wins | Win rate | Realized payoff | Return | Close DD |
|---|---:|---:|---:|---:|---:|---:|
| Development | 144 | 27 | 18.75% | 3.95 | −1.43% | 5.05% |
| Later core dates | 242 | 49 | 20.25% | 3.32 | −4.19% | 5.10% |
| Previously seen reserve | 67 | 6 | 8.96% | 4.12 | −5.00% | 5.02% |
| New reserve assets | 80 | 12 | 15.00% | 4.12 | −2.62% | 5.20% |

The later core diagnostic won 49/242, close to the user's 20% idea, but average net winners earned only 3.32 times the average net loss. With 20% wins the break-even payoff ratio is 4:1 after friction. A 1.5 profit factor at 20% wins requires 6:1 realized payoff. For illustration a 31.2% charge on each positive net simulated trade with no offset raises the break-even payoff ratio to about 5.81:1; this is not an actual Indian tax calculation. The simulator's tax proxy is arithmetic after the replay and does not change cash or fills. Positive and negative contributions are subject to actual taxes and currency effects which are not modeled.

On the core development data, the 2% stop/14% target trend-pullback variant achieved 27/134 wins (20.15%), average win/loss 4.74, +2.93% return at normal friction, −3.73% at double friction, and 25 consecutive losses. It was not selected or tested on holdouts. Wider-stop exploration is separate and development-only. No configuration survived stress.

## Output map

- development.csv / ranking.csv: initial study and pre-holdout selection.
- selection.json: no qualified strategy; diagnostic only.
- validation.csv: four panels and four scenarios per panel, including one-bar entry delay, doubled costs, and both. Panels and cost scenarios must not be pooled.
- wider.csv / wider_ranking.csv: second exploratory batch.
- trades.csv / equity.parquet: diagnostic ledgers and equity marks.
- TradeOS_HighPayoff_Report.html: standalone interactive report.
- tests.txt: local regression suite results.
