import unittest
from .agent import *
class Check(unittest.TestCase):
    def test_sides(self):
        for side in [1,-1]:
            j,p,why=fill(np.array([[100,90,110,100]]),side,.02)
            assert why=='stop' and p==100-2*side
            assert returns(np.array([100+side*3]),100,side)[0]>0
            assert returns(np.array([100-side*3]),100,side)[0]<0
    def test_future(self):
        x={k:v.iloc[:2200,:3] for k,v in dataset().items()}
        cut=pd.to_datetime(x['close'].index[1800],unit='ms')
        y={k:v.iloc[:1800] for k,v in x.items()}
        a=replay(x,'t','2022-06-01',cut,0)
        b=replay(y,'t','2022-06-01',cut,0)
        assert a==b and len(a[0]['all'])>0
    def test_books(self):
        for path in ['combined_trades','ledger']:
            d=pd.read_csv(OUT/(path+'.csv'))
            for k,g in d.groupby(['panel','mode','delay']):
                assert (g.time.values[1:]>g.exit_bar.values[:-1]).all()
                assert (g.decision<=g.time).all()
                assert np.allclose(10000+g.pnl.cumsum(),g.equity)
                assert ((g.target-g.entry)*g.side>0).all()
                assert ((g.stop-g.entry)*g.side<0).all()
                if k[1] not in ['all','fib_raw','plain_raw']:
                    assert (g.samples>=20).all() and (g.score>.001).all()
                if k[1]=='protected':assert (g.dd.iloc[:-1]<.05).all()
                if k[1]=='no_fib':assert not g.rule.str.startswith('fib').any()
