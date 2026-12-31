import unittest
from decimal import Decimal as D
from decision_gate import break_even,assess
class Gate(unittest.TestCase):
 def test_high_cost(self):
  self.assertGreater(break_even('.99'),D('.99'))
 def test_no_calibration(self):
  self.assertEqual(assess('.99','.5','.5')['decision'],'skip')
 def test_price_edge(self):
  self.assertEqual(assess('.60','.70','.35',validated=True)['decision'],'skip')
 def test_positive_proxy(self):
  self.assertEqual(assess('.70','.50','.55',validated=True)['decision'],'up')
if __name__=='__main__':unittest.main()
