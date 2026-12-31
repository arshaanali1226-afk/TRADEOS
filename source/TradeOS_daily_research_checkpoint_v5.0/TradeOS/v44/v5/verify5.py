"""Accounting invariants and independent endpoint checks."""
from signals5 import ROOT,read,pd,np
from functools import lru_cache
import hashlib
def validate_hashes():
 for prefix,base in [('locked',ROOT.parent),('followup',ROOT)]:
  for line in (ROOT/(prefix+'.sha256')).read_text().splitlines():
   digest,name=line.split()
   assert hashlib.sha256((base/name).read_bytes()).hexdigest()==digest
validate_hashes()
s=pd.read_csv(ROOT/'summary.csv')
d=pd.read_csv(ROOT/'daily.csv.gz',parse_dates=['end_utc'])
l=pd.read_csv(ROOT/'trades.csv',parse_dates=['entry','exit'])
key=['panel','hours','exposure','cost','withdraw']
ds=d.groupby(key);ls=l.groupby(key)
assert len(s.drop_duplicates(key))==len(s)==128
@lru_cache(None)
def inputs(panel,symbol):
 dev=panel=='dev'
 m=ROOT.parent/'hour' if dev else ROOT/'data'
 f=read((ROOT.parent/'fresh' if dev else m)/(symbol+'.fund'))
 h=pd.concat([read(q) for q in m.glob(symbol+'_*.csv')])
 return h[~h.index.duplicated()].sort_index(),(f[1]*f[2]).cumsum()
for row in s.itertuples():
 k=tuple(getattr(row,a) for a in key);daily=ds.get_group(k);trades=ls.get_group(k)
 assert len(daily)==727 and len(trades)==row.trades
 assert np.allclose(daily.account+daily.payout.cumsum(),daily.wealth)
 assert np.allclose(10000+daily.net.cumsum(),daily.wealth)
 assert (daily.payout.between(0,1000)).all() and (row.withdraw or daily.payout.sum()==0)
 assert np.allclose([daily.net.mean(),daily.net.max(),daily.net.min(),daily.payout.sum(),trades.pnl.sum()],[row.daily_mean,row.daily_max,row.daily_min,row.drawn,row.wealth-10000])
 assert np.isclose(row.end_capital+row.drawn,row.wealth)
 assert (trades.exit.values[:-1]<=trades.entry.values[1:]).all()
 assert (daily.net>=1000).sum()==row.goal_days
 assert (trades.reason=='margin').sum()==int(row.margin)
 for t in trades.itertuples():
  h,f=inputs(row.panel,t.symbol)
  p=h.at[t.entry,1];close=h.at[t.exit,1]
  if row.hours:
   assert h.at[t.entry-pd.Timedelta(hours=1),3]<h.at[t.entry-pd.Timedelta(hours=row.hours),1]
  carry=(f.asof(t.exit)-f.asof(t.entry))/p
  if t.reason=='margin':
   hurdle=p*(1+1/row.exposure+carry-.002*row.cost)/1.05
   assert h.at[t.exit,2]>=hurdle
   close=max(hurdle,close)
  net=t.notional*(1-close/p+carry-.002*row.cost*(1+close/p))
  assert np.isclose(t.pnl,max(net,-t.initial)) and np.isclose(t.end_balance,t.initial+t.pnl)
 print_line=''
print('Primary replays verified:',len(s),'daily records:',len(d),'trade records:',len(l))
for summary,log,keys in [('horizons','horizon_ledger',['panel','delay','duration','cost']),('third_summary','third_trades',['delay','policy','cost']),('protection','protection_trades',['panel','scale','stop','cost','maintenance'])]:
 a=pd.read_csv(ROOT/(summary+'.csv'))
 z=pd.read_csv(ROOT/(log+'.csv'),parse_dates=['entry','exit']).groupby(keys)
 for r in a.itertuples():
  g=z.get_group(tuple(getattr(r,k) for k in keys))
  assert len(g)==r.trades and np.isclose(10000+g.pnl.sum(),r.end)
  assert (g.exit.values[:-1]<=g.entry.values[1:]).all()
 print(summary, len(a),'consistent scenarios')
print('Hashes and accounting verified')
