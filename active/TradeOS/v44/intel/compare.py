"""Read-only prospective comparison. All times UTC."""
from pathlib import Path
import pandas as pd,numpy as np
P=Path(__file__).resolve().parent
utc=lambda x:pd.to_datetime(x,utc=True)
events=pd.concat([pd.read_csv(p) for p in sorted(P.glob('*/events.csv'))],ignore_index=True)
events['first']=utc(events.first_available_utc)
cal=events.query("event_type=='schedule_us_cpi' and market=='crypto'").copy()
cal['release']=utc(cal.event_utc)
cal['month']=cal.release.dt.strftime('%Y-%m')
def gate(entry,recorded,sym):
 t=utc(entry);r=utc(recorded);end=t+pd.Timedelta('7d')
 assert r<t
 known=cal[(cal['first']<r)&cal.instruments.str.split(',').apply(lambda z:sym in z or sym=='cash')]
 months=set(pd.date_range(t,end-pd.Timedelta(seconds=1),freq='D').strftime('%Y-%m'))
 if not months.issubset(set(known.month)):return 'uncovered'
 snapshots=known.sort_values('first').drop_duplicates('month',keep='last')
 return 'cash' if ((snapshots.release>=t)&(snapshots.release<end)).any() else 'same'
def metrics(net):
 equity=10000+np.cumsum(net);peak=np.maximum.accumulate(np.maximum(10000,equity))
 return [len(net),np.mean(net),np.median(net),np.mean(net>=1000),np.min(net),100*max(1-equity/peak),equity[-1]]
if __name__=='__main__':
 import sys
 sys.path.insert(0,str(P.parent))
 from study import load
 c,ds,fs=load()
 f=pd.read_csv(P.parent/'forecasts.csv')
 out=pd.read_csv(P.parent/'outcomes.csv')
 assert f.entry.is_unique and out.entry.is_unique
 tests=[('2026-12-31','2026-12-30 15:36','JTO','uncovered'),('2027-01-07','2026-12-31 04:19:15','JTO','uncovered'),('2027-01-07','2027-01-06','JTO','cash'),('2027-01-14','2027-01-13','JTO','same'),('2027-01-28','2027-01-27','JTO','uncovered'),('2027-01-07','2027-01-06','NIFTY50','uncovered')]
 for t,r,s,expect in tests:assert gate(t,r,s)==expect
 assert not (events['first']<utc(f.recorded.iloc[0])).any()
 print('Six timestamp, availability, coverage and instrument checks passed. No events eligible for first forecast.')
 pairs=[];weekly=[]
 for a in f.sort_values('entry').itertuples():
  if a.entry<'2027-01-07' or a.entry not in out.entry.values:continue
  g=gate(a.entry,a.recorded,a.choice)
  if g=='uncovered':continue
  weekly.append([a.entry,g])
  t=pd.Timestamp(a.entry);ix=pd.date_range(t,periods=8)
  for cost in [1,2]:
   raw=np.zeros(7)
   if a.choice!='cash':
    p=ds[a.choice].open.loc[ix].values;z=fs[a.choice]
    assert z.index.max()>=ix[-1] and z.index.min()<=ix[0]
    cf=(z.mark*z.rate).cumsum().reindex(ix,method='ffill').values
    raw=.15*(1-p[1:]/p[0]+(cf[1:]-cf[0])/p[0]-.002*cost)
    raw[-1]-=.15*.002*cost*p[-1]/p[0]
   if cost==1:assert np.isclose(raw[-1],out.loc[out.entry==a.entry,'realized'].iloc[0])
   for name,path in [('technical',raw),('context',raw if g=='same' else np.zeros(7))]:
    pairs.append((name,cost,a.entry,path))
 results=[]
 for name in ['technical','context','cash']:
  for cost in [1,2]:
   bal=10000;series=[]
   for tag,k,t,path in pairs:
    if tag!=('technical' if name=='cash' else name) or k!=cost:continue
    if name=='cash':path=np.zeros(7)
    series.extend(bal*np.diff(np.r_[0,path]));bal*=1+path[-1]
   if series:results.append([name,cost,*metrics(np.array(series))])
 pd.DataFrame(results,columns='policy cost days mean median target_fraction worst drawdown_pct end'.split()).to_csv(P/'paired_results.csv',index=False)
 pd.DataFrame(weekly,columns=['entry','action']).to_csv(P/'paired_weeks.csv',index=False)
 print('Resolved pairs',len(weekly))
