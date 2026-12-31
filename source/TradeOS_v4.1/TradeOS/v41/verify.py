from .weekly import pd,np,root,recent,early
def historical():
 data={}
 for sym in early()[0].columns:
  f=pd.concat([pd.read_csv(root/'data'/f'{sym}{y}.csv',names=['ts','open','close']) for y in [2019,2020,2022,2024]])
  f.index=pd.to_datetime(f.ts,unit='ms')
  data[sym]=f
 return [pd.DataFrame({s:f[k] for s,f in data.items()}) for k in ['open','close']]
rows=[];book=[]
def test(frames,label,start,end):
 o,c=frames
 ix=o.index.searchsorted(start);endidx=o.index.searchsorted(end)
 assert o.index.equals(pd.date_range(o.index[0],o.index[-1]))
 assert (o.iloc[ix:endidx+1]>0).all().all()
 for n in (150,200,250):
  # Require complete history. BCH begins late in 2019.
  valid=c.rolling(n).mean()
  signal=((c>valid)*1.).where(valid.notna()).shift(2)
  for offset in [0,7,14,21]:
   for cost in [1,2]:
    dates=[i for i in range(ix,endidx) if o.index[i].day==1+offset]+[endidx]
    nav=10000.;units=np.zeros(o.shape[1]);peak=nav;dd=0
    for i,j in zip(dates,dates[1:]):
     p=o.values[i];s=signal.iloc[i];w=np.zeros(len(s))
     if s.BTC:w[o.columns.get_loc('BTC')]=.15
     else:
      weak=(s==0);weak.loc['BTC']=False;w=-.075*weak.values/max(1,weak.sum())
     target=nav*w/p
     fee=.002*cost*np.abs(target-units)@p
     carry=np.cumsum(o.values[i:j]@np.maximum(-target,0))*.0006*cost
     equity=nav-fee+(o.values[i+1:j+1]-p)@target-carry
     if j==endidx:equity[-1]-=.002*cost*abs(target)@o.values[j]
     marks=np.r_[nav-fee,equity if j==endidx else equity[:-1]]
     peaks=np.maximum.accumulate(np.r_[peak,marks])[1:]
     peak=peaks[-1];dd=max(dd,np.max(1-marks/peaks))
     if n==200 and offset==0 and cost==1:
      book.append([label,o.index[i-2],o.index[i],o.index[j],equity[-1]-nav,equity[-1],' '.join(f'{k}={v:.6f}' for k,v in zip(o.columns,w) if v)])
     nav=equity[-1];units=target
    rows.append([label,n,offset+1,cost,nav/100-100,100*dd])
if __name__=='__main__':
 hist=historical()
 test(hist,'2020-21','2020-01-01','2021-12-31')
 test(hist,'earlier','2022-01-01','2023-12-31')
 test(hist,'2024','2024-01-01','2024-12-31')
 test(recent(),'recent','2025-01-01','2026-12-28')
 r=pd.DataFrame(rows,columns='panel days rebalance_day cost return_pct dd_pct'.split())
 r.to_csv(root/'sensitivity.csv',index=False)
 b=pd.DataFrame(book,columns='panel signal entry exit pnl equity weights'.split())
 b.to_csv(root/'switch.csv',index=False)
 core=r.query('days==200 and rebalance_day==1')
 old=pd.read_csv(root/'hedge_results.csv')
 for row in core.itertuples():
  if row.panel in ('earlier','recent'):
   match=old[(old.panel==row.panel)&(old.policy=='switch')&(old['mode']=={1:'base',2:'double'}[row.cost])]
   assert np.allclose(match.return_pct,row.return_pct) and np.allclose(match.dd_pct,row.dd_pct)
 assert (b.signal<b.entry).all()
 print(core.to_string(index=False))
 print(r.groupby(['panel','cost']).return_pct.agg(['min','median','max',lambda x:(x>0).sum()]))
 print(b.groupby('panel').pnl.agg(['sum','max',lambda x:(x>0).sum()]))
