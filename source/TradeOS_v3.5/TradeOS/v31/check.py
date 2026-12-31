from .ranges import *
import unittest
class RangeTests(unittest.TestCase):
    def test_causality(self):
        x=dataset()
        a=signals(x)[0]
        b=signals({k:v.iloc[:2000] for k,v in x.items()})[0]
        for k in a:
            for j in range(2):np.testing.assert_equal(a[k][j][:2000],b[k][j])
    def test_ledgers(self):
        d=pd.read_csv(OUT/'ledger.csv')
        keys=['panel','period','rule','case','asset']
        assert (d.efficiency<.18).all() and (d.time>=d.decision).all()
        assert (d.stop<d.entry).all() and (d.entry<d.target).all()
        assert (d.exit_bar>=d.time).all()
        assert (d[d.rule.str.startswith('flat')].efficiency<.10).all()
        g=d.groupby(keys)
        assert (g.shift().exit_bar.fillna('')<d.time).all()
        x=pd.read_csv(OUT/'results.csv').set_index(keys)
        assert x.index.is_unique and len(x)==5850
        np.testing.assert_allclose(g.pnl.sum().reindex(x.index,fill_value=0),100*x.ret_pct,atol=1e-6)
        assert (g.size().reindex(x.index,fill_value=0)==x.n).all()
        assert (x.xs('stress',level='case').ret_pct<=x.xs('base',level='case').ret_pct+1e-8).all()
