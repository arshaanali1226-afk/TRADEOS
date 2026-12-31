from .verify import historical,recent,pd,np,root,test,rows,book
from . import spot
if __name__=='__main__':
 h=historical();r=recent()
 universe=h[0].columns.intersection(r[0].columns)
 print(list(universe))
 data=[pd.concat([a.loc[:'2024',universe],b.loc['2025':,universe]]) for a,b in zip(h,r)]
 test(data,'continuous','2020-01-01','2026-12-28')
 test(data,'recent','2025-01-01','2026-12-28')
 df=pd.DataFrame(rows,columns='panel days rebalance_day cost return_pct dd_pct'.split())
 df.to_csv(root/'continuous.csv',index=False)
 print(df.query('days==200 and rebalance_day==1'))
 print(df.groupby(['panel','cost']).return_pct.agg(['min','median','max']))
 for name,st,en in [('2020-21','2020-01-01','2021-12-31'),('2024','2024-01-01','2024-12-31'),('continuous','2020-01-01','2026-12-28')]:
  spot.sim([f[['BTC','ETH']] for f in data][0],data[1][['BTC','ETH']],name,st,en)
 bench=pd.DataFrame(spot.rows,columns='panel basket policy mode return_pct dd_pct fees rebalance_days'.split()).query('basket=="BTC" and policy=="hold"')
 bench.to_csv(root/'btc.csv',index=False)
 print(bench.query('mode=="base"'))
