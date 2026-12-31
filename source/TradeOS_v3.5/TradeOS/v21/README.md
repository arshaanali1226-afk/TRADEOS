# TradeOS 2.1
Open TradeOS_v2.1.html first. Run from TradeOS with the v2 environment plus pyarrow. The study reads the bundled verified v1 data and v2 caches. Load only trusted models and caches.

    python -m v21.study
    python -m unittest tests.test_swing tests.test_high_payoff tests.test_v13 tests.test_v1 v21.check
    python -m v21.report

results.csv contains all configurations. ledger.csv records trades with last_bar at the opening timestamp of the exit bar. signals.csv includes overlapping hypothetical outcomes and predictions. Join by asset, period and time. The variant flow is the full model. The columns ending in ratio, last and why are outcomes and must never be used as predictors. models.joblib contains the five frozen BTC forests. The study has no broker connection. Earlier project files are preserved.
