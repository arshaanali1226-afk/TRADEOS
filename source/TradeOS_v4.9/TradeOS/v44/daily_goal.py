from pathlib import Path
import numpy as np,pandas as pd
from rule47 import exit_rule
from functools import lru_cache
P=Path(__file__).resolve().parent
S=pd.read_csv(P/'transfer_signals.csv.gz',parse_dates=['date']).query('panel=="pooled" and side==-1 and eligible')
grid=pd.date_range('2025-01-01','2026-12-29',freq='h')
def read(q):
 a=pd.read_csv(q,header=None,index_col=0)
 a.index=pd.to_datetime(a.index,unit='ms').round('min')
 return a
mkt={};events={}
for s,g in S.groupby('asset'):
 a=pd.concat([read(q) for q in (P/'hour').glob(s+'_*.csv')])
 assert a.groupby(level=0).nunique().max().max()==1
 a=a.loc[~a.index.duplicated()].reindex(grid)
 b=read(P/'fresh'/(s+'.bars'))
 shared=a.dropna().index.intersection(b.index)
 assert np.allclose(a.loc[shared,1],b.loc[shared,1])
 f=read(P/'fresh'/(s+'.fund'))
 fund=(f[1]*f[2]).cumsum().reindex(grid,method='ffill').values
 mkt[s]=(a.values,fund)
 vol=read(P/'fresh'/(s+'.spot'))[1].pct_change().rolling(28).std().shift(2)
 for r in g.itertuples():
  i=grid.get_loc(r.date)
  assert a.iloc[i:i+350].notna().all().all(),(s,r.date)
  events.setdefault(i,[]).append((r.ev,s,vol.at[r.date]))
@lru_cache(None)
def plan(i,s,v,wait,stop,cost):
 a,f=mkt[s];b=i+wait
 if wait and a[b-1,2]>=a[i,0]:return
 p=a[b,0];daily=a[b:b+337:24,0]/p
 k,reason=exit_rule(daily,v,'combined')
 last=len(grid)-1 if reason=='data end' else b+24*k
 rel=a[b:last+1,0]/p
 fill=rel[-1]
 if stop:
  hits=np.flatnonzero(a[b:last,1]>=p*(1+2*v))
  if len(hits):
   h=hits[0];fill=max(1+2*v,rel[h]);reason='stop'
   # Stop within hour h. Carry to its start, book immediately before next bar.
   rel=rel[:h+2].copy();rel[-1]=fill
 funding=(f[b:b+len(rel)]-f[b])/p
 if reason=='stop':funding[-1]=funding[-2]
 path=1-rel+funding-.002*cost
 path[-1]-=.002*cost*fill
 return rel,path,reason
rows=[];book=[]
for wait in [0,1,4,12]:
 for key,cap,stop in [('original',.05,False),('twice',.1,False),('stop',.05,True),('higher',.2,True)]+[(str(m)+'x',m,False) for m in [1,2,3,5]]:
  for cost in [1,2]:
   cash=peak=prev=10000.;live={};liquidated=None;dd=0;days=[];trades=0
   stress=key.endswith('x')
   for t in range(len(grid)):
    for s,(b,v,rel,path) in list(live.items()):
     if t-b==len(path)-1:cash+=v*path[-1];del live[s]
    nav=cash+sum(v*path[t-b] for b,v,rel,path in live.values())
    gross=sum(v*rel[t-b] for b,v,rel,path in live.values())
    for ev,s,vol in sorted(events.get(t-wait,[]),reverse=True):
     if liquidated or len(live)>=(1 if stress else 3) or s in live:continue
     z=plan(t-wait,s,vol,wait,stop,cost)
     if z is None:continue
     v=nav*cap if stress else min(nav*cap,nav*(.005 if cap==.05 else .01)/(2*vol+.004),nav*min(.45,3*cap)-gross)
     if v<.005*nav:continue
     live[s]=(t,v,z[0],z[1]);gross+=v;nav+=v*z[1][0];trades+=1
    if stress and live:
     s,(b,v,rel,path)=next(iter(live.items()))
     a=mkt[s][0]
     jump=v*(a[t,1]-a[t,0])/a[b,0]
     if nav-jump<=.05*(gross+jump):
      loss=max(0,(nav-.05*gross)/1.05)
      cash=nav=max(0,nav-loss-(gross+loss)*.002*cost)
      live.clear();liquidated=str(grid[t])
    peak=max(peak,nav);dd=max(dd,1-nav/peak)
    if t and t%24==0:
     days.append(nav-prev);prev=nav
     book.append([wait,key,cost,grid[t],nav,days[-1]])
   assert not live and np.isclose(sum(days),cash-10000)
   x=np.array(days)
   rows.append([wait,key,cost,trades,len(x),nav,x.mean(),np.median(x),x.min(),x.max(),sum(x>=1000),sum(x<0),100*dd,liquidated])
df=pd.DataFrame(rows,columns='hours mode cost trades days equity mean median worst best cleared losses dd_pct margin_event'.split())
df.to_csv(P/'goal_results.csv',index=False)
pd.DataFrame(book,columns='hours mode cost end_utc equity daily_net'.split()).to_csv(P/'goal_daily.csv.gz',index=False)
old=pd.read_csv(P/'risk_results.csv')
for r in df[~df['mode'].str.endswith('x')].itertuples():
 v=old[(old.hours==r.hours)&(old.policy==r.mode)&(old.cost==r.cost)].iloc[0]
 assert np.isclose(r.equity,10000+v.return_pct*100)
print(df.nlargest(5,'mean').round(2).to_string(index=False))
print(df.query('hours==12 and cost==1').round(2).to_string(index=False))
print(df.nlargest(1,'cleared').to_string(index=False))
