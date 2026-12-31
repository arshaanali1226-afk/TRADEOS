from .agent import *
from v32.universe import universe
x=universe()
c=x['close']
trend=c[c.index%86400000==72000000].pct_change(10).reindex(c.index,method='ffill')
flow=x['buy'].rolling(3).sum()/x['volume'].rolling(3).sum()-.5
d=pd.read_csv('v32/combined_trades.csv').query('mode=="agent" and delay==0').copy()
def flags(r):
    t=c.index.get_loc(pd.Timestamp(r.decision).value//1000000)-1
    z=x['low' if r.side==1 else 'high'][r.asset].iloc[t-55:t].values
    near=abs(z/c[r.asset].iloc[t]-1)<abs(r.stop/r.entry-1)*.5
    return int(trend[r.asset].iloc[t]*r.side>0)+int(flow[r.asset].iloc[t]*r.side>0)+int(sum(near & ~np.r_[False,near[:-1]])>=2)
d['confirmations']=d.apply(flags,axis=1)
s=d.groupby('confirmations').pnl.agg(['size','sum','mean'])
print(s)
s.to_csv(OUT/'attribution.csv')
