import unittest,tempfile,pathlib
from decimal import Decimal as D
from paper import net,choose,Ledger
class Paper(unittest.TestCase):
 def setUp(self):
  self.m={'ticker':'t','status':'open','open_ts_ms':0,'close_ts_ms':60000}
  self.b={'up':[['0.55','5']],'down':[['0.40','5']],'ts_ms':10000}
 def test_fee(self):
  self.assertEqual(net('up','up','.60'),D('.37720'))
 def test_loss(self):
  self.assertEqual(net('up','down','.60'),D('-.62280'))
 def test_quote(self):
  self.assertEqual(choose(self.b,self.m,10001),('up',D('.60')))
 def test_stale(self):
  self.assertIsNone(choose(self.b,self.m,21000))
 def test_duplicate_and_settlement(self):
  l=Ledger(':memory:');self.assertTrue(l.record(self.m,self.b,10001));self.assertFalse(l.record(self.m,self.b,10002))
  m=dict(self.m,status='settled',result='down',settled_ts_ms=60001)
  self.assertTrue(l.settle(m));self.assertFalse(l.settle(m))
  self.assertEqual(D(l.db.execute('SELECT pnl FROM paper').fetchone()[0]),D('-.62280'))
if __name__=='__main__':unittest.main()
