# Evidence-based migration priorities
These are statements from recovered historical reports, not new reruns or predictions. All historical returns are simulation results; currencies, fees, periods, account models and cohorts differ.

| Branch | Source | Key finding |
|---|---|---|
| v0.8 | standalone TradeOS_Handoff.md | 5m EMA 8/40 -4.72%, 50 trades; higher timeframe confirmation -4.84%, 65 trades; 3d EMA 3/8 +9.20%, 12 trades. Eight of nine halted. ML scores did not survive doubled costs. Proposed v0.9 is a plan, not verified release. |
| v1.1 / v1.3 | standalone TradeOS_v1.3_Verification.md | Prior reserve: +14.44%, 374 trades, 248 wins, 66.3%, PF 1.93, close-to-peak max DD 3.38%; doubled costs +11.88%, PF 1.74, DD 3.61%. Earlier conversation quoted DD 4.93% under a different metric; reconcile rather than conflate. Newer reserve +6.84%, doubled +4.74%. Retrospective and different account models. |
| v1.3 | same | SMA drawdown halt in all panels; breakout failed transfer. Seven focused tests passed; full suite 48 pass / 11 import errors, not green. Durable SQLite paper order layer is valuable. |
| v3.5 | TradeOS_v3.5.zip::TradeOS/v35/README.md | Combined -9.15% vs -14.93% baseline, DD 19.74%; protected +1.25% before halt; excluding three largest gains negative. All probability estimates worse than prior on Brier. |
| v4.0 | standalone TradeOS_Mobile.pdf | All runs lost: -12.20% base, -4.75% protected, -9.60% late, -19.55% doubled. 32,504 base signals, only 164 accepted. |
| v4.3 | TradeOS_v4.3.zip::TradeOS/v43/README.md and short_test.csv | Weekly short selection exploratory, reserve 46 assets shared dates and earlier research. Positive reserve not forward validation. Reproduce the complete cohort, including losing original panel. |
| v4.9 / v5 | TradeOS_daily_research_checkpoint_v5.0.zip::TradeOS/v44/v5/README.md | Original 3x historical run ended ₹35,411 from ₹10,000; same parameters on different panel ended ₹3,080 after second trade. Third panel also failed repeatable net income. Do not promote. |
| Dec 31 | TradeOS_daily_research_checkpoint_2026-12-31.zip::TradeOS/v44/intel/README.md | 22 event rows (18 crypto, 4 India), pending JTO observation through Jan 7 UTC, no complete forward day, no new forecast or early P&L. Event alignment experiment only; publication timing and causation uncertain. |
| Elite | TradeOS_Elite_v0.1.zip::TradeOS/elite/README.md | 69,798 unique fills; 974 completed round trips, 26 wallets; 588 positive after recorded fees, 386 nonpositive. No funding or account-equity reconciliation; not algorithm prediction accuracy. Short-horizon model tiny and Brier worse than prior. |
| Elite/UpDown v0.4 | TradeOS_Elite_UpDown_v0.4.zip::TradeOS/updown/RELEASE_v0.4.md | 345 ordinary matched positions in retrospective discovery sample; raw browser activity omitted, cannot fully reproduce from release. Hyperliquid earlier/later ranking not superior to alternatives; selection bias. |

Goal remains unproven. Prioritize reproducibility; never treat overlapping assets/windows as independent accounts.
