from .verify import historical,recent,pd,np,root
h=historical();r=recent()
u=h[0].columns.intersection(r[0].columns)
o,c=[pd.concat([a.loc[:'2024',u],b.loc['2025':,u]]) for a,b in zip(h,r)]
valid=c.rolling(200).mean()
sig=((c>valid)*1.).where(valid.notna()).shift(2)
px=o.values
rows=[];book=[]
for label,start in [('continuous','2020-01-01'),('recent','2025-01-01')]:
 dates=[i for i,d in enumerate(o.index) if d>=pd.Timestamp(start) and d.day==1]+[len(o)-1]
 for scale in [1,2,3,5,1/.15,8,10,2/.15,3/.15,5/.15,-1,-2,-3,-5]:
  for cost in [1,2]:
   nav=peak=10000.;units=np.zeros(len(u));dd=charges=0;halt=''
   for i,j in zip(dates,dates[1:]):
    p=px[i];s=sig.iloc[i];w=np.zeros(len(u))
    if s.BTC:w[u.get_loc('BTC')]=.15
    else:
     weak=(s==0);weak.loc['BTC']=False;w=-.075*weak.values/max(1,weak.sum())
    target=nav*(scale if scale>0 else -scale/(.15 if s.BTC else .075))*w/p
    fee=.002*cost*abs(target-units)@p
    cash=nav-target@p-fee
    financing=cost*(px[i:j]@np.maximum(-target,0)*.0006+max(0,-cash)*.10/365)
    eq=nav-fee+(px[i:j+1]-p)@target-np.r_[0,financing.cumsum()]
    gross=px[i:j+1]@abs(target)
    breach=np.flatnonzero(eq<=.05*gross)
    k=int(breach[0]) if len(breach) else j-i
    if len(breach):halt=str(o.index[i+k].date())
    close=.002*cost*gross[k] if halt or j==len(o)-1 else 0
    marks=eq[:k+1].copy() if halt or j==len(o)-1 else eq[:k].copy()
    marks[-1]-=close
    peaks=np.maximum.accumulate(np.r_[peak,marks])[1:]
    peak=peaks[-1];dd=max(dd,np.max(1-marks/peaks))
    charges+=fee+close+financing[:k].sum()
    book.append([label,scale,cost,o.index[i],o.index[i+k],nav,eq[k]-close,dd,halt])
    nav=eq[k]-close;units=target
    if halt:break
   rows.append([label,scale,cost,nav,nav/100-100,dd*100,charges,halt])
df=pd.DataFrame(rows,columns='panel multiplier costs ending return_pct drawdown_pct charges margin_exit'.split())
for row in pd.read_csv(root/'continuous.csv').query('days==200 and rebalance_day==1').itertuples():
 a=df[(df.panel==row.panel)&(df.multiplier==1)&(df.costs==row.cost)].iloc[0]
 assert np.allclose([a.return_pct,a.drawdown_pct],[row.return_pct,row.dd_pct])
df.to_csv(root/'leverage.csv',index=False)
pd.DataFrame(book,columns='panel multiplier costs entry exit start_equity end_equity max_dd_fraction margin_exit'.split()).to_csv(root/'leverage_months.csv',index=False)
print(df.query('costs==1').round(2).to_string(index=False))
print(df.query('costs==2').return_pct.round(2).tolist())
