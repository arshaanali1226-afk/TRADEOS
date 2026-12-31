"""Offline v4.5 overlay. Reads v4.4 data and signal archive only."""
from study import load,path,P,np,pd,symbols
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
c,frames,funds=load()
delta=c.pct_change()
basket=delta.median(axis=1)
features=[c.pct_change(n) for n in (1,3,7,14,28)]
features.extend([delta.rolling(14).std(),(delta<0).rolling(14).mean(),c/c.rolling(28).max()-1, c.pct_change(7)/delta.abs().rolling(7).sum(),(delta.sub(basket,axis=0)).rolling(7).sum(),pd.DataFrame(np.tile((delta<0).mean(axis=1).rolling(7).mean().values[:,None],(1,len(symbols))), index=c.index,columns=c.columns)])
X=np.stack([a.shift(2).values for a in features],axis=2)
p=np.column_stack([frames[k].open for k in symbols])
from rule47 import exit_rule
import study,json
from functools import lru_cache
from collections import defaultdict
Z=study.signals(c)
dates=c.index
start=dates.get_loc('2025-01-01')
end=len(c)-1
candidates=defaultdict(list)
scores=[]
for side,file in [(-1,'model.json'),(1,'bull.json')]:
 prior,study.trees=json.loads((P/file).read_text())
 Y=np.stack([(p[i+1:i+8]-p[i])*side>0 for i in range(len(c)-7)])
 Y=(Y.sum(axis=1)>=4)&Y[:,-1]
 for m in dates[start:end-6].to_period('M').unique():
  cut=dates.searchsorted(m.start_time)-2
  idx=np.arange(30,cut-6)
  assert idx[-1]+7==cut
  model=make_pipeline(StandardScaler(),LogisticRegression(C=.01,max_iter=500)).fit(X[idx].reshape(-1,11),Y[idx].ravel())
  for i in range(dates.searchsorted(m.start_time),min(end-6,dates.searchsorted(m.end_time))):
   assert cut<=i-2
   persistence=model.predict_proba(X[i])[:,1]
   for j,s in enumerate(symbols):
    prob,ev=study.predict(Z[i-2,j])
    ok=prob>prior and ev>.002 and persistence[j]>=.5
    scores.append((dates[i],s,side,prob,ev,persistence[j],ok))
    if ok:candidates[i].append((ev,j,side))
df=pd.DataFrame(scores,columns='entry asset side probability ev persistence eligible'.split())
df.to_csv(P/'portfolio_signals.csv.gz',index=False)
old=pd.read_csv(P/'persistence_signals.csv',parse_dates=['entry'])
match=old.merge(df[df.side==-1],on=['entry','asset'])
assert len(match)==len(old) and np.allclose(match.ev_x,match.ev_y) and np.allclose(match.score,match.persistence)
corr=np.array([np.corrcoef(delta.iloc[i-29:i-1].values.T) for i in range(start,end-6)])
@lru_cache(None)
def trade(i,j,side,cost):
 s=symbols[j];t=dates[i];rel=p[i:i+15,j]/p[i,j]
 k,why=exit_rule(1-side*(rel-1),Z[i-2,j,7],'combined')
 f=funds[s]
 flow=(f.rate*f.mark).loc[lambda z:(z.index>t)&(z.index<=dates[i+k])]
 funding=flow.cumsum().reindex(dates[i:i+k+1],method='ffill').fillna(0).values/p[i,j]
 path=side*(rel[:k+1]-1-funding)-.002*cost
 path[-1]-=.002*cost*rel[k]
 return path,rel[:k+1],why
results=[];ledger=[];daily=[]
def sim(mode,scope,cost,delay=0):
 cash=peak=10000.;dd=0;live={};profits=[];exposure=[];blocked=0;counts=[]
 for i in range(start,end+1):
  for j,(b,s,notional,ret,rel,why) in list(live.items()):
   if i-b==len(ret)-1:
    pnl=notional*ret[-1];cash+=pnl;profits.append(pnl)
    ledger.append([mode,scope,cost,delay,dates[b],dates[i],symbols[j],s,notional,pnl,why])
    del live[j]
  equity=cash+sum(v*r[i-b] for b,s,v,r,q,w in live.values())
  gross=sum(v*q[i-b] for b,s,v,r,q,w in live.values())
  signal=i-delay
  if start<=signal<=end-7:
   for ev,j,s in sorted(candidates[signal],reverse=True):
    if scope*s<0 or j in live:continue
    if len(live)>=(1 if mode in ['single','matched'] else 3):break
    if mode in ['corr','both'] and any(s*d*corr[signal-start,j,l]>.70 for l,(_,d,*_) in live.items()):
     blocked+=1;continue
    w=.15 if mode in ['single','matched'] else .05
    if mode=='matched':w=.08
    if mode in ['weighted','both']:w=np.clip(.05*ev/.02,.025,.075)
    if mode not in ['single','matched']:w=min(w,.005/(2*Z[signal-2,j,7]+.004))
    v=min(w*equity,.15*equity-gross)
    if v<.005*equity:continue
    ret,rel,why=trade(i,j,s,cost)
    live[j]=(i,s,v,ret,rel,why);gross+=v
    equity+=ret[0]*v
  assert equity>0
  peak=max(peak,equity);dd=max(dd,1-equity/peak)
  counts.append(len(live));exposure.append(gross/equity)
  daily.append([mode,scope,cost,delay,dates[i],equity,gross,len(live)])
  if dates[i]==pd.Timestamp('2025-12-31'):mid=equity
 assert not live and np.isclose(sum(profits),cash-10000)
 wins=[v for v in profits if v>0];losses=[v for v in profits if v<0]
 results.append([mode,scope,cost,delay,len(profits),len(wins),cash/100-100,100*dd,-sum(wins)/sum(losses) if losses else None,100*np.mean(exposure),max(counts),blocked,mid/100-100,100*(cash/mid-1),(sum(profits)-sum(sorted(wins)[-3:]))/100])
for scope in [-1,1,0]:
 for mode in ['single','matched','equal','weighted','corr','both']:
  for cost,delay in [(1,0),(2,0),(1,1),(2,1)]:sim(mode,scope,cost,delay)
for file,rows,cols in [('ledger.csv',ledger,'mode scope cost delay entry exit asset side size pnl reason'),('daily.csv.gz',daily,'mode scope cost delay day equity gross positions'),('results.csv',results,'mode scope cost delay trades wins return_pct dd_pct pf avg_gross_pct concurrent corr_skips y2025 y2026 ex3')]:
 df=pd.DataFrame(rows,columns=cols.split());df.to_csv(P/('portfolio_'+file),index=False)
print(df.query('cost==1 and delay==0').round(2).to_string(index=False))
