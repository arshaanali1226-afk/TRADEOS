import unittest
import numpy as np
from tradeos.library_rules import signals,book
from tradeos.portfolio import load
class Rules(unittest.TestCase):
 def test_no_future(self):
    d,_=load('history','1d')
    for k,s in signals(d[0]).items():
        np.testing.assert_array_equal(s[:500],signals(d[0].iloc[:500])[k])
 def test_reset(self):
    np.testing.assert_array_equal(book([True,False,False,True],[False]*4,[False,True,False,False]),[True,False,False,True])
 def test_exit_first(self):
    self.assertFalse(book([True],[True],[False])[0])
