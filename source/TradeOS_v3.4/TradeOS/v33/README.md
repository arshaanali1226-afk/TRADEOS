# TradeOS 3.3 • Confirmation study
Run from TradeOS with the bundled v3.2 data and environment using python -m v33.run then python -m v33.attribution and python -m v33.verify.

## Decision
Keep experimental filters offline. On 57 assets from January 2025 through December 28 2026 the original full replay lost 2.01%. Two confirmations lost 10.01%, or 21.40% with double costs. Three confirmations lost 10.08%. Cash returned zero. Full paths ignore the safety halt for diagnosis. The protected two-vote path stopped at a 5.07% peak drawdown and returned −3.61%.

## Methods
Daily checks the sign of the last completed 10-day return. Flow checks whether taker buy volume exceeds half of total volume over three four-hour bars for longs, reversed for shorts. Levels require two distinct visits by prior lows for longs or highs for shorts within half a stop distance of current close over 55 bars. Vote needs two of three, strict needs all. Volume_vote uses relative volume ranking without adaptive scoring. Delay 1 adds one four-hour bar. Decisions.csv records vote only. Results and ledger cover all variants. The original Fibonacci and non-Fibonacci rules compete as before.

Attribution.csv groups the unchanged v3.2 trades by votes. The 95 rejected trades earned 249.98 units and the 210 retained trades lost 450.99 units. The new path also admits replacement trades and changes sizing. These groups are descriptive, with no evidence that reversing the rule will transfer.

One 10,000-unit account per simulation. Spot prices, synthetic shorts, 20 basis points each side plus one basis point per short bar. No real borrow, order book, funding or liquidation data. History overlaps prior research. See v32 for scoring and execution. No orders routed.
