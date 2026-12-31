from pathlib import Path
import pandas as pd
def render():
    root=Path('reports/ml')
    summary=pd.read_csv(root/'summary.csv')
    ledger=pd.read_csv(root/'closed.csv')
    out="""<!DOCTYPE html><html lang="en"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TradeOS | Entry filter</title>
<style>body{margin:auto;padding:20px;max-width:900px;color:#eaf2fb;background:#0b151e;font:15px/1.5 system-ui}b,summary{color:#6ce4bf}h1,h2{line-height:1.15}p,small,th{color:#b5c7d6}article{border:1px solid #2b4353;border-radius:14px;padding:16px;margin:18px 0;background:#132531}strong{font-size:26px}div{overflow:auto;max-height:340px}table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}td,th{padding:9px 5px;border-bottom:1px solid #334958;text-align:right}td:first-child,th:first-child{text-align:left}th{background:#132531;position:sticky;top:0}summary{cursor:pointer;padding:12px 0}meter{width:100%;height:18px}</style>
<b>TradeOS / 0.7 · Paper research</b><h1>Did the entry filter improve profitability?</h1>
<p>20 crypto assets in 10 fixed pairs · Three later 365-day tests · 29 Dec 2023 to 27 Dec 2026 UTC</p>
<article><strong>Keep in observation mode</strong><p>Both filtered samples lose money at double costs. Neither reached the 300-trade evidence target. Scores are uncalibrated. A score of 0.60 does not guarantee a 60% chance of winning.</p></article>"""
    for level in [.6,.5,0]:
        s=summary[summary.threshold==level].set_index('cost')
        a=s.loc[1]
        t=ledger[(ledger.threshold==level)&(ledger.cost==1)]
        label=f'Minimum score {level:.2f}' if level else 'No filter'
        out+=f"""<article><b>{label}</b><h2>{a.win_pct:.1f}% wins · {int(a.wins)} of {int(a.trades)} trades</h2><meter min="0" max="100" value="{a.win_pct}"></meter><small>Target 60% · Worst account drawdown {a.worst_dd:.2f}%</small><table><tr><th>Costs</th><th>Profit factor</th><th>USDT / trade</th><th>Mean return</th></tr>"""
        for k,v in s.iterrows():
            out+=f'<tr><td>{k}×</td><td>{v.profit_factor:.3f}</td><td>{v.avg_pnl:+.2f}</td><td>{v.mean_pct:+.3f}%</td></tr>'
        out+=f"""</table><p>Sum across separate simulations {t.pnl.sum():+.2f} USDT. Excluding the largest winner {t.pnl.sum()-t.pnl.max():+.2f} USDT.</p><details><summary>Explore completed trades at standard costs</summary><div><table><tr><th>Asset</th><th>Entry</th><th>Exit</th><th>Net USDT</th></tr>"""
        for x in t.sort_values('entry').itertuples():
            out+=f'<tr><td>{x.coin}</td><td>{x.entry}</td><td>{x.exit}</td><td>{x.pnl:+.2f}</td></tr>'
        out+='</table></div></details></article>'
    return out+"""<p>Every pair and window starts with 10,000 simulated USDT. Mean return includes inactive accounts. Totals are diagnostic sums across 30 accounts. Standard costs assume 0.15% fees plus 0.05% slippage each side. A 5% drawdown triggers next-open liquidation. Before tax and currency conversion. Historical results share market conditions and do not predict future returns.</p></html>"""
if __name__=='__main__': Path('reports/TradeOS_Filter.html').write_text(render())
