from .summarize import *
def table(d):
    return '<div>'+d.to_html(index=False,border=0,float_format=lambda n:f'{n:,.2f}',na_rep='—')+'</div>'
base=h.query('case=="base" and period=="test"').sort_values('ret_pct',ascending=False)
lead=h.query('rule=="flat_false_break" and period=="test"')
cols=['n','win_pct','pf','ret_pct','dd_pct']
d=pd.read_csv(OUT/'ledger.csv').query('panel=="hourly" and rule=="flat_false_break" and case=="base"')
d.to_csv(OUT/'btc_false_breaks.csv',index=False)
years=d.groupby(d.time.str[:4]).pnl.agg(['size','sum']).reset_index()
years.columns=['entry_year','trades','net_units']
html="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>TradeOS 3.1 • Sideways markets</title>
<style>body{max-width:950px;margin:4% auto;padding:0 5%;font:16px/1.55 system-ui;color:#153445}h1{font-size:clamp(28px,5vw,46px);line-height:1.12}h2{margin:1.8em 0 .3em}small{color:#097463;font-weight:bold;letter-spacing:.08em}div{overflow:auto}table{border-collapse:collapse;font:14px monospace;width:100%}th,td{text-align:right;padding:9px;white-space:nowrap}th{background:#173949;color:white}tr:nth-child(even){background:#eff6f6}aside{padding:18px;background:#fff0dd;border-left:4px solid #cd642a}summary{cursor:pointer;font-weight:bold;margin:18px 0}</style>
<small>TRADEOS 3.1 &nbsp; / &nbsp; RANGE TRADING &nbsp; / &nbsp; OFFLINE</small>
<h1>One profitable BTC result failed the longer test</h1>
<aside>Keep sideways entries disabled for deployment. The strict false breakdown took ₹10,000 to ₹10,098.97, but only 2025 produced a positive annual contribution. Removing its three largest winners leaves a ₹50.78 loss. This rule was added after the first seven tests, so the result is exploratory.</aside>
<h2>BTC hourly signals · 1 Jan 2025 through 14 Jun 2026</h2>
<p>The prior TradeOS range-only filter lost 3.68% across 47 trades. Cash returned 0%. Each strategy starts separately. The table shows full research paths, including trades beyond the 5% safety halt. PF measures gross wins divided by absolute gross losses after costs. DD is maximum marked drawdown.</p>"""
html+=table(base[['rule']+cols])
html+='<h2>How the strict breakdown works</h2><p>Price dips below the lowest low of the prior 48 bars and closes back above that level on a bullish candle. Enter at the next open if still below the channel midpoint. Target the original midpoint. The strict filter requires low directional movement, a stable midpoint and recent closes near both edges.</p>'
html+=table(lead[['case']+cols])
html+='<p>Base costs are 15 basis points fees and 5 slippage per side. Stress doubles both. Late adds one hour. Protected stops entries after a 5% drawdown. Zero removes costs. Position size is 15% of current equity. A 60.71% win rate here is 17 wins from 28 trades.</p>'
html+=table(h.query('case=="base"').pivot(index='rule',columns='period',values='ret_pct').reset_index()[['rule','development','validation','test']])
html+='<p>Period returns in percent. Development covers 2018–22, validation 2023–24 and test 2025 through 14 June 2026. These names identify previously inspected history. Capital resets at each boundary. Annual contributions below use the entry year.</p>'+table(years)
html+='<h2>57 assets · four-hour bars</h2><p>1 January 2025 through 28 December 2026. Each asset has its own account. Positive counts profitable accounts. Median and mean are percentage returns. The four-hour rules span more time than the BTC hourly rules.</p>'+table(s.query('case=="base" and period=="later"').sort_values('median',ascending=False))
html+='<details><summary>Median returns by execution scenario</summary>'+table(s.query('period=="later"').pivot(index='rule',columns='case',values='median').reset_index())+'</details>'
html+='<h2>Rules and limitations</h2><p>Sideways requires absolute 72-bar movement below 18% of total absolute close changes. Flat variants lower this to 10%, require midpoint drift over 12 bars within 15% of channel width and a prior 36-bar window touching both outer fifths by normalized close. The stop is 1.6 times average true range capped at 1–5%. Required distance to target at signal close is at least 0.8% and 75% of stop distance.</p><p>Range bounce recrosses the bottom fifth toward the midpoint. Upper half targets the 80% level. Bollinger and RSI use lower-band re-entry or a rebound above 30 toward the 20-bar mean. VWAP buys a recovery from a 1.5 ATR discount to the rolling 24-bar volume-weighted price. Buy reversal uses taker buying above 55% near support.</p><p>Long spot, one position per account. Stops take precedence on ambiguous bars. BTC fills use 15-minute bars. Maximum duration is 48 signal bars. Incomplete paths and entries too near period end are excluded, potentially biasing results. Fixed FX scale, no taxes, depth or actual execution. No new prospective data.</p>'
(OUT/'TradeOS_Sideways.html').write_text(html)
