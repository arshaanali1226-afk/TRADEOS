from study import P,np,pd
from rule47 import exit_rule
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import study,json
from functools import lru_cache
from collections import defaultdict
rows=[];log=[];daily=[];sig=[]
def read(s,kind):
 f=pd.read_csv(P/'fresh'/f'{s}.{kind}',header=None,index_col=0)
 f.index=pd.to_datetime(f.index,unit='ms').round('min')
 assert f.index.is_unique and f.index.is_monotonic_increasing
 return f
def panel(name,symbols):
 dates=pd.date_range('2024-09-01','2026-12-29')
 grid=pd.date_range('2025-01-01','2026-12-29',freq='12h')
 start=dates.get_loc(grid[0]);end=len(dates)-1
 c=pd.DataFrame({s:read(s,'spot')[1] for s in symbols})
 opens=[];p=[];fund=[]
 assert dates.equals(c.index) and (c>0).all().all()
 for s in symbols:
  b=read(s,'bars')[1]
  assert b.index[:-1].equals(grid) and (b>0).all()
  opens.append(b.values[:-1])
  z=pd.concat([read(s,'warm')[1],b.iloc[::2]])
  assert z.index.equals(dates) and (z>0).all()
  p.append(z.values)
  f=read(s,'fund')
  assert f.index.min()<=grid[0] and f.index.max()>=grid[-1] and f.index.to_series().diff().max()<=pd.Timedelta('8h') and (f[2]>0).all()
  fund.append((f[1]*f[2]).cumsum().reindex(grid,method='ffill').values)
 p=np.array(p).T;px=np.array(opens).T;fund=np.array(fund).T
 delta=c.pct_change()
 basket=delta.median(axis=1)
 features=[c.pct_change(n) for n in (1,3,7,14,28)]
 features.extend([delta.rolling(14).std(),(delta<0).rolling(14).mean(),c/c.rolling(28).max()-1, c.pct_change(7)/delta.abs().rolling(7).sum(),(delta.sub(basket,axis=0)).rolling(7).sum(),pd.DataFrame(np.tile((delta<0).mean(axis=1).rolling(7).mean().values[:,None],(1,len(symbols))), index=c.index,columns=c.columns)])
 X=np.stack([a.shift(2).values for a in features],axis=2)
 Z=study.signals(c)
 candidates=defaultdict(list)
 for side,file in [(-1,'model.json'),(1,'bull.json')]:
  prior,study.trees=json.loads((P/file).read_text())
  Y=np.stack([(p[i+1:i+8]-p[i])*side>0 for i in range(len(c)-7)])
  Y=(Y.sum(axis=1)>=4)&Y[:,-1]
  for m in dates[start:end-6].to_period('M').unique():
   cut=dates.searchsorted(m.start_time)-2
   idx=np.arange(30,cut-6)
   model=make_pipeline(StandardScaler(),LogisticRegression(C=.01,max_iter=500)).fit(X[idx].reshape(-1,11),Y[idx].ravel())
   for i in range(dates.searchsorted(m.start_time),min(end-6,dates.searchsorted(m.end_time))):
    assert idx[-1]+7<=i-2
    persist=model.predict_proba(X[i])[:,1]
    for j,s in enumerate(symbols):
     prob,ev=study.predict(Z[i-2,j])
     ok=prob>prior and ev>.002 and persist[j]>=.5
     sig.append([name,dates[i],s,side,prob,ev,persist[j],ok])
     if ok:candidates[i].append((ev,j,side))
 # Independent long rule. Break above prior 20 closes in broad strength.
 high=c.shift().rolling(20).max()
 breadth=(c>c.rolling(50).mean()).mean(axis=1)
 strength=(c/high-1).values
 @lru_cache(None)
 def trade(t,j,side,cost):
  rel=px[t:t+29,j]/px[t,j]
  k,why=exit_rule(1-side*(rel[::2]-1),Z[start+t//2-2,j,7],'combined')
  stop=2*k
  if why=='data end':stop=len(rel)-1
  rel=rel[:stop+1]
  flow=(fund[t:t+len(rel),j]-fund[t,j])/px[t,j]
  ret=side*(rel-1-flow)-.002*cost
  ret[-1]-=.002*cost*rel[-1]
  return ret,rel,why
 for mode in ['short','bull','breakout','mix','mix_breakout']:
  for timing in ['open','noon','confirm']:
   for cost in [1,2]:
    cash=peak=10000.;live={};dd=0;pn=[];grosses=[];skipped=0
    for t,stamp in enumerate(grid):
     for j,(b,side,v,ret,rel,why) in list(live.items()):
      if t-b==len(ret)-1:
       pnl=v*ret[-1];cash+=pnl;pn.append(pnl)
       log.append([name,mode,timing,cost,grid[b],stamp,symbols[j],side,v,pnl,why])
       del live[j]
     nav=cash+sum(v*ret[t-b] for b,side,v,ret,rel,why in live.values())
     gross=sum(v*rel[t-b] for b,side,v,ret,rel,why in live.values())
     i=start+t//2
     if i<=end-7 and t%2==int(timing!='open'):
      options=[z for z in candidates[i] if mode=='mix' or z[2]==1 and mode=='bull' or z[2]==-1 and mode in ['short','mix_breakout']]
      if mode in ['breakout','mix_breakout'] and breadth.iloc[i-2]>=2/3:
       options.extend((val,j,1) for j,val in enumerate(strength[i-2]) if val>0)
      for score,j,side in sorted(options,reverse=True):
       if j in live or len(live)>=3:continue
       # Confirm at noon with the previous completed 12h close, filled next open.
       if timing=='confirm' and side*(closes[t-1,j]-px[t-1,j])<=0:
        skipped+=1;continue
       v=min(.05*nav,.005*nav/(2*Z[i-2,j,7]+.004),.15*nav-gross)
       if v<.005*nav:continue
       ret,rel,why=trade(t,j,side,cost)
       live[j]=(t,side,v,ret,rel,why);gross+=v;nav+=v*ret[0]
     assert nav>0 and len(live)<=3
     peak=max(peak,nav);dd=max(dd,1-nav/peak);grosses.append(gross/nav)
     daily.append([name,mode,timing,cost,stamp,nav,gross,len(live)])
     if stamp==pd.Timestamp('2025-12-31 12:00'):mid=nav
    assert not live and np.isclose(sum(pn),cash-10000)
    wins=[v for v in pn if v>0];loss=[v for v in pn if v<0]
    rows.append([name,mode,timing,cost,len(pn),len(wins),cash/100-100,100*dd,-sum(wins)/sum(loss) if loss else None,100*np.mean(grosses),mid/100-100,100*(cash/mid-1),(sum(pn)-sum(sorted(wins)[-3:]))/100,skipped])
for name,coins in [('A','AAVE AVAX LINK NEAR SOL UNI'),('B','GALA INJ LDO ORDI PENDLE STX'),('pooled','AAVE AVAX LINK NEAR SOL UNI GALA INJ LDO ORDI PENDLE STX')]:
 symbols=coins.split()
 closes=np.stack([read(s,'bars')[2].values for s in symbols],axis=1)
 panel(name,symbols)
for kind,data,cols in [('signals.csv.gz',sig,'panel date asset side probability ev persistence eligible'),('ledger.csv',log,'panel mode timing cost entry exit asset side size pnl reason'),('equity.csv.gz',daily,'panel mode timing cost time nav gross positions'),('results.csv',rows,'panel mode timing cost trades wins return_pct dd_pct pf avg_gross_pct y2025 y2026 ex3 skips')]:
 df=pd.DataFrame(data,columns=cols.split());df.to_csv(P/('transfer_'+kind),index=False)
print(df.pivot(index=['panel','mode'],columns=['timing','cost'],values='return_pct').round(2))
