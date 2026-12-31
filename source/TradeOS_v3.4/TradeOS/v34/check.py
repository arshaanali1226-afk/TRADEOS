from .study import *
d=pd.read_csv(OUT/'ledger.csv')
for m,g in d.groupby('mode'):
    assert (g.time.values[1:]>g.exit_bar.values[:-1]).all()
    np.testing.assert_allclose(g.pnl.cumsum()+10000,g.equity)
    assert g.prob.between(0,1).all() and (g.ev>0).all()
g=d[d['mode']=='dynamic']
print('same entries dynamic fixed',g.pnl.sum(),g.same_entry_fixed_pnl.sum(),sum(g.reason=='reverse'))
print('halt',d[d['mode']=='protected'].exit_bar.iloc[-1])
x=universe()
a={k:v.iloc[:500,:3] for k,v in x.items()}
p=candidates(a)[0]
pd.testing.assert_frame_equal(p[p.bar<350],candidates({k:v.iloc[:350] for k,v in a.items()})[0])
ts=pd.to_datetime(x['close'].index,unit='ms')
b=np.stack([x[k].values for k in ['open','low','high','close']],axis=2)
ema=x['close'].ewm(span=6,adjust=False).mean().values
flow=(x['buy']/x['volume']-.5).values
from types import SimpleNamespace
out=[]
for r in pd.read_csv('v32/combined_trades.csv').query('mode=="agent" and delay==0').itertuples():
    t=SimpleNamespace(entry=ts.get_loc(pd.Timestamp(r.time)),asset=x['close'].columns.get_loc(r.asset),side=r.side,risk=abs(r.stop/r.entry-1))
    capital=(r.equity-r.pnl)*r.weight
    fixed=trade(b,ema,flow,t)[3][-1]*capital
    assert np.isclose(fixed,r.pnl)
    dynamic=trade(b,ema,flow,t,True)[3][-1]*capital
    out.append(dict(time=r.time,asset=r.asset,fixed=fixed,dynamic=dynamic))
pd.DataFrame(out).to_csv(OUT/'matched_v32.csv',index=False)
print(pd.DataFrame(out)[['fixed','dynamic']].sum())
