from v41.verify import historical,recent,pd,np,root
from pathlib import Path
import joblib
root=Path('v43')
r=recent();names=historical()[0].columns.intersection(r[0].columns)
extra={s:pd.read_csv(root/(s+'.csv'),names=['t','o','c']) for s in 'SUI SEI FET WLD PEPE SHIB'.split()}
for f in extra.values():f.index=pd.to_datetime(f.t,unit='ms')
outside=[pd.DataFrame({s:f[k] for s,f in extra.items()}) for k in 'oc']
def design(o,c):
 assert o.index.equals(c.index) and o.index.equals(pd.date_range(o.index[0],o.index[-1]))
 assert (o.loc['2020':]>0).all().all()
 feats=[c.pct_change(n,fill_method=None) for n in (1,3,7,14,28,90)]
 feats+=[c.pct_change(fill_method=None).rolling(n).std() for n in (7,28)]
 feats+=[c/c.rolling(90).max()-1,c/c.rolling(50).mean()-1]
 return np.stack([x.shift(2).values for x in feats],axis=2)
model,prior=joblib.load(root/'frozen.joblib')[7,-1]
rows=[];logs=[]
for label,(o,c) in [('external',outside),('core',[f[names] for f in r]),('reserved',[f.drop(columns=names) for f in r])]:
 ids=np.arange(o.index.searchsorted('2025-01-01'),len(o)-7,7)
 x=design(o,c)[ids];pred=model.predict(x.reshape(-1,10)).reshape(len(ids),-1,2)
 for mode in ['model','equal','matched','late']:
  for cost in [1,2]:
   nav=peak=10000.;dd=0;pn=[]
   for i,(prob,ev) in zip(ids,pred.transpose(0,2,1)):
    ranks=np.where((prob>prior)&(ev>.002),ev,-np.inf)
    if mode!='equal' and not np.isfinite(ranks.max()):continue
    w=np.ones(len(ev))*.15/len(ev) if mode in ("matched","equal") else np.eye(len(ev))[ranks.argmax()]*.15
    if mode=="late":i+=1
    assert i+7<len(o)
    rel=o.values[i:i+8]/o.values[i]
    charges=.002*w.sum()+np.r_[0,.0006*np.cumsum(rel[:-1]@w)]
    charges[-1]+=.002*rel[-1]@w
    eq=nav*(1+(1-rel)@w-cost*charges)
    peaks=np.maximum.accumulate(np.r_[peak,eq])[1:];peak=peaks[-1];dd=max(dd,max(1-eq/peaks))
    logs.append([label,mode,cost,o.index[i],o.index[i+7],o.columns[w.argmax()] if mode in ("model","late") else "basket",eq[-1]-nav,eq[-1]])
    pn.append(eq[-1]-nav);nav=eq[-1]
   rows.append([label,mode,cost,len(pn),sum(z>0 for z in pn),nav/100-100,dd*100,sum(pn)-sum(sorted(pn)[-3:])])
df=pd.DataFrame(rows,columns='panel policy cost trades wins return_pct dd_pct net_ex3'.split())
df.to_csv(root/'short_test.csv',index=False)
print(df.round(2).to_string(index=False))
log=pd.DataFrame(logs,columns='panel policy cost entry exit asset pnl equity'.split())
log.to_csv(root/'short_ledger.csv',index=False)
for p in ['core','external']:
 a=pd.read_csv(root/'results.csv').query('panel==@p and days==7 and policy=="short"')
 b=df.query('panel==@p and policy=="model"')
 assert np.allclose(a.return_pct,b.return_pct)
s=log.query('policy=="model" and cost==1')
print(s.groupby(['panel',s.entry.dt.year]).pnl.sum())
print(s.groupby('panel').asset.nunique())
