# TradeOS | Developer handoff

**29 December 2026 · Arshaan · v0.8 → proposed v0.9 · Research and paper trading only**

## Start here

Give the next developer or coding assistant this file and **TradeOS_v0.8.zip**. The archive contains the Python source, tests, prior reports and candles. **TradeOS_Candles.zip** is optional. Its extracted contents match the bundled candles directory. No exchange credentials are needed.

**First assignment** — Explain why adding hourly and daily agreement to the five-minute EMA 8/40 rule produced 65 completed trades versus 50 without it. Build a decision log and a controlled comparison that can distinguish rejected entries from extra exits, re-entries and differences in time before a risk halt. Keep the original replay reproducible.

Arshaan wants fewer low-quality trades, an evidence-based strategy library and a repeatable way to evaluate new strategies. The aspirational win rate is 60%. Judge progress by net results after costs, drawdown, turnover and uncertainty. No strategy has qualified for live trading. Keep credentials, real orders, paid services and hosted deployments outside this assignment.

## Reproduce the baseline

Extract a fresh copy. Run these commands from the extracted TradeOS directory in a POSIX shell with Python 3.12. LightGBM may require an OpenMP runtime such as libgomp1 on Debian. Keep the original archive unchanged because the importer and replay rewrite outputs.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p baseline
cp candles/replay.csv baseline/replay.csv
python -m unittest discover -s tests -v
python -m tradeos.candles
python -m tradeos.year_test
python - <<'PY'
import pandas as pd
a, b = [pd.read_csv(p) for p in ('baseline/replay.csv', 'candles/replay.csv')]
pd.testing.assert_frame_equal(a, b, check_exact=False, rtol=1e-8, atol=1e-8)
print('All nine baseline rows match')
PY
```

Stop and record any dependency or baseline mismatch before changing strategy logic. The saved test log reports 37 passing tests. This handoff checked the archive contents, test definitions, saved outputs, row counts and five-minute timestamp continuity. It did not reinstall the pinned stack or rerun the simulations. For an offline tour, open reports/TradeOS_Filter.html and reports/TradeOS_Rotation.html.

## What already exists

| Area | Start with | Current scope |
|---|---|---|
| Market data | tradeos/candles.py, candles/README.md, candles/inventory.csv | Rebuild aggregates, verify data, align completed bars and create state/year.duckdb |
| Replay | tradeos/year_test.py, tradeos/portfolio.py | Shared simulated account, target positions, fees, slippage, trims, flattening and drawdown halt |
| Strategy examples | STRATEGIES.md, tradeos/library_rules.py | Independent adaptations of Freqtrade 001/002 and SMA crossover rules. Framework behaviour differs from upstream |
| Daily rotation | DESIGN.md, tradeos/regimes.py | Both assets above 100-day averages, positive 30-day leader and controls |
| Entry model | ML_PROTOCOL.md, V07.md, tradeos/ml.py, reports/ml/ | LightGBM research with chronological windows, candidate predictions and closed trades |
| Local monitoring | tradeos/monitor.py, tradeos/api.py, V06.md, V07.md | Daily regime and ML shadow signals. No hosted service verified |

**Data boundaries.** The 14 research CSVs contain 228,908 rows across BTCUSDT and ETHUSDT. Each has 105,120 consecutive five-minute bars from 29 Dec 2025 through 28 Dec 2026 UTC. The other intervals overlap. Multi-day bars use a fixed 29 Dec 2026 00:00 UTC anchor. Monthly bars span Dec 2025 through Nov 2026. Preserve those boundaries and use inclusive close_time for availability. Daily ML research uses a separate, broader universe. Never pool these studies into one track record.

## Evidence to preserve

Saved results from candles/replay.csv. Each run starts with 10,000 simulated USDT shared between the two assets. Standard costs are 15 basis points of fees plus 5 of slippage per side. Signals use closed bars and execute at the next open. Intraday runs flatten at UTC day end. A 5% close-based drawdown triggers liquidation at the next open, so losses can exceed 5%.

| Rule | Trades | Wins | Net return | Max drawdown | Halted |
|---|---:|---:|---:|---:|---|
| 5m EMA 8/40 | 50 | 2 | −4.72% | 5.07% | Yes |
| Same with 1h and 1d agreement | 65 | 6 | −4.84% | 5.11% | Yes |
| 3d EMA 3/8 | 12 | 4 | +9.20% | 4.12% | No |

Eight of nine replays halted. The positive three-day result comes from only 12 trades. These are ingestion checks on previously inspected history. The separate reports/ml/summary.csv shows profit factors of 1.14 and 1.04 at scores 0.50 and 0.60 on 46 and 7 trades. Doubling costs lowered those figures to 0.97 and 0.84. Scores are uncalibrated. Neither threshold passed screening.

## Proposed v0.9 implementation

1. **Instrument the existing rule.** In year_test.replay the higher-timeframe condition modifies the entire desired holding state. Losing agreement can therefore cause an exit during an ongoing five-minute trend. Regaining it can allow re-entry. Check actual fills and first halt times before attributing any extra trades to this mechanism.
2. **Define a common candidate stream.** Give every uninterrupted five-minute bullish episode a stable ID per symbol. Record its start and end regardless of portfolio state. Log daily flattening, warm-up, unavailable higher bars, risk vetoes, trims and re-entry attempts separately. Preserve original execution order.
3. **Run controlled comparisons.** Reproduce the two original arms. Add paired episode-based controls with and without higher-timeframe approval at the first eligible entry only. In both new arms allow one entry per episode, reject carry-in signals until a fresh episode, and retain the same base exits and mandatory flattening. A rejected episode stays flat until the next episode. This isolates the gate from the one-entry rule.
4. **Write a local trade library.** Store run ID, data and configuration fingerprints, strategy version, symbol, episode ID, decision time, latest available input close times, feature snapshot, gate result, reason, risk state and intended action. Link fills by order ID. Put later outcomes in a separate table keyed by run, symbol and episode. Simulate rejected setups separately under identical costs and exits. Never include hypothetical P&L in account equity.
5. **Report the difference.** Show eligible episodes, rejects by reason, entries, re-entries, exposure time, turnover, costs, net expectancy per completed trade, return, max drawdown and first halt timestamp. Include a common-period comparison ending at the earliest halt alongside full runs. Repeat at double costs. State explicitly if the filter adds no measurable value.

### Acceptance checks

- Original tests pass and all nine archived replay rows reproduce within tolerance.
- Changing future bars cannot change an earlier decision. An incomplete hourly or daily candle cannot qualify an entry.
- Regression fixtures cover lost and restored agreement, UTC midnight, a rejected episode, a drawdown halt, warm-up and missing bars.
- One episode cannot open twice in either new arm. Trims do not count as new trades. Net closed P&L reconciles to the flat account balance.
- Identical inputs yield identical decision records and results. Logs contain no retrospective labels in feature fields.
- Deliver source changes, test output, run instructions, decision and outcome exports, comparison table and one traced example explaining the trade-count difference. A negative result is acceptable.

## Subsequent roadmap

**After v0.9** — Register the existing rules first. For external candidates record source URL, revision, licence, dependencies, differences from upstream and duplicate family. Review and isolate downloaded code. Keep a record of every attempted variant. No bulk third-party collection or automated importer is established by this snapshot.

**Validation** — Freeze hypotheses before testing fresh periods. Use chronological folds, exclude labels crossing train/test boundaries, keep an untouched final period, compare with cash and matched exposure, and account for repeated strategy selection. Stress execution delays and costs. Collect forward paper results before considering any production review. The earlier timelines were estimates only.

**Deferred ideas** — Similarity search, calibrated meta-labels, order flow, virtual strategy portfolios, adaptive allocation, evolutionary search and an AI research assistant. Add one at a time only if it improves an independently measured outcome. No automatic promotion to real-money execution.

## Prompt for the next session

> Continue TradeOS from the attached v0.8 archive and this handoff. Work locally in paper mode. Reproduce the saved baseline first, then implement the v0.9 comparison and decision library described above. Preserve the original rules. Explain the 50-versus-65 result from actual event traces. Return the updated project, reproducible tests and a concise evidence report. Separate verified findings from hypotheses. Do not deploy, connect trading credentials or place real orders.
