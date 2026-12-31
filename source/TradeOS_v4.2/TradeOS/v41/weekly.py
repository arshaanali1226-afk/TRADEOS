"""Offline weekly allocation experiment, no broker or network."""
import numpy as np,pandas as pd
from pathlib import Path
root=Path('v41')
def early():
 data={}
 for path in sorted((root/'data').glob('*2020.csv')):
  coin=path.stem[:-4]
  frames=[pd.read_csv(root/'data'/f'{coin}{yr}.csv',names=['ts','open','close']) for yr in [2020,2022]]
  f=pd.concat(frames)
  f.index=pd.to_datetime(f.ts,unit='ms')
  if len(f)==1461:data[coin]=f
 return [pd.DataFrame({k:v[key] for k,v in data.items()}) for key in ['open','close']]
def recent():
 return [pd.read_csv(root/(k+".csv.gz"),index_col=0,parse_dates=True) for k in ["open","close"]]
rows=[];logs=[];models=[]
def replay(o,c,start,label):
 assert o.index.equals(pd.date_range(o.index[0],o.index[-1])) and (o>0).all().all() and (c>0).all().all()
 print(label,len(o.columns),o.index[0],o.index[-1])
 # previous UTC close, skip one full day for processing
 ret=c.pct_change()
 features=[c.pct_change(n) for n in (1,7,28,84)]+[ret.rolling(28).std(),c/c.rolling(84).max()-1]
 X=np.stack([v.rank(axis=1,pct=True).shift(2).values-.5 for v in features],axis=-1)
 px=o.values
 first=o.index.searchsorted(pd.Timestamp(start))
 w=len(o.columns);k=max(2,w//5)
 targets=[]
 for i in range(first,len(o)-8,7):
  # purge final week until its closing price is known
  ix=np.arange(i-14,85,-7)
  assert ix.max()+7<=i-7 and np.isfinite(X[ix]).all()
  y=np.clip(px[ix+7]/px[ix]-1,-.3,.3)
  y-=y.mean(axis=1,keepdims=True)
  a=X[ix].reshape(-1,6)
  coef=np.linalg.solve(a.T@a+.02*len(a)*np.eye(6),a.T@y.ravel())
  models.append([label,o.index[i],o.index[ix.max()+7],*coef])
  score=X[i]@coef
  def basket(rank):
   idx=np.argsort(rank);v=np.zeros(w);v[idx[-k:]]=.075/k;v[idx[:k]]=-.075/k;return v
  pairs=basket(score)
  trend=(c.iloc[i-2]/c.iloc[i-86]-1).values
  targets.append((i,{'ridge':pairs,'momentum':basket(trend),'reversal':basket(-X[i,:,1]),'trend':np.sign(trend)*.15/w,'spot':np.ones(w)*.15/w,'filtered':pairs*(np.sign(pairs)==np.sign(trend))}))
 for policy in targets[0][1]:
  for mode,delay,mult in [('base',0,1),('double',0,2),('late',1,1)]:
   eq=peak=10000.;dd=0;pn=[]
   for i,choices in targets:
    weights=choices[policy];j=i+delay
    rel=px[j+1:j+8]/px[j]
    fees=(1+rel)*.002*abs(weights)+np.arange(1,8)[:,None]*.0006*np.maximum(-weights,0)
    path=((rel-1)*weights-mult*fees).sum(axis=1)
    nav=eq*(1+path);peaks=np.maximum.accumulate(np.r_[peak,nav])[1:];peak=peaks[-1]
    dd=max(dd,max(1-nav/peaks));pn.append(nav[-1]-eq);eq=nav[-1]
    logs.append([label,policy,mode,o.index[j],o.index[j+7],pn[-1],eq,dd,' '.join(f'{s}={v:.8g}' for s,v in zip(o.columns,weights) if v)])
   p=np.array(pn)
   rows.append([label,policy,mode,len(p),sum(p>0),eq/100-100,100*dd,p.sum()-sum(sorted(p)[-3:]),p[p>0].sum()/-p[p<0].sum()])
if __name__=='__main__':
 replay(*recent(),'2025-01-01','recent')
 replay(*early(),'2022-01-01','earlier')
 for name,data,cols in [('results',rows,'panel policy mode weeks wins return_pct dd_pct pnl_ex3 pf'),('weekly',logs,'panel policy mode entry exit pnl equity dd weights'),('models',models,'panel decision last_label ret1 ret7 ret28 ret84 vol draw')]:
  df=pd.DataFrame(data,columns=cols.split());df.to_csv(root/(name+'.csv'),index=False)
  if name=='results':print(df.pivot(index=['panel','policy'],columns='mode',values='return_pct').round(2))
