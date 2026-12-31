from .run import *
r=pd.read_csv(OUT/'results.csv')
d=pd.read_csv(OUT/'ledger.csv')
a=pd.read_csv('v34/ledger.csv')
for (label,mode),g in d.groupby(['model','mode']):
    if label=='baseline':
        np.testing.assert_allclose(a[a['mode']==mode].pnl,g.pnl,atol=1e-8)
    assert (g.time.values[1:]>g.exit_bar.values[:-1]).all()
    assert np.allclose(g.equity,10000+g.pnl.cumsum())
    if mode=='protected':assert (g.dd.iloc[:-1]<.05).all()
ts=pd.date_range('2023-09-02','2026-12-29',freq='4h')
age=ts.as_unit('ms').asi8-align(ts,'fund','time')
assert (age>0).all() and (age<=43200000).all()
print('Funding timestamps strictly prior. Baseline, ledger, overlap and halt checks passed.')
print(r.round(3).to_string(index=False))
print(pd.read_csv(OUT/'metrics.csv').query('year==0'))
