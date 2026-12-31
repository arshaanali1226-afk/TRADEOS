"""Seven-day exit transfer check, reranked solely within third panel."""
import signals5 as ss
from signals5 import ROOT,pd,np,read
from itertools import product
def main():
 ss.DATA=ROOT/'third'
 tickers='TAO ETHFI IO AXL TNSR REZ LISTA AEVO'.split()
 grid=pd.date_range('2025-01-01','2026-12-29',freq='4h')
 meta=[];op=[];fund=[];high=[];close=[];coins=[]
 for s in tickers:
  a,b=ss.retrieve(s);h=read(ss.DATA/(s+'.four'));f=read(ss.DATA/(s+'.fund'))
  valid=(a.index.equals(ss.dates) and b.index.equals(ss.dates) and h.index[:len(grid)].equals(grid) and
   f.index[0]<=grid[0] and f.index[-1]>=grid[-1] and f.index.to_series().diff().max()<=pd.Timedelta(hours=8) and (f[2]>0).all())
  meta.append([s,len(a),len(b),len(h),len(f),valid])
  if valid:
   assert np.allclose(b.reindex(grid[::6]),h[1].reindex(grid[::6]))
   coins.append(s)
   op.append(h[1].reindex(grid).values)
   high.append(h[2].reindex(grid).values)
   close.append(h[3].reindex(grid).values)
   fund.append((f[1]*f[2]).cumsum().reindex(grid,method='ffill').values)
 pd.DataFrame(meta,columns='asset spot futures four_h funding included'.split()).to_csv(ROOT/'third_coverage.csv',index=False)
 print(meta,flush=True)
 assert len(coins)>=4
 op,high,close,fund=map(lambda x:np.array(x).T,(op,high,close,fund))
 assert (op>0).all() and (high>=op).all() and (high>=close).all()
 scores=ss.eligible(coins)
 scores.to_csv(ROOT/'third_scores.csv.gz',index=False)
 results=[];journal=[];curves={}
 for wait,cost in product([4,12],[1,2]):
  events=[];last=0
  for t,g in scores[scores.eligible].groupby('date'):
   i=grid.get_loc(t);b=i+wait//4
   if b<last:continue
   for row in g.sort_values(['ev','asset'],ascending=False).itertuples():
    j=coins.index(row.asset)
    if close[b-1,j]>=op[i,j]:continue
    last=min(b+42,len(grid)-1);events.append((b,last,j));break
  for policy in ['strategy','matched_basket','weekly_basket']:
   nav=np.full(len(grid),np.nan);nav[0]=cash=10000.;pn=[]
   trades=events if policy!='weekly_basket' else [(i,i+42,0) for i in range(wait//4,len(grid)-42,42)]
   for b,e,j in trades:
    w=np.ones(len(coins))*.15/len(coins) if policy!='strategy' else np.eye(len(coins))[j]*.15
    r=op[b:e+1]/op[b];carry=(fund[b:e+1]-fund[b])/op[b]
    ret=1-r+carry-.002*cost;ret[-1]-=.002*cost*r[-1]
    stress=high[b:e]/op[b]
    assert (1+(1-stress+carry[:-1]-.002*cost)@w>.05*(stress@w)).all()
    path=cash*(1+ret@w)
    nav[b:e+1]=path
    pn.append(path[-1]-cash)
    journal.append([wait,cost,policy,grid[b],grid[e],coins[j] if policy=='strategy' else 'all',cash,pn[-1],path[-1]])
    cash=path[-1]
   nav=pd.Series(nav).ffill().values
   assert np.isclose(sum(pn),cash-10000)
   daily=np.diff(np.r_[10000,nav[6::6]])
   peak=np.maximum.accumulate(np.maximum(10000,nav))
   curves[f'{wait}_{cost}_{policy}']=nav[6::6]
   results.append([wait,cost,policy,len(pn),sum(v>0 for v in pn),cash,cash/100-100,100*(1-nav/peak).max(),daily.mean(),daily.min(),daily.max(),int((daily>=1000).sum()),nav[365*6]/100-100,100*(cash/nav[365*6]-1),(sum(pn)-sum(sorted([x for x in pn if x>0])[-3:]))/100])
 pd.DataFrame(curves,index=grid[6::6]).to_csv(ROOT/'third_daily.csv')
 pd.DataFrame(journal,columns='delay cost policy entry exit symbol start pnl end'.split()).to_csv(ROOT/'third_trades.csv',index=False)
 df=pd.DataFrame(results,columns='delay cost policy trades wins end return_pct dd_pct mean worst best cleared year1 year2 ex3'.split())
 df.to_csv(ROOT/'third_summary.csv',index=False)
 print(df.round(2).to_string(index=False))
if __name__=='__main__':main()
