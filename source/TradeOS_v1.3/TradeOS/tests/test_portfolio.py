import unittest
import numpy as np
import pandas as pd
from tradeos.portfolio import simulate,generate,load
class Risk(unittest.TestCase):
 def test_shared(self):
    p=np.full((12,3),100.)
    r=simulate(p,p,np.ones_like(p,dtype=bool))
    self.assertEqual(r['positions'],2)
    self.assertLessEqual(r['max_weight'],.4000001)
    self.assertEqual(r['fills'][0][0],1)
 def test_breaker(self):
    p=np.full((12,2),100.)
    p[3:]=50
    r=simulate(p,p,np.ones_like(p,dtype=bool))
    self.assertTrue(r['halted'])
    self.assertEqual(r['positions'],0)
    self.assertEqual(len(r['fills']),4)
 def test_causal(self):
    d,t=load('history','1d')
    for k,v in generate(d).items():
        np.testing.assert_array_equal(v[:150],generate([x.iloc[:150] for x in d])[k])
 def test_monitor(self):
    from tradeos.monitor import tick
    import tempfile
    with tempfile.TemporaryDirectory() as p:
        def fake(symbol,interval,since):
            step=900000 if interval=='15m' else 86400000
            return pd.DataFrame([[since,100,102,99,100,1,since+step-1]],columns='timestamp open high low close volume close_time'.split())
        first=tick(p,fake)
        second=tick(p,lambda *args:pd.DataFrame())
        self.assertEqual(first['feeds'],second['feeds'])
        self.assertEqual(first['decision'],'CASH')
        def broken(*args): raise TimeoutError()
        self.assertEqual(tick(p,broken)['status'],'feed error')
 def test_nse_fixture(self):
    from tradeos.equities import study
    x=pd.DataFrame(dict(timestamp=pd.date_range('2024-01-01',periods=300,freq='B').as_unit('ms').astype('int64'),open=np.arange(300)+100,close=np.arange(300)+101,volume=1))
    self.assertEqual(len(study([x,x.copy()])),16)
    with self.assertRaises(ValueError): study([x,x.iloc[1:]])
