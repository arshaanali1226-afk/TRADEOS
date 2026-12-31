from .swing import Spec, combine, trailing, replay, ROOT
from .data import dataset
import pandas as pd

P = Spec("panic", 0.16, 42, 0.06, 0.12)
S = Spec("shock", 4.5, 18, 0, 0)
T = Spec("pullback", 2.5, 18, 0.04, 0.08)


def candidates():
    return {
        "shock": (S,),
        "panic": (P,),
        "pullback": (T,),
        "capitulation": (P, S),
        "mixed": (P, S, T),
        "hybrid": (P, T),
    }


if __name__ == "__main__":
    x = dataset()
    f = trailing(x)
    rows = []
    for name, rules in candidates().items():
        mask = combine(x, f, rules)
        for cost, delay in ((1, 0), (2, 0), (1, 1)):
            r = replay(x, rules, mask, "2022-04-01", "2026-12-29", cost, delay)[0]
            rows.append(dict(code=name, cost=cost, delay=delay, **r))
    tab = pd.DataFrame(rows)
    tab.to_csv(ROOT / "results/combinations.csv", index=False)
    print(
        tab.drop(columns=["name", "fees", "exposure", "mean"])
        .round(3)
        .to_string(index=False)
    )
