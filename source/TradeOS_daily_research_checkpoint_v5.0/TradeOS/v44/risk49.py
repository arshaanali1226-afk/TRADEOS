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
summary=[];log=[]
for wait in [0,1,4,12]:
 for mode,risk,cap,stop,guard in [('twice',.01,.10,False,False),('twice_pause',.01,.10,False,True),('original',.005,.05,False,False),('stop',.005,.05,True,False),('sized',.005,.15,True,False),('higher',.01,.20,True,False),('pause',.01,.20,True,True)]:
  for cost in [1,2]:
   cash=peak=anchor=10000.;dd=0;pause=halts=0;live={};pnl=[];usage=[];losses=0;worst=0
   for t in range(len(grid)):
    for s,(b,v,rel,path,why) in list(live.items()):
     if t-b==len(path)-1:
      gain=v*path[-1];cash+=gain;pnl.append(gain)
      log.append([wait,mode,cost,grid[b],grid[t],s,v,gain,why])
      losses=losses+1 if gain<0 else 0;worst=max(worst,losses)
      del live[s]
    nav=cash+sum(v*path[t-b] for b,v,rel,path,why in live.values())
    gross=sum(v*rel[t-b] for b,v,rel,path,why in live.values())
    if t==pause:anchor=nav
    anchor=max(anchor,nav)
    if guard and t>=pause and nav<=.95*anchor:
     pause=t+336;halts+=1
    if t>=pause:
     for ev,s,vol in sorted(events.get(t-wait,[]),reverse=True):
      if len(live)>=3 or s in live:continue
      z=plan(t-wait,s,vol,wait,stop,cost)
      if z is None:continue
      maximum=min(3*cap,.45)
      v=min(nav*cap,nav*risk/(2*vol+.004),nav*maximum-gross)
      if v<.005*nav:continue
      live[s]=(t,v,*z);gross+=v;nav+=v*z[1][0]
    assert nav>gross and nav>0
    usage.append(gross/nav);peak=max(peak,nav);dd=max(dd,1-nav/peak)
    if t==8759:mid=nav
   assert not live and np.isclose(cash-10000,sum(pnl))
   wins=[v for v in pnl if v>0];loss=[v for v in pnl if v<0]
   summary.append([wait,mode,cost,len(pnl),len(wins),cash/100-100,dd*100,-sum(wins)/sum(loss),100*np.mean(usage),mid/100-100,100*(cash/mid-1),(sum(pnl)-sum(sorted(wins)[-3:]))/100,halts,worst])
df=pd.DataFrame(summary,columns='hours policy cost trades wins return_pct dd_pct pf gross_pct y2025 y2026 ex3 pauses loss_streak'.split())
df.to_csv(P/'risk_results.csv',index=False)
pd.DataFrame(log,columns='hours policy cost entry exit asset size pnl reason'.split()).to_csv(P/'risk_ledger.csv',index=False)
print(df.query('cost==1').round(2).to_string(index=False))
