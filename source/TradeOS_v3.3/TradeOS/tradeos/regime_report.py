import pandas as pd
from pathlib import Path

def render():
    d=pd.read_csv('reports/regimes.csv')
    assert len(d)==384
    out="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>TradeOS • Rotation study</title>
<style>body{background:#0d1921;color:#eaf2f6;font:15px/1.55 system-ui;margin:24px auto;padding:0 16px;max-width:850px}article{background:#162833;border:1px solid #30444f;border-radius:16px;padding:18px;margin:18px 0}h1,h2{line-height:1.15}b,summary,.pos{color:#73e0c2}.neg{color:#ffa69b}p,small,th{color:#b4c6d0}table{width:100%;font-variant-numeric:tabular-nums;font-size:14px;border-collapse:collapse}th,td{text-align:right;padding:9px 5px;border-bottom:1px solid #30444f}th:first-child,td:first-child{text-align:left}summary{cursor:pointer;padding:10px 0}div{overflow:auto}strong{font-size:30px}h2{font-size:20px}</style>
<b>TradeOS / 0.6 · Daily crypto simulation</b><h1>Does rotating into the stronger asset help?</h1>
<article><small>Combined strategy · First-use assets</small><br><strong class="neg">−2.99%</strong> mean per 365-day window
<p>Two profitable windows out of ten. The strategy beat a passive pair with the same exposure budget twice. No strategy was activated.</p></article>
<p>At each close, both assets must be above their own 100-day average. Only the asset with the stronger positive 30-day return qualifies. The next open sets the simulated fill price.</p>
<h2>What happened without resets?</h2><p>Each account ran from 29 December 2021 through 27 December 2026. A 5% decline from peak account value stops entries and closes positions at the next open. Each account then stays in cash.</p>
<table><tr><th>Pair</th><th>Total return</th><th>Peak decline</th><th>Halted</th></tr>"""
    def pct(x): return f'<td class="{"pos" if x>0 else "neg" if x<0 else ""}">{x:+.2f}%</td>'
    for r in d[(d.rule=='Combined')&(d.cost==1)&(d.window=='continuous')].itertuples():
        out+=f'<tr><td>{r.pair}</td>'+pct(r.net_pct)+f'<td>{r.dd:.2f}%</td><td>{r.halt}</td></tr>'
    out+='</table><h2>Five separate 365-day runs per pair</h2><p>Each window restarts with 10,000 simulated USDT. Each group contains two pairs. The mean is an arithmetic average across ten runs.</p>'
    for new,title in [(True,'First use · ADA/LINK and LTC/BNB'),(False,'Previously viewed · BTC/ETH and SOL/XRP')]:
        out+='<article><h2>'+title+'</h2>'
        x=d[(d.pair.isin(['ADA/LINK','LTC/BNB'])==new)&(d.window!='continuous')]
        out+='<div><table><tr><th>Rule</th><th>Mean</th><th>Double costs</th><th>Positive</th><th>Halts</th></tr>'
        for k,g in x.groupby('rule',sort=False):
            a=g[g.cost==1]
            out+=f'<tr><td>{k}</td>'+pct(a.net_pct.mean())+pct(g[g.cost==2].net_pct.mean())+f'<td>{(a.net_pct>0).sum()}/10</td><td>{a.halt.sum()}/10</td></tr>'
        out+='</table></div><details><summary>Inspect the combined rule by start date</summary><div><table><tr><th>Pair</th><th>Start</th><th>Return</th><th>Entries</th><th>Halt</th></tr>'
        for r in x[(x.rule=='Combined')&(x.cost==1)].itertuples():
            out+=f'<tr><td>{r.pair}</td><td>{r.first}</td>'+pct(r.net_pct)+f'<td>{r.entries}</td><td>{r.halt}</td></tr>'
        out+='</table></div></details></article>'
    return out+"""<p>Matched passive targets 9.95% per asset. Combined targets 19.9% in one asset. Passive pair targets 19.9% per asset. The simulator trims excess holdings and applies the same halt to all rules. Costs assume 0.15% fees and 0.05% slippage per side before tax. No INR conversion. All pairs cover the same calendar periods. The new assets test transfer across assets, not future performance.</p></html>"""
if __name__=='__main__': Path('reports/TradeOS_Rotation.html').write_text(render())
