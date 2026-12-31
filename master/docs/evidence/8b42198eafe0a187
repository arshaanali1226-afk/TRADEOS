# Initial research report (illustrative, not investment advice)
- Six candidate rules and two controls across four BTC/ETH datasets, three chronological splits: 96 evaluations.
- Six unit tests passed, including causal next-bar execution, prefix invariance, fees, notional limits, data validation, and simulated halt.
- Holdout summary (return percentages, after assumed execution friction, before tax):

| Dataset | Highest candidate return | Candidate |
|---|---:|---|
| BTCUSDT 15m | -0.0924% | RSI reversion |
| BTCUSDT daily | -0.4249% | EMA trend |
| ETHUSDT 15m | +0.0416% | EMA trend |
| ETHUSDT daily | -0.9265% | EMA trend |

Cash returned 0% in all windows. ETH intraday's positive result was from four simulated trades over ~2.5 days and is not evidence of an edge. These are descriptive comparisons, not recommendations or a selection rule.
No candidate has been approved for live deployment. The 15m data are too short, the assets are correlated, and the model does not include taxes or a calibrated actual fee schedule.
