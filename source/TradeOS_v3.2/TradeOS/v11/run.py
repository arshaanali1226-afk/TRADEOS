"""Reproduce the two studies locally. Frozen candidates never change during execution."""

import argparse
import json
import subprocess
import sys
from .data import ROOT
from .paper import sample, forward
from .report import make


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "--full",
        action="store_true",
        help="also rebuild the historical audit and development comparisons",
    )
    args = p.parse_args()
    jobs = ["audit", "swing", "candidates"] if args.full else []
    for job in jobs + ["checks", "intrabar"]:
        subprocess.run(
            [sys.executable, "-m", "v11." + job], check=True, cwd=ROOT.parent
        )
    (ROOT / "results/forward_sample.json").write_text(
        json.dumps(forward(sample()), indent=2, allow_nan=False) + "\n"
    )
    make()
    print(ROOT / "results/TradeOS_v1.1_Report.html")


if __name__ == "__main__":
    main()
