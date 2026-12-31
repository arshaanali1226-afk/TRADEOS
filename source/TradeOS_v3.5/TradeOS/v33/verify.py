from .agent import *
d=pd.read_csv(OUT/'ledger.csv')
a=pd.read_csv('v32/combined_trades.csv')
for delay in [0,1]:
    f=lambda t:t[(t['mode']=='agent')&(t.delay==delay)]
    np.testing.assert_allclose(f(d).pnl,f(a).pnl)
    assert list(f(d).asset)==list(f(a).asset)
for (mode,delay),g in d.groupby(['mode','delay']):
    assert (g.exit_bar.values[:-1]<g.time.values[1:]).all()
    assert (g.decision<=g.time).all()
    np.testing.assert_allclose(g.equity,10000+g.pnl.cumsum())
    if mode=='vote_protected':assert (g.dd.iloc[:-1]<.05).all()
x={k:v.iloc[:2200,:4] for k,v in dataset().items()}
cut=pd.to_datetime(x['close'].index[1900],unit='ms')
assert replay(x,'t','2022-06-01',cut)==replay({k:v.iloc[:1900] for k,v in x.items()},'t','2022-06-01',cut)
print('Matched both v3.2 baselines, ledger and halt checks passed, future truncation passed')
