from .verify import historical,recent,pd,np,root
h=historical();r=recent()
u=h[0].columns.intersection(r[0].columns)
o,c=[pd.concat([a.loc[:'2024',u],b.loc['2025':,u]]) for a,b in zip(h,r)]
sig=(c>c.rolling(200).mean()).astype(float).where(c.rolling(200).mean().notna()).shift(2)
px=o.values
returns=c.pct_change(fill_method=None).values
rows=[];book=[]
for day in [1,8,15,22]:
 dates=[i for i,d in enumerate(o.index) if d>=pd.Timestamp('2020-01-01') and d.day==day]+[len(o)-1]
 signals=[]
 for i,j in zip(dates,dates[1:]):
  s=sig.iloc[i];w=np.zeros(len(u))
  if s.BTC:w[u.get_loc('BTC')]=.15
  else:
   weak=(s==0);weak.loc['BTC']=False;w=-.075*weak.values/max(1,weak.sum())
  vol=np.nanstd(np.nansum(returns[i-31:i-1]*w,axis=1),ddof=1)*np.sqrt(365)
  signals.append((i,j,w,vol))
 for cost in [1,2]:
  history={True:[],False:[]};features=[]
  for i,j,w,vol in signals:
   past=history[w.sum()>0][-12:]
   assert all(end<i for end,win in past[:-1])
   known=[win for end,win in past if end<i]
   accuracy=(sum(known)+4)/(len(known)+8)
   features.append((i,j,w,vol,accuracy))
   rel=px[j]/px[i]
   shadow=w@(rel-1)-cost*(abs(w)@(1+rel)*.002+.0006*np.sum(px[i:j]/px[i]@np.maximum(-w,0)))
   if abs(w).sum():history[w.sum()>0].append((j,shadow>0))
  for period,start in [('full',2020),('recent',2025)]:
   for policy in ['fixed','smaller','vol','accuracy','brake','combined','capped']:
    nav=peak=10000.;dd=fees=0;units=np.zeros(len(u));sizes=[]
    for i,j,w,vol,accuracy in features:
     if o.index[i].year<start:continue
     v=np.clip(.08/max(vol,1e-8),.25,2)
     a=2*accuracy
     brake=np.clip(1-(1-nav/max(peak,nav))/.15,.25,1)
     scale={'fixed':1,'smaller':.62,'vol':v,'accuracy':a,'brake':brake,'combined':min(2,v*a*brake),'capped':min(1,v*a*brake)}[policy]
     target=nav*scale*w/px[i];sizes.append(scale*abs(w).sum())
     fee=.002*cost*abs(target-units)@px[i]
     carry=np.cumsum(px[i:j]@np.maximum(-target,0))*.0006*cost
     eq=nav-fee+(px[i+1:j+1]-px[i])@target-carry
     close=0
     if j==len(o)-1:
      close=.002*cost*abs(target)@px[j];eq[-1]-=close
     marks=np.r_[nav-fee,eq if j==len(o)-1 else eq[:-1]]
     peaks=np.maximum.accumulate(np.r_[peak,marks])[1:];peak=peaks[-1];dd=max(dd,max(1-marks/peaks))
     assert marks.min()>0 and nav-target@px[i]-fee>0
     book.append([day,cost,period,policy,o.index[i],o.index[j],vol,accuracy,brake,scale,sizes[-1],eq[-1]-nav,eq[-1]])
     fees+=fee+carry[-1]+close;nav=eq[-1];units=target
    rows.append([day,cost,period,policy,nav,nav/100-100,100*dd,fees,100*np.mean(sizes)])
df=pd.DataFrame(rows,columns='day cost period policy equity return_pct dd_pct fees mean_gross_pct'.split())
base=pd.read_csv(root/'leverage.csv').query('multiplier==1')
for t in df.query('policy=="fixed" and day==1').itertuples():
 old=base[(base.costs==t.cost)&(base.panel==('continuous' if t.period=='full' else 'recent'))].iloc[0]
 assert np.allclose([t.return_pct,t.dd_pct],[old.return_pct,old.drawdown_pct])
df.to_csv(root/'sizing.csv',index=False)
pd.DataFrame(book,columns='day cost period policy entry exit volatility smoothed_win_rate brake multiplier gross pnl equity'.split()).to_csv(root/'sizes.csv',index=False)
print(df.query('day==1 and cost==1').round(2).to_string(index=False))
print(df.query('policy=="combined" or policy=="capped"').pivot(index=['period','policy','cost'],columns='day',values='return_pct').round(2))
