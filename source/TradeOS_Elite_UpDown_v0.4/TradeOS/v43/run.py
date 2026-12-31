from v41.verify import historical,recent,pd,np
from sklearn.ensemble import RandomForestRegressor
from pathlib import Path
import joblib
root=Path('v43')
h=historical();r=recent()
names=h[0].columns.intersection(r[0].columns)
core=[pd.concat([a.loc[:'2024',names],b.loc['2025':,names]]) for a,b in zip(h,r)]
extra={}
for s in 'SUI SEI FET WLD PEPE SHIB'.split():
 f=pd.read_csv(root/(s+'.csv'),names=['t','o','c'])
 f.index=pd.to_datetime(f.t,unit='ms')
 assert f.index.equals(pd.date_range('2024-06-01','2026-12-28'))
 extra[s]=f
assert not set(extra)&set(r[0])
outside=[pd.DataFrame({s:f[k] for s,f in extra.items()}) for k in 'oc']
def design(o,c):
 assert o.index.equals(c.index) and o.index.equals(pd.date_range(o.index[0],o.index[-1]))
 assert (o.loc['2020':]>0).all().all()
 feats=[c.pct_change(n,fill_method=None) for n in (1,3,7,14,28,90)]
 feats+=[c.pct_change(fill_method=None).rolling(n).std() for n in (7,28)]
 feats+=[c/c.rolling(90).max()-1,c/c.rolling(50).mean()-1]
 return np.stack([x.shift(2).values for x in feats],axis=2)
def outcome(o,i,n,side,cost=1):
 rel=o[i+n]/o[i]
 carry=sum(o[i+k]/o[i] for k in range(n))*.0006 if side<0 else 0
 return side*(rel-1)-cost*(.002*(1+rel)+carry)
rows=[];logs=[];audit=[];models={}
X=design(*core)
for n in [1,7,28]:
 # common training set, every possible entry with resolved exit before 2025
 ix=np.arange(0,core[0].index.searchsorted('2025-01-01')-n)
 good=np.isfinite(X[ix]).all(axis=2)
 assert core[0].index[ix[-1]+n]<pd.Timestamp('2025-01-01')
 for side in [1,-1]:
  y=outcome(core[0].values,ix,n,side)[good]
  Y=np.column_stack([y>0,np.clip(y,-.5,.5)])
  model=RandomForestRegressor(n_estimators=48,max_depth=6,min_samples_leaf=150,max_features=.7,random_state=43,n_jobs=3)
  models[n,side]=model.fit(X[ix][good],Y),Y[:,0].mean()
 print('fit',n,good.sum(),flush=True)
joblib.dump(models,root/'frozen.joblib',compress=3)
# Run via python -m v43.run
for panel,(o,c) in [('core',core),('external',outside)]:
 x=design(o,c);p=o.values
 for n in [1,7,28]:
  ids=np.arange(o.index.searchsorted('2025-01-01'),len(o)-n,n)
  assert np.isfinite(x[ids]).all()
  pred={}
  for side in [1,-1]:
   model,prior=models[n,side]
   pred[side]=model.predict(x[ids].reshape(-1,10)).reshape(len(ids),len(o.columns),2)
   y=outcome(p,ids,n,side)
   prob,ev=pred[side].transpose(2,0,1)
   audit.append([panel,n,side,len(y.ravel()),prior,prob.mean(),(y>0).mean(),((prob-(y>0))**2).mean(),((prior-(y>0))**2).mean(),ev.mean(),y.mean()])
  choices=[]
  for t,i in enumerate(ids):
   ranks=[]
   for side in [1,-1]:
    for j,(prob,ev) in enumerate(pred[side][t]):
     # require above-prior probability and 20bp excess expected net return
     passed=prob>models[n,side][1] and ev>.002
     if passed:ranks.append((ev,side,j))
   picks={key:max([r for r in ranks if key*r[1]>=0],default=(0,0,0))[1:] for key in [0,1,-1]}
   choices.append(picks)
   for side in [1,-1]:
    realized=outcome(p,i,n,side)
    for j,(prob,ev) in enumerate(pred[side][t]):
     logs.append([panel,n,o.index[i],o.index[i+n],o.columns[j],side,prob,ev,realized[j],(side,j)==picks[0],x[i,j,4]>0])
  for policy in ['agent','long','short','trend','basket','cash']:
   for cost in [1,2]:
    nav=peak=10000.;dd=0;pn=[]
    for t,i in enumerate(ids):
     w=np.zeros(len(o.columns))
     if policy in ['agent','long','short']:
      side,j=choices[t][{'agent':0,'long':1,'short':-1}[policy]]
      w[j]=.15*side
     if policy=='trend':w=.15*np.sign(x[i,:,4])/len(w)
     if policy=='basket':w[:]=.15/len(w)
     if not abs(w).sum():continue
     rel=p[i:i+n+1]/p[i]
     fees=np.full(n+1,.002*abs(w).sum());fees[-1]+=.002*rel[-1]@abs(w)
     fees[1:]+=.0006*np.cumsum(rel[:-1]@np.maximum(-w,0))
     eq=nav*(1+(rel-1)@w-cost*fees)
     assert eq.min()>0
     peaks=np.maximum.accumulate(np.r_[peak,eq])[1:];peak=peaks[-1];dd=max(dd,max(1-eq/peaks))
     pn.append(eq[-1]-nav);nav=eq[-1]
    rows.append([panel,n,policy,cost,len(ids),len(pn),sum(z>0 for z in pn),nav/100-100,dd*100,sum(pn)-sum(sorted([z for z in pn if z>0])[-3:])])
for file,data,fields in [('results.csv',rows,'panel days policy cost periods trades wins return_pct dd_pct net_ex3'),('audit.csv',audit,'panel days side samples prior forecast actual brier prior_brier ev actual_return'),('decisions.csv.gz',logs,'panel days entry exit symbol side probability ev realized selected uptrend')]:
 df=pd.DataFrame(data,columns=fields.split());df.to_csv(root/file,index=False)
 if file=='results.csv':
  print(df.query('cost==1').pivot(index=['panel','days'],columns='policy',values='return_pct').round(2).to_string())
  print(df.query('policy=="agent"').round(2).to_string(index=False))
 if file=='audit.csv':print('brier wins',sum(df.brier<df.prior_brier))
 if file.startswith('decisions'):
  a=df[df.selected]
  assert a.groupby(['panel','days','entry']).size().max()==1
  print(a.groupby(['panel','side','uptrend']).realized.agg(['size','mean']))
