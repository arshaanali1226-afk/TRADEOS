"""Offline empirical policy. Run from TradeOS with python -m v4.train."""
from v34.study import candidates,universe,trade,np,pd,Path,stats
out=Path('v4')
x=universe()
ts=pd.to_datetime(x['close'].index,unit='ms')
d,ema,flow=candidates(x)
b=np.stack([x[k].values for k in ['open','low','high','close']],axis=2)
d=d[d.entry+19<=len(ts)].copy()
d['time']=ts[d.entry]
d['symbol']=x['close'].columns[d.asset]
d['trend']=d.drift>0
d['volatile']=d.risk>=.035
keys=['rule','side','trend','volatile']
def play(r,k,mode='base'):
 return trade(b,ema,flow,r,k=='dynamic',int(mode=='late'),2 if mode=='double' else 1)
styles=['fixed','dynamic']
for k in styles:
 d[k]=[play(r,k)[3][-1] for r in d.itertuples()]
 d[k+'win']=(d[k]>0).astype(float)
 d[k+'sq']=d[k]**2
fields=[k+t for k in styles for t in ['','win','sq']]
def learn(a):
 # 200 pooled pseudo-observations. Conservative margin is heuristic.
 groups=a.groupby(keys,observed=True)
 n=groups.size()
 m=(groups[fields].sum()+200*a[fields].mean()).div(n+200,axis=0)
 for k in styles:
  m[k+'score']=m[k]-2*np.sqrt((m[k+'sq']-m[k]**2).clip(lower=0)/n)
 m['support']=n
 return m.add_prefix('est_')
learn(d).to_csv(out/'model.csv')
parts=[]
for month,g in d[d.time>='2025-01-01'].groupby(d.time.dt.to_period('M')):
 a=d[d.entry+18<=g.entry.min()]
 assert a.entry.max()+17<g.entry.min()
 p=g.join(learn(a),on=keys)
 p['cutoff']=ts[a.entry.max()+17]
 for k in styles:p[k+'prior']=a[k+'win'].mean()
 parts.append(p)
h=pd.concat(parts)
h['style']=np.where(h.est_fixedscore>h.est_dynamicscore,'fixed','dynamic')
h['score']=h[['est_fixedscore','est_dynamicscore']].max(axis=1)
h['score']=h.score.where(h.est_support>=100,-1)
h['status']='below threshold'
log=[];rows=[]
for mode in ['base','protected','late','double']:
 eq=peak=10000.;dd=0;last=-1;records=[]
 for r in h[h.score>0].sort_values(['entry','score'],ascending=[True,False]).itertuples():
  reason='halt' if mode=='protected' and dd>=.05 else 'occupied or outranked' if r.entry<=last else 'accepted'
  if mode=='base':h.at[r.Index,'status']=reason
  if reason!='accepted':continue
  i,last,why,path,v=play(r,r.style,mode)
  w=min(.15,.005/(r.risk+.004))
  nav=eq*(1+w*path)
  peaks=np.maximum.accumulate(np.r_[peak,nav])[1:]
  peak=peaks[-1];dd=max(dd,(1-nav/peaks).max())
  records.append(dict(mode=mode,time=ts[i],exit_time=ts[last],symbol=r.symbol,rule=r.rule,side=r.side,style=r.style,reason=why,weight=w,pnl=nav[-1]-eq,equity=nav[-1],dd=dd))
  eq=nav[-1]
 log.extend(records)
 rows.append(dict(mode=mode,**stats(records)))
pd.DataFrame(log).to_csv(out/'ledger.csv',index=False)
h.to_csv(out/'decisions.csv.gz',index=False)
res=pd.DataFrame(rows)
res.to_csv(out/'results.csv',index=False)
print(res.to_string(index=False))
print(len(d),len(h),h.status.value_counts())
for k in styles:
 y=h[k+'win']
 print(k,'Brier vs prior',((y-h['est_'+k+'win'].fillna(h[k+'prior']))**2).mean(),((y-h[k+'prior'])**2).mean())
