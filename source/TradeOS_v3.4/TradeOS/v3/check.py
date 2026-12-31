import unittest
from .study import *
class Checks(unittest.TestCase):
    def test_exact(self):
        d=pd.read_csv(OUT/'btc_trades.csv').query('mode=="protected" and delay_min==0')
        a=pd.read_csv('v21/ledger.csv').query('asset=="BTC15" and period in ["test","validation"] and variant=="flow" and cost=="base"')
        assert list(d.time)==list(a.time) and list(d.reason)==list(a.reason)
        np.testing.assert_allclose(d.pnl,a.pnl,atol=1e-8)
    def test_scan(self):
        l=pd.read_csv(OUT/'scan_trades.csv')
        s=pd.read_csv(OUT/'scan.csv').set_index(['panel','period','rule','case'])
        for key,g in l.groupby(['panel','period','rule','case']):
            assert (g.signal_bar<g.time).all()
            assert (g.time.values[1:]>g.exit_bar.values[:-1]).all()
            assert np.isclose(g.pnl.sum()/100,s.loc[key].ret_pct)
    def test_excursions(self):
        d=pd.read_csv(OUT/'btc_trades.csv')
        assert (d.mfe_pct>=0).all() and (d.mae_pct<=0).all()
        assert (pd.to_datetime(d.time)-pd.to_datetime(d.signal)==pd.to_timedelta(d.delay_min,unit='min')).all()
    def test_recovery(self):
        d=pd.read_csv(OUT/'matched.csv').query('period=="test" and reason=="stop"')
        assert len(d)==31 and (d.target_touch<=d.cost_touch).all() and (d.cost_touch<=d.entry_touch).all()
    def test_halt(self):
        d=pd.read_csv(OUT/'btc_trades.csv').query('period=="test" and delay_min==0')
        p=d[d['mode']=='protected']
        r=d[d['mode']=='research']
        assert list(p.pnl)==list(r.pnl[:len(p)]) and p.dd.iloc[-1]>=.05 and len(r)>len(p)
