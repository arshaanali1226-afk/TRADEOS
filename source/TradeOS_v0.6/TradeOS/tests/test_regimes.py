import unittest
import numpy as np
from tradeos.regimes import rules
from tradeos.portfolio import load
class Regime(unittest.TestCase):
 def test_no_future(self):
    frames,_=load('history','1d')
    a=rules(frames)
    b=rules([x.iloc[:300] for x in frames])
    for key in b: np.testing.assert_array_equal(a[key][:300],b[key])
 def test_gate(self):
    frames,_=load('history','1d')
    a=rules(frames)
    self.assertTrue((a['Combined'].sum(axis=1)<=1).all())
    self.assertFalse(a['Combined'][:99].any())
    np.testing.assert_array_equal(a['Combined'],a['Leader'] & a['Regime'])
 def test_costs_and_cap(self):
    from tradeos.portfolio import simulate
    p=np.ones((10,2))*100
    mask=p>0
    last=np.arange(10)==9
    a=simulate(p,p,mask,last,budget=.5)
    b=simulate(p,p,mask,last,budget=.5,friction=2.)
    self.assertLess(a['max_weight'],.2)
    self.assertLess(b['change'],a['change'])
 def test_ties(self):
    d,_=load('history','1d')
    self.assertFalse(rules([d[0],d[0]])['Leader'].any())
