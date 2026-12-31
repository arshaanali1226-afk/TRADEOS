from study import load,P,pd,np
c,d,f=load()
a=pd.read_csv(P/'persistence_signals.csv',parse_dates=['entry']).sort_values('entry')
base=pd.read_csv(P/'persistence_results.csv')
vol=c.pct_change().rolling(28).std().shift(2)
policies=['fixed','target','trail','reversal','extend','combined']
grid=c.loc['2025':].index
def exit_rule(price,sigma,policy):
 # Observe daily opens through k-1 only. Execute on k.
 for k in range(2,len(price)):
  past=price[:k];low=past.min();x=past[-1]
  if policy in ['target','combined'] and x<=1-2*sigma:return k,'target'
  if policy in ['trail','combined'] and low<=1-sigma and x>=low+sigma:return k,'trail'
  if policy in ['reversal','combined'] and k>=3 and x>past[-2]>past[-3]:return k,'reversal'
  if k>=7:
   if policy not in ['extend','combined']:return k,'time'
   if not (x<1 and x<past[-3]):return k,'fade'
   if k==14:return k,'maximum'
 return len(price)-1,'data end'
cache={}
for r in a.itertuples():
 t=r.entry;s=r.asset
 p=d[s].open.loc[t:].iloc[:15];rel=p.values/p.iloc[0]
 q=f[s];flow=(q.rate*q.mark).loc[lambda z:(z.index>t)&(z.index<=p.index[-1])]
 funding=flow.cumsum().reindex(p.index,method='ffill').fillna(0).values/p.iloc[0]
 assert np.isclose(1-rel[7]+funding[7]-.002*(1+rel[7]),r.realized)
 for policy in policies:
  k,reason=exit_rule(rel,vol.at[t,s],policy)
  for cost in [1,2]:
   ret=1-rel[:k+1]+funding[:k+1]-.002*cost
   ret[-1]-=.002*cost*rel[k]
   cache[t,policy,cost]=(k,reason,ret)
rows=[];log=[];curves={};metrics=[]
for group,g in [('filter',a[a.keep]),('baseline',a)]:
 for policy in policies:
  for cost in [1,2]:
   sleeves=[];pn=[];skips=0
   for offset in range(7):
    nav=pd.Series(np.nan,index=grid);nav.iloc[0]=eq=peak=10000.;dd=0;last=grid[0];trades=[]
    for r in g[g.offset==offset].itertuples():
     t=r.entry
     if t<last:skips+=1;continue
     k,why,ret=cache[t,policy,cost]
     last=t+pd.Timedelta(days=k)
     marks=eq*(1+.15*ret)
     nav.loc[t:last]=marks
     peaks=np.maximum.accumulate(np.r_[peak,marks])[1:]
     peak=peaks[-1];dd=max(dd,max(1-marks/peaks))
     pnl=marks[-1]-eq;pn.append(pnl);trades.append(pnl)
     log.append([group,policy,cost,offset,t,last,r.asset,why,k,pnl,ret[-1],marks[-1]])
     eq=marks[-1]
    sleeves.append(nav.ffill())
    rows.append([group,policy,cost,offset,len(trades),eq/100-100,100*dd])
    if policy=='fixed':
     old=base.query('policy==@group and cost==@cost and offset==@offset').iloc[0]
     assert np.allclose([eq/100-100,100*dd],[old.return_pct,old.dd_pct])
   curve=pd.concat(sleeves,axis=1).mean(axis=1)
   curves[group+'_'+policy+str(cost)]=curve
   wins=[v for v in pn if v>0];losses=[v for v in pn if v<0]
   metrics.append([group,policy,cost,len(pn),skips,len(wins),np.mean(wins),np.mean(losses),-sum(wins)/sum(losses),curve.iloc[-1]/100-100,100*(1-curve/curve.cummax().clip(lower=10000)).max(),(sum(pn)-sum(sorted(wins)[-3:]))/700,(curve.iloc[-1]/curve.loc['2025-12-31']-1)*100])
pd.DataFrame(curves).to_csv(P/'exit_curves.csv')
for file,data,cols in [('ledger',log,'group policy cost offset entry exit asset reason days pnl net_fraction equity'),('schedules',rows,'group policy cost offset count return_pct dd_pct'),('summary',metrics,'group policy cost trades blocked wins avg_win avg_loss pf return_pct dd_pct ex3_pct y2026')]:
 df=pd.DataFrame(data,columns=cols.split());df.to_csv(P/('exit_'+file+'.csv'),index=False)
print(df.query('group=="filter" or cost==1').round(2).to_string(index=False))
