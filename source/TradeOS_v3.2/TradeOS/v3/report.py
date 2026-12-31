from .study import OUT,pd
def read(k): return pd.read_csv(OUT/(k+'.csv'))
def tab(g):
    return '<div>'+g.to_html(index=False,border=0,float_format=lambda n:f'{n:,.2f}',na_rep='—')+'</div>'
t=read('btc_trades').query('period=="test" and mode=="protected" and delay_min==0')
m=read('matched').query('period=="test" and reason=="stop"').copy()
m.time=m.time.str[:16]
r=read('scan')
b=read('btc')
p=r.query('period=="later" and case=="base"').pivot(index='rule',columns='panel',values='ret_pct').reset_index()
h="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>TradeOS 3 | Failure analysis</title>
<style>body{max-width:980px;margin:4% auto;padding:0 5%;font:16px/1.55 system-ui;color:#163445}h1{font-size:clamp(30px,5vw,48px);line-height:1.1}h2{margin:2em 0 .35em}small{color:#097463;font-weight:bold;letter-spacing:.08em}div{overflow:auto}table{border-collapse:collapse;font:14px monospace;width:100%}th,td{text-align:right;padding:9px;white-space:nowrap}th{background:#173949;color:white}tr:nth-child(even){background:#eff6f6}aside{padding:18px;background:#fff0dd;border-left:4px solid #cd642a}summary{cursor:pointer;font-weight:bold;margin:18px 0}meter{width:52%;height:21px;vertical-align:middle}</style>
<small>TRADEOS 3.0 &nbsp; / &nbsp; OFFLINE RESEARCH &nbsp; / &nbsp; 30 DEC 2026</small>
<h1>Why the BTC strategy lost ₹462.77</h1>
<aside>On the same 51 fills and allocations, price movement lost ₹165.89 and simulated costs accounted for another ₹296.88. Even free execution would have left this set of trades underwater. Keep the risk halt enabled.</aside>
<p>BTC test window from 1 January 2025 through 14 June 2026. The original 5% halt ended trading on 30 November 2025. The replay reproduced every v2.1 fill and net result in both BTC windows. All amounts use a ₹10,000 scale.</p>
<h2>What happened after 31 stops?</h2>
<p><meter min=0 max=31 value=19></meter> 19 touched entry again</p>
<p><meter min=0 max=31 value=16></meter> 16 covered round-trip costs</p>
<p><meter min=0 max=31 value=5></meter> 5 touched the original target</p>
<p>These counts overlap. Highs are measured from the next 15-minute bar until the original 48-hour deadline. A touch does not guarantee a fill. Only six closed above cost-adjusted entry at expiry. In the first 24 hours after each stop, 18 touched entry, 13 covered costs and four reached target.</p>
<h2>Would a wider stop have helped?</h2>
<p>Holding entries and rupee sizes fixed, a 50% wider stop cut the stopped group’s net loss from ₹762.20 to ₹633.91. Twenty still stopped, seven expired and four hit target. The wider stop increases capital at risk. These overlapping counterfactuals are diagnostic. In a separate full portfolio replay, wider stops lost 4.58% versus 5.29% with standard stops. They also did worse in 2023–24.</p>
<p>The median favourable excursion of stopped trades was 0.37%. Favourable and adverse extremes use complete bars before the exit bar plus the fill. They exclude unknown movement within the exit bar.</p>"""
h+='<details><summary>Inspect all 31 stopped entries</summary>'+tab(m[['time','state','pnl','mfe_pct','mae_pct','wide_reason','wide_pnl','cost_touch','target_touch']])+'</details>'
h+='<h2>Sideways signals accounted for 83% of net losses</h2>'+tab(t.groupby('state').pnl.agg(['size','sum','mean']).reset_index())
h+='<p>Restricting entries to trends earned 2.51% in 2023–24 and lost 1.46% in the later period. The buffer experiment requires predicted net return above 0.4%. It yielded only four later trades. These filters were explored after inspecting results.</p>'+tab(read('filters')[['period','filter','n','win_pct','pf','ret_pct','dd_pct']])
h+='<h2>Entry timing and the drawdown halt</h2><p>Protected blocks new entries after 5% marked drawdown. Research continues at the same settings. Wide increases stop distance by half. Hold removes both barriers. Both use the research account. Delays move the entry forward while retaining the completed signal and percentage barriers. A four-hour wait helped in the later period and hurt in validation. Earlier fills would require a separate signal available before confirmation.</p>'
for period in ['test','validation']:
    h+=tab(b[b.period==period].drop(columns=['net_ex_top3','wins']))
h+='<h2>Five rules across 57 assets</h2><p>Each cell is the percentage return of one rotating account from 1 January 2025 through 28 December 2026. Panels contain 20 core, 20 reserve and 17 additional assets. A single position can be held at a time per account.</p>'+tab(p)
h+='<p>Reversal ranked first by worst development return, despite losing money. It failed on every later panel. The additional-panel breakout returned 0.91%, falling to −8.37% at doubled costs and −19.30% with one extra four-hour bar of latency. Removing its three best wins also erased the gain. No rule qualifies.</p><details><summary>All scanner results and stress tests</summary>'+tab(r)+'</details>'
h+='<h2>Interpretation</h2><p>Long spot only, 15% allocation. Standard costs are 15 basis points fees and 5 slippage each side. Stop gaps fill at open, targets at target and unresolved collisions at stop. Drawdown uses close marks. BTC inherits v2.1 trained scores and gap exclusions. Four-hour scans use fresh signals ranked by seven-day return divided by volatility, next open, 3% stop, 7.5% target and seven-day expiry without a halt. Development ran April 2022 through December 2024. Rankings required 50 trades in each cost or delay scenario. Net excluding the top three wins is in rupee-scale units. The histories overlap prior studies and share market conditions. No independent future sample, historical depth, tax or exchange lot modelling. No deployment.</p>'
(OUT/'TradeOS_v3.html').write_text(h)
