from pathlib import Path
import numpy as np,pandas as pd,json
P=Path(__file__).resolve().parent
symbols='AR JTO JUP PYTH RUNE TIA WIF'.split()
prior,trees=json.loads((P/'model.json').read_text())
def predict(x):
 x=np.asarray(x,dtype=np.float32)
 assert np.isfinite(x).all()
 def walk(t):
  l,r,f,cut,val=t;i=0
  while l[i]!=-1:i=l[i] if x[f[i]]<=cut[i] else r[i]
  return val[i]
 return np.mean([walk(t) for t in trees],axis=0)
def load():
 frames={};fund={}
 for sym in symbols:
  d=pd.read_csv(P/'data'/f'{sym}.csv',names=['t','spot','open','high','low','close'])
  d.index=pd.to_datetime(d.t,unit='ms')
  assert d.index.equals(pd.date_range('2024-09-01',d.index[-1])) and (d>0).all().all()
  assert ((d.high>=d[['open','close']].max(axis=1))&(d.low<=d[['open','close']].min(axis=1))).all()
  frames[sym]=d
  f=pd.read_csv(P/'data'/f'{sym}.fund',names=['t','rate','mark'])
  f.index=pd.DatetimeIndex(pd.to_datetime(f.t,unit='ms')).round('min')
  assert f.index.is_unique and f.index.is_monotonic_increasing and f.t.diff().max()<8.01*3600000 and (f.mark>0).all()
  fund[sym]=f
 c=pd.DataFrame({s:d.spot for s,d in frames.items()})
 assert c.notna().all().all()
 return c,frames,fund
def signals(c):
 feats=[c.pct_change(n) for n in (1,3,7,14,28,90)]
 feats+=[c.pct_change().rolling(n).std() for n in (7,28)]
 feats+=[c/c.rolling(90).max()-1,c/c.rolling(50).mean()-1]
 return np.stack([x.values for x in feats],axis=2)
def decide(features):
 preds=np.array([predict(x) for x in features])
 ranks=np.where((preds[:,0]>prior)&(preds[:,1]>.002),preds[:,1],-np.inf)
 j=ranks.argmax()
 pick=symbols[j] if np.isfinite(ranks[j]) else 'cash'
 return pick,preds,0 if pick=='cash' else min(.15,.01/max(features[j,7]*np.sqrt(7),1e-8))
def path(d,f,t,cost):
 end=t+pd.Timedelta(days=7)
 assert f.index.min()<=t and f.index.max()>=end-pd.Timedelta(hours=8)
 p=d.loc[t:end].open
 assert len(p)==8
 # Assume positions open just after funding, settle through exit time.
 paid=(f.rate*f.mark).loc[lambda a:(a.index>t)&(a.index<=end)]
 flow=paid.cumsum().reindex(p.index,method='ffill').fillna(0)/p.iloc[0]
 net=1-p/p.iloc[0]+flow-.002*cost
 net.iloc[-1]-=.002*cost*p.iloc[-1]/p.iloc[0]
 return net.values,flow.iloc[-1]
def run():
 c,frames,fund=load();X=signals(c);rows=[];ledger=[];audit=[]
 for shift in range(7):
  times=pd.date_range('2025-01-01',periods=103,freq='7D')+pd.Timedelta(days=shift)
  picks=[]
  for t in times:
   if t+pd.Timedelta(days=7)>c.index[-1]:continue
   pick,pred,size=decide(X[c.index.get_loc(t)-2])
   picks.append((t,pick,size))
   for s,(prob,ev) in zip(symbols,pred):
    ret,flow=path(frames[s],fund[s],t,1)
    audit.append([shift,t,s,prob,ev,pick==s,ret[-1],flow])
  for mode in ['original','risk_cap','matched','always','late']:
   for cost in [1,2]:
    eq=peak=10000.;dd=0;pn=[]
    for t,pick,size in picks:
     if pick=='cash' and mode!='always':continue
     if mode=='late':t+=pd.Timedelta(days=1)
     if t+pd.Timedelta(days=7)>c.index[-1]:continue
     names=symbols if mode in ['matched','always'] else [pick]
     size=size if mode=='risk_cap' else .15
     paths,flows=zip(*(path(frames[s],fund[s],t,cost) for s in names))
     nav=eq*(1+size*np.mean(paths,axis=0))
     peaks=np.maximum.accumulate(np.r_[peak,nav])[1:]
     peak=peaks[-1];dd=max(dd,max(1-nav/peaks))
     pn.append(nav[-1]-eq)
     ledger.append([shift,mode,cost,t,'+'.join(names),size,pn[-1],eq*size*np.mean(flows),nav[-1]])
     eq=nav[-1]
    rows.append([shift,mode,cost,len(pn),sum(a>0 for a in pn),eq/100-100,dd*100,sum(pn)-sum(sorted([a for a in pn if a>0])[-3:])])
 for data,file,cols in [(audit,'audit','offset entry asset prob ev chosen realized funding'),(ledger,'ledger','offset policy cost entry asset size pnl funding equity'),(rows,'results','offset policy cost trades wins return_pct drawdown_pct ex3')]:
  df=pd.DataFrame(data,columns=cols.split());df.to_csv(P/(file+'.csv'),index=False)
 print(df.query('offset==0').round(2).to_string(index=False))
 print(df.groupby(['policy','cost']).return_pct.agg(['min','median','max',lambda x:(x>0).sum()]).round(2))
if __name__=='__main__':run()
