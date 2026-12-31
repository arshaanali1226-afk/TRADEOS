# TradeOS 1.1 | Four-hour selloff study and bot review

Open **v11/results/TradeOS_v1.1_Report.html** in a browser with JavaScript. The dashboard works offline. Use the Trades tab for every fill pair and the Bot review tab for the earlier 50 versus 65 discrepancy. V10.md and the v1/ directory preserve the previous release and its order-book tools.

## Decision

Promising enough for a prospective paper trial. The account remains paper only. Live orders, private keys and automatic promotion are absent. The study uses 10,000 simulated USDT. It does not validate execution on ₹10,000. A 1.5% stake would be ₹150 before conversion or fees, and actual venue order minimums may prevent those orders. Do not treat the test as a promised return or a quote for a real order.

The protocol in v11/PROTOCOL.md was recorded before importing the reserved sample into the evaluation. Sixty rule variants and three combinations were compared on 20 development assets. Three selected components make one shared portfolio. Its development run had 742 closed trades, 64.6% wins and 23.37% total return over April 2022 through December 2026. This development result reflects selection. Keep it separate from the result below.

## Reserved markets

Twenty other USDT spot markets were excluded from selection. All 20 supplied complete histories. One account ran continuously from January 1, 2024 through December 28, 2026 UTC. Its 374 trades included 248 winners and 126 losses, with profit factor 1.93, mean net 3.86 USDT and total net 1,443.56 USDT after fees and slippage. Standard costs are 15 basis points of fees plus 5 basis points of slippage each side.

| Scenario | Trades | Wins | Net return | Four-hour drawdown |
|---|---:|---:|---:|---:|
| Standard | 374 | 248 | +14.44% | 3.38% |
| Double costs | 374 | 244 | +11.88% | 3.61% |
| Enter four hours later | 379 | 256 | +13.37% | 3.31% |
| Both | 379 | 251 | +10.79% | 3.43% |

- Annualized return was 4.61%. Calendar returns were +5.75%, +6.18%, and +1.92% through Dec 28, respectively. Cash earned 0%. Average invested exposure was 0.90%. A frictionless equal-weight basket rebalanced every four hours at that average exposure returned −0.24%. This descriptive comparator uses the measured average exposure.
- The historical screen passed. The separate 15-minute check observed 4.93% peak-to-trough drawdown, near the 5% halt. A stress mark using the lows of all holdings within the same four-hour bar reached 4.99% relative to prior closing peaks. Those lows need not occur simultaneously. A gap can exceed the halt level.
- 374 trades came from 126 dates across 85 active weeks. Resampling 157 calendar blocks of up to seven days from Jan 1, including inactive weeks, 10,000 times with seed 17 yields a 95% percentile win-rate interval of 56.1–75.5%. This diagnostic treats weeks as exchangeable. It cannot remove all serial dependence or selection effects. A sustainable 60% win rate remains uncertain.
- Net contribution remained +679.96 USDT after removing the five best entry weeks and +585.37 after removing the five best entry dates. Seventeen markets contributed positive net P&L. Removing the best market left +1,278.19. These subtractions hold other stakes fixed.
- The reserve assets share dates, broad market conditions and selloffs with the development group. Availability of complete histories can favor surviving assets. Forward performance, taxes, exchange minimums, liquidity during crashes, real spread and settlement precision remain open. A modeled order reached roughly 7% of its 15-minute candle's traded volume. No historical order-book depth was fabricated.

## Implementation

The rules in v11/candidates.py use completed four-hour bars. The volatility input is the previous 42-return sample standard deviation clipped to 1.2% through 5%. Relative volume uses the preceding 42 bars. A qualifying market needs median four-hour quote turnover of at least 300,000 USDT and median trade count at least 200 over 42 bars. Only new signal edges are eligible. When signals coincide the first matching setup in this list takes priority.

1. **Deep selloff** requires a decline greater than 16% over six bars, a negative last bar and relative volume of at least 1.5. Exit at +6%, −12% or after 42 bars.
2. **Volume shock** requires a decline greater than 4.5 times the volatility estimate and relative volume of at least 2. Exit after 18 bars. There is no per-position stop for this component.
3. **Trend pullback** requires a fall greater than 2.5 times the volatility estimate, positive seven-day change and the last completed daily close above its 60-day average. Exit at +4%, −8% or after 18 bars.

Thresholds are evaluated at closes against slipped entry prices. Orders execute at the next open. Exits precede entries. Each entry uses 1.5% of account value including fees. One position per asset, ten total, fixed symbol ordering and no borrowing. Weights may drift. The portfolio halts at 5% drawdown on four-hour closes, liquidates at the next open and stays flat. Ending positions close at the final mark for historical tests. The prospective paper account preserves open positions. The old ML models were not used to select trades.

## Bot review

The requested handoff was implemented as an independent comparison in v11/audit.py. All nine archived rows reproduced within 1e-8. The original account entered 47 fresh bullish episodes plus three repeat entries and halted January 1, 2026. Full agreement required 40 daily bars, bought on March 17, and halted April 15. It entered 55 fresh episodes, joined seven in progress, and repeated three. No exits were caused solely by lost agreement. The 15 additional trades reflect 8 more fresh entries plus 7 late first entries over a different active period.

BTCUSDT episode 418 started on March 16 at 20:34:59.999 UTC with a negative daily filter. The filter turned positive at the day boundary. The original rule bought at 00:05 on March 17, trimmed twice, then exited at 03:15. The new entry-only control rejected the episode throughout.

Results include full runs, the common window through the first halt, runs after daily warm-up, and a descriptive matched start at the first possible agreement signal on March 17. During the last shared window, ending March 19 at 17:34:59.999, a one-entry rule took 34 trades. The entry-only gate rejected 22 and took 12. Both won zero. All comparisons were repeated at doubled costs. Isolated rejected trades were separately simulated at standard and double costs and never credited to an account.

## Reproduction

Tested with Linux x86-64, Python 3.12, libgomp1 and the pinned requirements. From the extracted TradeOS root run the following.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m v11.run
python -m v11.paper
```

Use `python -m v11.run --full` to rebuild the five-minute audit and all development comparisons too. It takes longer. All calculations work offline after installation. A rerun overwrites generated result files. Run one writer at a time. The report is also available at /v1.1 and JSON at /api/v1.1 when serving locally with `python -m uvicorn tradeos.api:app --host 127.0.0.1 --port 8000`.

The frozen forward replay covers 60 four-hour bars across 20 markets from midnight to noon UTC on December 29, 2026. It found no entries. The optional command `python -m v11.paper --refresh` requests public Binance spot candles from that anchor, rejects incomplete history or revisions, and reconstructs a separate paper account under forward/v11. Run only on an internet-enabled host where this endpoint is available. A failed refresh leaves the last successful snapshot in place. Check last_closed_ms before using it. No scheduler, deployment or private account connection was started.

## Data and output map

- v11/core.parquet and reserve.parquet contain 364,560 four-hour bars across 40 markets, plus separate checksum files. Source is public Binance spot market data. Sample dates are UTC milliseconds. The development data starts in January 2022. Reserve warm-up starts September 2023. The separate daily.parquet file matches the 24,300 reserved market-days. The checks use exchange records from the same provider.
- v11/intrabar.parquet contains 63,258 unique 15-minute observations covering the 374 standard trades plus the next prices needed to reprice both sides 15 minutes later. This is a targeted audit of fills and marks. It cannot train an unbiased historical model. The shifted trades retained +1,281.63 USDT at the original stakes.
- v11/results contains development.csv, combinations.csv, stress.csv, years.csv, equity.csv, portfolio_ledger.csv, findings.json, entry_days.csv, execution_check.csv and intrabar.json. The four scenarios share setups. Never combine their trades into one track record.
- In the earlier strategy audit, audit.csv contains run fingerprints and summary metrics. decisions.parquet holds only information available at the decision time, orders.csv contains fills, outcomes.csv holds realized results, and rejected.csv holds separate hypothetical trades. Match on run, symbol and episode, and on order_id for the individual execution. Bar indices are relative to each comparison window. Use UTC timestamps across windows.
