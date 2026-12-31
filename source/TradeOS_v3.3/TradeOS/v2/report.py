from .clean import out
import pandas as pd
import numpy as np
x=pd.read_csv(out/'opportunities.csv')
r=pd.read_csv(out/'results.csv')
l=pd.read_csv(out/'ledger.csv')
n=pd.read_csv(out/'native.csv')
for key,g in l.groupby(['period','system','cost']):
    a,b,c=key
    row=r[(r.period==a)&(r.system==b)&(r.cost==c)].iloc[0]
    assert np.isclose(10000+g.pnl.sum(),row.ending) and len(g)==row.n
    assert (g.time.iloc[1:].values>=g.exit.iloc[:-1].values).all()
    assert (g.exit>g.time).all()
assert x.time.is_unique and x.time.is_monotonic_increasing
assert x[x.time<'2023'].score.isna().all()
sample=x[(x.time>='2025')&(x.time<'2026-06-13')]
def table(d):
    return d.to_html(index=False,border=0,na_rep='—',float_format=lambda f:f'{f:.3f}')
def subset(d):
    return d[(d.cost==1)&d.system.isin(['all','filtered'])]
walk=subset(r[r.period.str.startswith('walk')])
diagnostic=[]
for label,g in [('All',sample),('Accepted',sample[sample.score>0]),('Rejected',sample[sample.score<=0])]:
    diagnostic.append(dict(group=label,count=len(g),win_pct=100*(g.net>0).mean(),mean_net_pct=100*g.net.mean()))
print(diagnostic)
html=f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>TradeOS 2 · BTC study</title>
<style>body{{font:16px/1.55 system-ui;color:#132d3c;margin:5% auto;max-width:950px;padding:0 4%}}h1{{font-size:36px;line-height:1.15}}h2{{margin-top:2em}}b{{color:#ad3916}}table{{font:14px monospace;display:block;overflow:auto;border-collapse:collapse}}th,td{{padding:7px;text-align:right}}tr:nth-child(odd){{background:#eff5f6}}th{{background:#143646;color:white}}small{{color:#126860;font-weight:bold}}</style>
<small>TRADEOS 2.0 &nbsp; / &nbsp; BTC SPOT &nbsp; / &nbsp; OFFLINE RESEARCH</small>
<h1>Better hit rate, almost identical loss</h1>
<b>Keep the filter offline.</b> On a ₹10,000 scale, it saved ₹1.22 versus taking the first available hourly signal. Its 29 winners in 70 trades failed the 60% win rate, 1.5 profit factor, positive expectancy and 300-trade criteria. The loss averaged ₹6.17 per trade. Cash stayed at ₹10,000.
<h2>Portfolio replay</h2>Validation covers 2023–24. Test covers January 2025 through 14 June 2026 UTC. Cost 2 doubles fees and slippage. Each window starts flat. The 5% drawdown rule stops new entries after the current position closes. The baseline stopped in February 2025 and the filter in September 2025. Both stayed in cash thereafter. Drawdown uses 15-minute liquidation marks and can exceed the trigger.
{table(r[(r.period.isin(['validation','test']))&r.system.isin(['all','filtered'])])}
<h2>Did the filter select better opportunities?</h2>
These isolated trades can overlap and include signals after the halt. Returns are on position value after normal costs. They cannot be added as portfolio returns.
{table(pd.DataFrame(diagnostic))}
<h2>Yearly walk-forward checks</h2>Each year starts with fresh capital and a model trained on all earlier eligible years. The filter made money in one of five years.
{table(walk)}
<h2>Hourly rules with shared exits</h2>{table(r[(r.period=='test')&(r.cost==1)])}
<h2>Legacy engines on the same BTC test dates</h2>Native position sizing and exits differ. Returns are percentages, dd is a fraction. Zero trades provide no evidence. The compression result rests on six trades. Native v1.1 uses 10,000 units and v1.2–1.3 use 107 units. The v1.2 family uses a 2% stop and 5R target.
{table(n[(n.period=='test')&(n.cost==1)])}
<h2>Data and method</h2>{table(pd.read_csv(out/'audit.csv'))}
<p>Excluded 48 malformed or incomplete rows and 12 rows with conflicting timestamps. Missing counts are absent time slots after cleaning. No prices were interpolated. Daily closes differed by over 0.01% on 231 complete days compared with 15-minute closes. Daily returns therefore use six complete 4-hour bars. The 1-hour and 4-hour close checks found zero such mismatches on complete groups. Legacy engines start with continuous 4-hour history from October 2021 and benchmark from 2022.</p>
<p>3,431 unique hourly signal times with complete execution paths. A random forest trained on 1,618 setups from 2018–22 predicts net returns from completed hourly rules, 4-hour and daily returns and 15-minute buying pressure. Positive predictions qualify. The same fixed model scored validation and test. The last 48 hours of each window are barred from entry. Prior TradeOS research overlaps test dates. Retrospective exclusion of incomplete 48-hour paths may bias estimates.</p>
<p>One long position at 15% exposure. Next open entry, 2% stop, 5% target, 48-hour maximum. Stop first on ambiguous bars. Normal costs are 15 basis points fee plus 5 slippage each side. INR is a portfolio scale with fixed conversion. No taxes, depth, latency or exchange minimums in the hourly simulation. No live broker or leverage.</p>"""
(out/'TradeOS_BTC.html').write_text(html)
