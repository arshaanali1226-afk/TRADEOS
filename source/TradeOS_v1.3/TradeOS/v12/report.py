"""Produce an offline results dashboard from the frozen CSV tables."""

from html import escape
import pandas as pd
from .batch import OUT


def table(df, formats=None, id=""):
    formats = formats or {}
    head = "".join(f"<th>{escape(str(c))}</th>" for c in df.columns)
    rows = []
    for r in df.itertuples(index=False, name=None):
        cells = "".join(
            f"<td>{escape(str(formats.get(k, lambda a: a)(v)))}</td>"
            for k, v in zip(df.columns, r)
        )
        rows.append("<tr>" + cells + "</tr>")
    return (
        f'<div class="scroll"><table id="{id}"><thead><tr>{head}</tr></thead><tbody>'
        + "".join(rows)
        + "</tbody></table></div>"
    )


def main():
    v = pd.read_csv(OUT / "validation.csv")
    a = pd.read_csv(OUT / "ranking.csv").assign(batch="7 days")
    b = pd.read_csv(OUT / "wider_ranking.csv").assign(batch="21 days")
    allr = pd.concat([a, b], ignore_index=True)

    def pct(x):
        return f"{100 * x:.2f}%"

    def signed(x):
        return f"{x:+.2f}%"

    f = {
        "Win rate": pct,
        "Profit factor": lambda x: f"{x:.2f}",
        "Payoff": lambda x: f"{x:.2f}",
        "Return": signed,
        "Double costs": signed,
        "Drawdown": pct,
        "Tax proxy INR": lambda x: f"{x * 10000 / 107:+,.0f}",
    }
    panel = v[(v.cost == 1) & (v.delay == 0)][
        [
            "panel",
            "trades",
            "wins",
            "win_rate",
            "payoff",
            "pf",
            "return_pct",
            "dd",
            "longest_loss_streak",
            "tax_proxy_net",
        ]
    ]
    panel.columns = [
        "Panel",
        "Trades",
        "Wins",
        "Win rate",
        "Payoff",
        "Profit factor",
        "Return",
        "Drawdown",
        "Loss streak",
        "Tax proxy INR",
    ]
    scenarios = v[
        [
            "panel",
            "cost",
            "delay",
            "trades",
            "win_rate",
            "payoff",
            "return_pct",
            "dd",
            "tax_proxy_net",
        ]
    ].copy()
    scenarios.columns = [
        "Panel",
        "Cost multiplier",
        "Delay bars",
        "Trades",
        "Win rate",
        "Payoff",
        "Return",
        "Drawdown",
        "Tax proxy INR",
    ]
    lead = allr[
        [
            "batch",
            "rule",
            "trades",
            "win_rate",
            "payoff",
            "return_pct",
            "return_pct_double",
            "dd",
            "longest_loss_streak",
            "tax_proxy_net",
        ]
    ].copy()
    lead.columns = [
        "Holding cap",
        "Rule",
        "Trades",
        "Win rate",
        "Payoff",
        "Return",
        "Double costs",
        "Drawdown",
        "Loss streak",
        "Tax proxy INR",
    ]
    lead = lead.sort_values("Return", ascending=False)
    selected = v[(v.panel == "later_core") & (v.cost == 1) & (v.delay == 0)].iloc[0]
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>TradeOS · High-payoff study</title>
<style>*{{box-sizing:border-box}}body{{margin:0;background:#f2f5f4;color:#172f32;font:15px/1.5 system-ui,sans-serif}}main,.wrap{{max-width:1180px;padding:24px 4%;margin:auto}}header{{background:#102e31;color:white}}header p{{color:#d1e2dd;max-width:80ch}}h1{{font-size:clamp(29px,4vw,43px);letter-spacing:-1.2px;line-height:1.1}}h2{{font-size:20px;margin:0 0 8px}}.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}.grid>div,section{{border:1px solid #dbe5df;border-radius:12px;background:white;padding:18px;margin-bottom:16px;min-width:0}}strong.big{{display:block;font-size:30px;letter-spacing:-1px}}small,.note{{color:#54706f}}.scroll{{overflow:auto;max-height:480px;margin-top:12px}}table{{border-collapse:collapse;width:100%;white-space:nowrap;text-align:right;font:13px/1.4 ui-monospace,monospace}}th,td{{padding:9px;border-bottom:1px solid #e0e9e5}}td:first-child,th:first-child{{text-align:left}}th{{position:sticky;top:0;background:#edf3ef}}.warning{{padding:12px 15px;border-left:4px solid #ad7135;background:#fff5e1}}input{{width:min(360px,100%);padding:9px;border:1px solid #c7d6d1;border-radius:6px;font:inherit}}@media(max-width:700px){{.grid{{grid-template-columns:1fr 1fr;gap:8px}}.grid>div,section{{padding:12px}}strong.big{{font-size:24px}}}}</style></head>
<body><header><div class="wrap"><small style="color:#a0c9be">TRADEOS / RESEARCH EXPERIMENT / PAPER ONLY</small><h1>One win in five, with bigger winners</h1><p>90 configurations, 180 development runs with cost stress, plus 16 diagnostic replays. No rule survived doubled costs. The existing v1.1 simulation remains unchanged.</p></div></header>
<main><div class="grid"><div><small>Configurations</small><strong class="big">90</strong>Six entry families</div><div><small>Positive at standard costs</small><strong class="big">5 / 90</strong>Development only</div><div><small>Positive at both costs</small><strong class="big">0 / 90</strong>No selection</div><div><small>Later core diagnostic</small><strong class="big">{pct(selected.win_rate)}</strong>{int(selected.wins)} of {int(selected.trades)} wins</div></div>
<section><h2>Why the payoff matters</h2><p>At 20% wins, the realized average gain must exceed four times the average loss to break even. A 1.5 profit factor needs 6:1. The diagnostic on later dates delivered only {selected.payoff:.2f}:1, despite a nominal 5:1 target.</p><p class="warning">The 2% stop and 14% target pullback produced 20.15% wins and +2.93% development return, then −3.73% at doubled costs. It endured 25 successive losses. No live promotion.</p></section>
<section><h2>Frozen diagnostic across markets</h2><p class="note">2% stop · 10% target · 7-day timeout. Each panel starts independently at 107 USDT. The later core dates overlap market-wide conditions with other panels. Tax proxy subtracts 31.2% of positive net trades at an illustrative INR conversion. It is not a tax calculation.</p>{table(panel, f)}</section>
<section><h2>Execution stress</h2><p class="note">A delay of one means one additional four-hour bar. Double cost means 30bp fee and 10bp slippage per side. All accounts are simulated independently.</p>{table(scenarios, f)}</section>
<section><h2>Every development configuration</h2><p class="note">Explore all attempts, including failures. Initial narrow-stop batch plus wider-stop research on development only. The wider batch has no holdout qualification.</p><input id="search" placeholder="Filter by strategy or holding cap" aria-label="Filter configurations">{table(lead, f, "all")}<p class="note" id="count">90 configurations</p></section>
<section><h2>Method and limitations</h2><p>17 new markets with 123,930 four-hour bars. STORJ excluded due to missing history. Long-only with 6% position allocation and three positions maximum. 5 USDT minimum order assumption and 10% entry buffer. Stop-first handling for ambiguous OHLC, gap-aware fills, next-open entries. No lot-size rounding or actual order-book reconstruction. No leverage and no order routing. Stops and 5% portfolio halt cannot guarantee maximum losses. All data are historical. Results do not establish future profitability.</p></section></main>
<script>const input=document.getElementById("search"),rows=[...document.querySelectorAll("#all tbody tr")];input.oninput=()=>{{let q=input.value.toLowerCase(),n=0;rows.forEach(r=>{{let ok=r.textContent.toLowerCase().includes(q);r.hidden=!ok;n+=ok}});document.getElementById("count").textContent=n+" configurations"}};</script></body></html>"""
    (OUT / "TradeOS_HighPayoff_Report.html").write_text(html)


if __name__ == "__main__":
    main()
