"""Two independent classifier workers. Both consume the same purged data contract."""

import numpy as np
import lightgbm as lgb
import xgboost as xgb
from .signals import INPUTS


def predict(name, folder, x):
    if name == "LightGBM":
        model = lgb.Booster(model_file=str(folder / "lightgbm.txt"))
        return model.predict(x[INPUTS], num_threads=1)
    if name == "XGBoost":
        model = xgb.XGBClassifier(n_jobs=1)
        model.load_model(folder / "xgboost.ubj")
        return model.predict_proba(x[INPUTS])[:, 1]
    raise ValueError(name)


def fit(name, train, unseen, folder):
    options = dict(
        n_estimators=100, max_depth=3, learning_rate=0.05, random_state=17, n_jobs=1
    )
    if name == "LightGBM":
        m = lgb.LGBMClassifier(
            **options,
            num_leaves=8,
            verbosity=-1,
            deterministic=True,
            force_col_wise=True,
        )
    elif name == "XGBoost":
        m = xgb.XGBClassifier(**options, tree_method="hist")
    else:
        raise ValueError(name)
    if train.net.isna().any():
        raise ValueError("Unsettled training label")
    m.fit(train[INPUTS], (train.net > 0).astype(int))
    if name == "LightGBM":
        m.booster_.save_model(str(folder / "lightgbm.txt"))
    else:
        m.save_model(folder / "xgboost.ubj")
    out = predict(name, folder, unseen)
    np.testing.assert_allclose(m.predict_proba(unseen[INPUTS])[:, 1], out, atol=1e-7)
    if not np.isfinite(out).all() or np.any((out < 0) | (out > 1)):
        raise ValueError("Invalid scores")
    return out, dict(zip(INPUTS, map(float, m.feature_importances_)))
