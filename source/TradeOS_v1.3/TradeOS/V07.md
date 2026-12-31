# TradeOS 0.7 | LightGBM entry filter
Open reports/TradeOS_Filter.html offline. ML_PROTOCOL.md records the design before additional data retrieval. The prior modules are documented in V06.md and earlier guides. Python 3.12 with dependencies in requirements.txt and an OpenMP runtime (libgomp1 on Debian) is needed for retraining.
```
python -m pip install -r requirements.txt
python -m tradeos.ml
python -m tradeos.ml_report
python -m unittest discover -s tests -v
python -m uvicorn tradeos.api:app --host 127.0.0.1
```
Open /filter. No live execution. The optional existing monitor includes ml_shadow for new BTC/ETH daily signals only. It uses a final model trained after evaluation on all completed history. Run only on trusted files. No hosted deployment or Docker verification. Earlier screened and demo accounts remain separate.

## Design
2,000 daily Binance spot bars per asset through 27 Dec 2026 UTC. 12 additional assets in ml_data plus eight earlier assets. Selection requires complete histories and introduces survivorship bias. Ten separate pairs with correlated market exposure. Combined rule requires both assets above their own 100-day SMA and selects the single positive leader over 30 days. Score only at start of a new signal episode. Rejected episodes stay flat until the next signal. Each 365-day fold starts flat and ignores carry-in signals across all arms. This explains the different baseline count from prior studies.

LightGBM with fixed parameters, 11 trailing price/volume features including daily range as a proxy, no order-book liquidity. Labels use one unit at the next open after entry and exit signals after standard costs. This proxy omits trims, halts and window liquidation. Actual testing uses the portfolio simulator including those effects. Only labels completed strictly before each fold are used for training. No random shuffle or threshold tuning. Features are known at signal close. The 0.60 score is uncalibrated. External history was used in earlier folds to train subsequent models. These are time-separated historical tests, not prospective evidence.

## Outputs
reports/ml/predictions.csv contains candidate-level diagnostics including retrospective labels, separate from input features. windows.csv contains all 180 account simulations. closed.csv aggregates partial sales and fees. summary.csv includes profit factor, mean net USDT per completed trade and equal-weight arithmetic return across 30 independent 10,000 USDT simulations per arm. No pooled portfolio or INR conversion. Each pair invests up to about 20% at entry and trims exposure at opens. The 5% drawdown trigger exits next open, so losses can exceed it. End-of-fold positions sell at the final close. Standard assumed fees 15 bps and slippage 5 bps per side. Stress test doubles both and recalculates halts. No tax or liquidity constraints. Removing the largest winner is an arithmetic sensitivity check. Neither threshold passes the screening targets. No strategies approved.
