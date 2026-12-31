from .study import OUT,factor,pd
r=pd.read_csv(OUT/'results.csv')
s=pd.read_csv(OUT/'signals.csv').query('period=="test"').copy()
s['selected']=s.flow>0
s['gross_pct']=100*(s.atr_ratio-1)
s['net_pct']=100*(s.atr_ratio*factor('base')-1)
diag=s.groupby(['state','selected']).agg(signals=('time','size'),gross_pct=('gross_pct','mean'),net_pct=('net_pct','mean')).reset_index()
diag.to_csv(OUT/'regimes.csv',index=False)
def table(d):
    return '<div>'+d.to_html(index=False,border=0,na_rep='–',float_format=lambda x:f'{x:,.2f}')+'</div>'
base=r[r.cost=='base']
cols=['signals','n','win_pct','pf','dd_pct','return_pct','ending','halt']
def show(data,*keys):
    return table(data[list(keys)+cols])
html=f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>TradeOS 2.1 | BTC and transfer results</title>
<style>body{{max-width:1000px;margin:4% auto;padding:0 5%;font:16px/1.55 system-ui;color:#122d3c}}h1{{font-size:clamp(30px,5vw,48px);line-height:1.1}}h2{{margin:2em 0 .35em}}small{{color:#096460;font-weight:bold;letter-spacing:.08em}}div{{overflow:auto}}table{{border-collapse:collapse;font:14px monospace;width:100%}}th,td{{text-align:right;padding:9px}}th{{background:#153445;color:white}}tr:nth-child(even){{background:#eef5f5}}aside{{padding:20px;background:#fff0dd;border-left:4px solid #cf7224}}</style>
<small>TRADEOS 2.1 &nbsp; / &nbsp; 30 DEC 2026 &nbsp; / &nbsp; OFFLINE</small>
<h1>Dynamic exits reduced the BTC loss. The full model gave that gain back.</h1>
<aside><b>Keep v2.1 offline.</b> On the ₹10,000 simulation the combined model finished at ₹9,537.23, down ₹31.19 against v2.0. Even with free execution it lost ₹94.64. No tested base-cost BTC configuration passed the research targets.</aside>
<h2>BTC comparison · 1 Jan 2025 – 14 Jun 2026</h2>
The same 826 opportunities feed every variant. Signals count eligible setups after filtering, n counts non-overlapping trades before a halt. PF is gross winning P&amp;L divided by absolute losing P&amp;L after costs. DD is maximum marked drawdown.
{show(base.query('period=="test"'),'variant')}
<p><b>fixed</b> takes all available entries with a 2% stop and 5% target. <b>v2</b> uses the saved v2.0 filter and fixed exits. <b>atr</b> uses dynamic exits alone. <b>pooled</b> uses one model with volume. <b>price</b> uses two regime models without volume. <b>flow</b> is the full v2.1 system with separate models and volume. All new models use dynamic exits.</p>
<h2>Volume and market conditions</h2>
Volume features raised the regime models’ BTC profit factor from 0.19 to 0.44. Selected trending setups averaged about +0.20% before costs. Standard costs consumed that advantage. These are overlapping position returns, including opportunities after the halt.
{table(diag)}
<h2>Cost sensitivity · full BTC model</h2>
Fees and slippage in basis points per side are 0 and 0, 7.5 and 2.5, 15 and 5, then 30 and 10. Scores remain fixed. The halt changes the number of trades. Reduced costs are hypothetical.
{show(r.query('period=="test" and variant=="flow"'),'cost')}
<h2>Transfer to hourly execution</h2>
Each asset starts independently at ₹10,000. The first period matches the BTC test dates. Only LINK gained among the five transfer assets. The second period resets on 15 June and ends 28 December 2026. BTC serves as an hourly execution control. These rows cannot be added as a portfolio.
{show(base.query('period in ["transfer","extension"] and variant=="flow"').sort_values('period',ascending=False),'period','asset')}
<h2>Earlier BTC checks</h2>Validation covers 2023–24 with the frozen model. Annual walk-forward models train on eligible prior BTC history starting in 2018 and reset capital each year. Only 2024 finished positive.
{show(base.query('asset=="BTC15" and period!="test" and variant=="flow"'),'period')}
<h2>Research design and limits</h2>
<p>Each signal uses completed hourly bars. A trending regime requires absolute 72-hour price movement of at least 18% of the sum of absolute hourly moves. The stop distance equals twice ATR as a fraction of close, bounded at 1–4%. Targets are 2.5 times risk in trends and 1.5 times in ranges. Flow features include relative volume, buying share, six-hour and 24-hour imbalance, trade activity and signed volume relative to recent volume.</p>
<p>Random forests trained on 409 trend and 1,209 range BTC setups from 2018–22 predict position returns net of base costs. Positive predictions qualify. One long position uses 15% of equity at next open. Stops take priority on ambiguous bars. Positions expire after 48 hours. A 5% marked drawdown blocks entries after the current exit. The final 48 hours of each window exclude new entries.</p>
<p>BTC uses v2.0 cleaned data with 15-minute fills and complete execution paths. Excluding gaps can bias results. Transfer uses verified v1 hourly bars and flow data, with less precise intrabar fills. These histories overlap prior research. All results are retrospective. INR is a fixed scale. No taxes, order book, latency, minimum order sizes, leverage or live orders. Targets are 60% wins, profit factor 1.5, positive expectancy, drawdown below 15% and 300 trades.</p>"""
(OUT/'TradeOS_v2.1.html').write_text(html)
