"""Exploratory wider stops on development only."""

import pandas as pd
from .batch import OUT, FAMILIES, Rule, dataset, signals, replay


def main():
    x = dataset()
    masks = signals(x)
    rows = []
    for family in FAMILIES:
        for stop in (0.04, 0.06):
            for ratio in (5, 7, 9):
                for cost in (1, 2):
                    r = Rule(family, stop, ratio)
                    info, _, _ = replay(
                        x, masks[family], r, "2022-04-01", "2025-01-01", cost, hold=126
                    )
                    rows.append(info)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "wider.csv", index=False)
    z = df[df.cost == 1].merge(
        df[df.cost == 2][["rule", "return_pct", "dd", "payoff"]],
        on="rule",
        suffixes=("", "_double"),
    )
    z["robust_pct"] = z[["return_pct", "return_pct_double"]].min(axis=1)
    z["eligible"] = (
        (z.trades >= 150)
        & z.win_rate.between(0.10, 0.35)
        & (z.payoff >= 3)
        & (z.dd <= 0.05)
        & (z.dd_double <= 0.05)
        & (z.robust_pct > 0)
    )
    z = z.sort_values(["robust_pct", "trades", "rule"], ascending=[False, False, True])
    z.to_csv(OUT / "wider_ranking.csv", index=False)
    print(
        z[
            [
                "rule",
                "trades",
                "win_rate",
                "payoff",
                "return_pct",
                "return_pct_double",
                "dd",
                "tax_proxy_net",
                "eligible",
            ]
        ]
        .head(12)
        .round(3)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
