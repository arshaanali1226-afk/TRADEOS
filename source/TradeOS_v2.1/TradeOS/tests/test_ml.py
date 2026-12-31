import unittest
import numpy as np
import pandas as pd
from tradeos.ml import features,episodes,closed,training
from tradeos.regimes import dataset
class Filter(unittest.TestCase):
 def test_prefix(self):
    x,y=dataset('BTC'),dataset('ETH')
    pd.testing.assert_frame_equal(features(x,y).iloc[:700],features(x.iloc[:700],y.iloc[:700]))
 def test_reentry(self):
    self.assertEqual(episodes(np.array([False,True,True,False,True])),[(1,3),(4,5)])
 def test_purge(self):
    x=pd.DataFrame({'exit':[9,10,11,np.nan]})
    self.assertEqual(training(x,10).exit.tolist(),[9])
 def test_partial(self):
    pnl=closed([(1,0,2,10,'open'),(2,0,-1,11,'open'),(3,0,-1,12,'close')],1)
    self.assertEqual(len(pnl),1)
    self.assertAlmostEqual(pnl[0][3],3-43*.0015)
 def test_validation(self):
    d=pd.read_csv('reports/ml/predictions.csv')
    self.assertTrue((d.last_training_exit<d.fold).all())
    self.assertTrue((d.signal_date>=d.fold).all())
    self.assertTrue(d.score.between(0,1).all())
    self.assertEqual(d.fold.nunique(),3)
 def test_conservation(self):
    w=pd.read_csv('reports/ml/windows.csv')
    t=pd.read_csv('reports/ml/closed.csv')
    self.assertEqual(len(w),180)
    self.assertEqual(w.trades.sum(),len(t))
    for key,g in w.groupby(['cost','threshold']):
        a=t[(t.cost==key[0])&(t.threshold==key[1])]
        self.assertAlmostEqual(a.pnl.sum(),g.net_pct.sum()*100,places=2)
 def test_shadow(self):
    from tradeos.ml import shadow
    from tradeos.regimes import rules
    x=[dataset('BTC'),dataset('ETH')]
    m=rules(x)['Combined']
    i=np.flatnonzero((m[1:]&~m[:-1]).any(axis=1))[-1]+2
    self.assertIn('score',shadow([a.iloc[:i] for a in x]))
