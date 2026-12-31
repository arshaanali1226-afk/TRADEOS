from pathlib import Path
import pandas as pd
def render():
    df=pd.read_csv('reports/strategy_windows.csv')
    html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TradeOS • Strategy comparison</title>
<style>body{max-width:900px;margin:auto;padding:18px;background:#101b24;color:#edf6fa;font:15px/1.5 system-ui}article{background:#1a2b38;border-radius:16px;padding:16px;margin:18px 0}h1,h2{line-height:1.2;margin:10px 0}p,small,th{color:#bbced8}table{font:14px system-ui;font-variant-numeric:tabular-nums;width:100%;border-collapse:collapse}td,th{text-align:right;padding:10px 4px;border-bottom:1px solid #314758}td:first-child,th:first-child{text-align:left}b,summary,.gain{color:#83e2bf}.loss{color:#ffac98}summary{cursor:pointer;padding:14px 0}div{overflow-x:auto}a{color:#83e2bf}</style>
<b>TradeOS / 0.5 · Historical simulation</b><h1>How the library rules performed</h1>
<p>Three independent windows per market and timeframe. Mean returns include assumed trading costs and exclude taxes. No rule was promoted.</p>
<article><b>Why the daily BTC and ETH result needs caution</b><p>Two entries in the earliest window account for the largest gain. The Heikin-Ashi rule hit the 5% drawdown halt in all three windows and averaged a loss on SOL and XRP.</p></article>"""
    for (pair,it),g in df.groupby(['pair','interval'],sort=False):
        html+=f'<article><h2>{pair.replace(" "," + ")} · {it}</h2><small>UTC · {g["first"].min()[:10]} to {g["last"].max()[:10]}</small><div><table><tr><th>Rule</th><th>Mean</th><th>Entries</th><th>Halts</th><th>Worst drawdown</th></tr>'
        for name,x in g.groupby('rule',sort=False):
            avg=x.net_pct.mean()
            style='gain' if avg>0 else 'loss' if avg<0 else ''
            html+=f'<tr><td>{name}</td><td class="{style}">{avg:.2f}%</td><td>{x.entries.sum()}</td><td>{x.halt.sum()}/3</td><td>{x.drawdown_pct.max():.2f}%</td></tr>'
        html+='</table></div><details><summary>Inspect each window</summary><div><table><tr><th>Rule</th><th>Start UTC</th><th>Return</th><th>Fills</th><th>Halt</th></tr>'
        for r in g.itertuples():
            html+=f'<tr><td>{r.rule}</td><td>{r.first[:10]}</td><td>{r.net_pct:.2f}%</td><td>{r.fills}</td><td>{"Yes" if r.halt else "No"}</td></tr>'
        html+='</table></div></details></article>'
    return html+"""<p>FT001 and FT002 adapt Freqtrade entry and exit examples. SMA adapts Backtesting.py. Long-only, next-open fills, up to 40% exposure at opens, 0.20% assumed friction per side, UTC intraday flattening. Passive capped applies the same risk controls. Each window starts with 10,000 hypothetical USDT. Returns are unannualised. Zero entries means no trading evidence.</p></html>"""
if __name__=='__main__': Path('reports/TradeOS_Strategies.html').write_text(render())
