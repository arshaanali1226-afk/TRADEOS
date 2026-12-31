import json
from pathlib import Path
def render():
    docs=json.loads(Path('reports/portfolio.json').read_text())
    html='''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TradeOS | Portfolio review</title>
<style>body{background:#0c1821;color:#f3faf7;font:15px/1.5 system-ui;margin:auto;padding:20px;max-width:860px}article{padding:18px;background:#142832;border-radius:16px;margin:18px 0}b{color:#78e6c4}small,p{color:#b1c5cf}table{width:100%;font-size:13px}td,th{padding:7px 0;text-align:right;border-bottom:1px solid #30505a}td:first-child,th:first-child{text-align:left}summary{cursor:pointer;color:#78e6c4}h1,h2{line-height:1.2}svg{width:100%}</style><b>TradeOS / 0.3</b><h1>BTC + ETH portfolio review</h1><p>Historical simulation · No orders · 10,000 simulated USDT per timeframe</p>'''
    for d in docs:
        r=d['result']
        a=r['curve']
        lo,hi=min(a),max(a)
        points=' '.join(f'{i*680/(len(a)-1):.2f},{145-(v-lo)*135/(hi-lo or 1):.2f}' for i,v in enumerate(a))
        n=sum(x['eligible'] for x in d['rules'])
        html+=f"""<article><small>{d['bars']:,} bars per asset · {d['interval']}</small><h2>{n} of 16 rules passed</h2><b>Diagnostic replay · {d['name']}</b><p>Final window return {r['change']:+.2f}% · Drawdown {r['dd']:.2%} · {len(r['fills'])} fills</p><svg viewBox="0 0 680 155"><polyline fill="none" stroke="#78e6c4" stroke-width="2" points="{points}"/></svg><p>Account range {lo:,.2f} to {hi:,.2f} USDT</p><details><summary>Compare all 16 rules</summary><table><tr><th>Rule</th><th>Train</th><th>Validation</th></tr>"""
        for x in sorted(d['rules'],key=lambda x:-x['validation']):
            html+=f"<tr><td>{x['name']}</td><td>{x['train']:+.2f}%</td><td>{x['validation']:+.2f}%</td></tr>"
        html+='</table></details></article>'
    return html+'''<p>Each rule must produce fills and avoid the 5% drawdown halt in both training and validation. When none pass, the chart shows the highest validation return for diagnosis only. Results use a 60/20/20 time split and assumed fees and slippage of 0.20% per side. The last window overlaps previously examined data. No taxes or currency conversion included.</p>'''
if __name__=='__main__': Path('reports/TradeOS_Portfolio.html').write_text(render())
