import pandas as pd,numpy as np
d=pd.read_csv('v4/decisions.csv.gz',parse_dates=['time','cutoff'])
l=pd.read_csv('v4/ledger.csv')
assert (d.cutoff<d.time).all() and len(d)==32504
a=d[d.status=='accepted'].sort_values('time')
t=l[l['mode']=='base']
assert len(a)==len(t)
assert np.allclose(np.where(a['style']=='fixed',a.fixed,a.dynamic)*t.weight.to_numpy()*(t.equity-t.pnl).to_numpy(),t.pnl)
for r in pd.read_csv('v4/results.csv').itertuples():
 g=l[l['mode']==r.mode]
 assert len(g)==r.n and np.isclose(g.pnl.sum()/100,r.ret_pct)
 assert (g.time.values[1:]>g.exit_time.values[:-1]).all()
print(t.groupby(['side','style']).pnl.agg(['size','sum']))
print(t.groupby(t.time.str[:4]).pnl.sum())
print('Checks passed')
