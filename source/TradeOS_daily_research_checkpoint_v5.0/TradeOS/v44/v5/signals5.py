"""Reconstruct the fixed v4.9 eligibility rule without reading any forward returns."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from study import pd,np,signals,predict,prior
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
DATA=ROOT/'data'
ALT='ENA ZRO ZK STRK W ALT NOT SAGA'.split()
DEV='AAVE AVAX LINK NEAR SOL UNI GALA INJ LDO ORDI PENDLE STX'.split()
dates=pd.date_range('2024-09-01','2026-12-29')
grid=pd.date_range('2025-01-01','2026-12-29',freq='h')
def read(file):
 f=pd.read_csv(file,header=None,index_col=0)
 f.index=pd.to_datetime(f.index,unit='ms').round('min')
 assert f.index.is_unique and f.index.is_monotonic_increasing and np.isfinite(f.values).all(),file
 return f
def retrieve(s,dev=False):
 path=ROOT.parent/'fresh' if dev else DATA
 spot=read(path/(s+'.spot'))[1]
 if dev:op=pd.concat([read(path/(s+'.warm'))[1],read(path/(s+'.bars'))[1].iloc[::2]])
 else:op=read(path/(s+'.contract'))[1]
 return spot,op
def eligible(coins,dev=False):
 hist=[retrieve(s,dev) for s in coins]
 for frames in hist:
  for v in frames:assert v.index.equals(dates) and (v>0).all()
 c=pd.DataFrame({s:x[0] for s,x in zip(coins,hist)})
 p=np.column_stack([x[1] for x in hist])
 delta=c.pct_change()
 basket=delta.median(axis=1)
 features=[c.pct_change(n) for n in (1,3,7,14,28)]
 features.extend([delta.rolling(14).std(),(delta<0).rolling(14).mean(),c/c.rolling(28).max()-1,c.pct_change(7)/delta.abs().rolling(7).sum(),delta.sub(basket,axis=0).rolling(7).sum(),pd.DataFrame(np.tile((delta<0).mean(axis=1).rolling(7).mean().values[:,None],(1,len(coins))),index=c.index,columns=c.columns)])
 X=np.stack([a.shift(2).values for a in features],axis=2)
 Z=signals(c)
 Y=np.stack([p[i+1:i+8]<p[i] for i in range(len(c)-7)])
 Y=(Y.sum(axis=1)>=4)&Y[:,-1]
 start=dates.get_loc(grid[0]);end=len(dates)-1
 rows=[]
 for month in dates[start:end-6].to_period('M').unique():
  cut=dates.searchsorted(month.start_time)-2
  idx=np.arange(30,cut-6)
  model=make_pipeline(StandardScaler(),LogisticRegression(C=.01,max_iter=500)).fit(X[idx].reshape(-1,11),Y[idx].ravel())
  for i in range(dates.searchsorted(month.start_time),min(end-6,dates.searchsorted(month.end_time))):
   assert idx[-1]+7<=i-2
   persist=model.predict_proba(X[i])[:,1]
   for j,s in enumerate(coins):
    prob,ev=predict(Z[i-2,j])
    ok=prob>prior and ev>.002 and persist[j]>=.5
    rows.append((dates[i],s,prob,ev,persist[j],ok,Z[i-2,j,7],dates[idx[-1]+7]))
 return pd.DataFrame(rows,columns='date asset probability ev persistence eligible sigma last_training_outcome'.split())
def windows(frame):
 jobs=[]
 for s,g in frame[frame.eligible].groupby('asset'):
  end=pd.Timestamp('1900-01-01')
  for t in g.date:
   if t>end:
    end=t+pd.Timedelta(days=46)
    jobs.append([s,t.value//10**6])
 return jobs
if __name__=='__main__':
 import json
 coverage=[]
 for s in ALT:
  a,b=retrieve(s)
  ok=a.index.equals(dates) and b.index.equals(dates) and (a>0).all() and (b>0).all()
  coverage.append((s,len(a),len(b),ok))
 print(coverage,flush=True)
 pd.DataFrame(coverage,columns=['asset','spot','contract','complete']).to_csv(ROOT/'coverage.csv',index=False)
 fresh=eligible([s for s,_,_,ok in coverage if ok])
 fresh.to_csv(ROOT/'transfer.csv.gz',index=False)
 (ROOT/'windows.json').write_text(json.dumps(windows(fresh)))
 print(len(windows(fresh)),fresh.eligible.sum(),flush=True)
 dev=eligible(DEV,True)
 ref=pd.read_csv(ROOT.parent/'transfer_signals.csv.gz',parse_dates=['date']).query("panel=='pooled' and side==-1")
 j=dev.merge(ref,on=['asset','date'],validate='one_to_one')
 assert len(dev)==len(j)==len(ref)
 for col in ['ev','probability','persistence','eligible']:
  assert np.allclose(j[col+'_x'],j[col+'_y'])
 dev.to_csv(ROOT/'dev.csv.gz',index=False)
 print(len(dev),'archived signal rows reproduced')
