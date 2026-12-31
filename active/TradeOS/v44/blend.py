from study import *
_,frames,funds=load()
l=pd.read_csv(P/'ledger.csv',parse_dates=['entry'])
idx=pd.date_range('2025-01-01','2026-12-29')
rows=[];series={}
for (policy,cost),df in l.groupby(['policy','cost']):
 sleeves=[]
 for shift,g in df.groupby('offset'):
  nav=pd.Series(np.nan,index=idx);nav.iloc[0]=10000.;eq=10000.
  for a in g.itertuples():
   t=a.entry
   assets=a.asset.split('+')
   rets=np.mean([path(frames[s],funds[s],t,cost)[0] for s in assets],axis=0)
   nav.loc[t:t+pd.Timedelta(days=7)]=eq*(1+a.size*rets)
   eq=eq*(1+a.size*rets[-1])
   assert np.isclose(eq,a.equity)
  sleeves.append(nav.ffill())
 assert len(sleeves)==7
 curve=pd.concat(sleeves,axis=1).mean(axis=1)
 series[policy+str(cost)]=curve
 rows.append([policy,cost,curve.iloc[-1]/100-100,100*(1-curve/curve.cummax().clip(lower=10000)).max(),curve.loc['2025-12-31']/100-100,100*(curve.iloc[-1]/curve.loc['2025-12-31']-1)])
pd.DataFrame(series).to_csv(P/'curves.csv')
df=pd.DataFrame(rows,columns='policy cost return_pct dd_pct year2025 year2026'.split())
df.to_csv(P/'blend.csv',index=False)
print(df.round(2).to_string(index=False))
