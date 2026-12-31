import unittest
import pandas as pd
from tradeos.candles import check,group,align
class CandleTest(unittest.TestCase):
 def setUp(self):
    self.x=pd.DataFrame(dict(timestamp=[0,10,20,30,40],open=[2,3,4,5,6],high=[3,4,5,6,7],low=[1,2,3,4,5],close=[3,4,5,6,7],volume=[1,2,3,4,5],close_time=[9,19,29,39,49]))
 def test_gap(self):
    with self.assertRaises(ValueError): check(self.x.drop(2),0,50,10)
 def test_aggregate(self):
    y=group(self.x,2)
    self.assertEqual(len(y),2)
    self.assertEqual(y.iloc[0].tolist(),[0,2,4,1,4,3,19])
 def test_lag(self):
    s=align(self.x,group(self.x,2))
    self.assertTrue(pd.isna(s[0]))
    self.assertEqual(list(s[1:]),[4,4,6,6])
