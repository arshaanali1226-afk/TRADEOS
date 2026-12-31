import unittest
import numpy as np
import pandas as pd
from .study import OUT,exit_at,factor,old,hourly,volumes,dataset
class Study(unittest.TestCase):
    def test_stop_first(self):
        self.assertEqual(exit_at([[100,90,115,101]],100,.02,.05),(0,98,'stop'))
    def test_gap(self):
        self.assertEqual(exit_at([[91,88,103,99]],100,.02,.05),(0,91,'gap'))
    def test_timeout(self):
        self.assertEqual(exit_at([[100,99,101,100]],100,.02,.05),(0,100,'timeout'))
    def test_cost(self):
        self.assertAlmostEqual(factor('base'),old.factor(1))
        self.assertTrue(1>factor('lower')>factor('base')>factor('stress'))
    def test_past_only(self):
        d=volumes(dataset())['ETH']
        _,a=hourly(d.iloc[:4000].copy())
        _,b=hourly(d.iloc[:6000].copy())
        pd.testing.assert_frame_equal(a,b.loc[:a.index[-1]])
    def test_results(self):
        r=pd.read_csv(OUT/'results.csv')
        l=pd.read_csv(OUT/'ledger.csv')
        keys=['asset','period','variant','cost']
        assert not r.duplicated(keys).any()
        for k,g in l.groupby(keys):
            row=r.set_index(keys).loc[k]
            assert len(g)==row.n and np.isclose(10000+g.pnl.sum(),row.ending)
            assert (g.time.values[1:]>g.last_bar.values[:-1]).all()
            assert (g.last_bar>=g.time).all()
        for p in ['validation','test']:
            v=r.query('period==@p and cost=="base"')
            orig=pd.read_csv('v2/results.csv').query('period==@p and cost==1')
            for new,prev in [('fixed','all'),('v2','filtered')]:
                assert np.isclose(v[v.variant==new].ending.iloc[0],orig[orig.system==prev].ending.iloc[0])
