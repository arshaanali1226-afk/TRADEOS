import unittest
from research import Recorder
from evaluate_research import build
class Research(unittest.TestCase):
 def setUp(self):
  self.r=Recorder(':memory:');self.m={'ticker':'t','series_ticker':'btc-5m','status':'open','open_ts_ms':1000,'close_ts_ms':301000}
  self.b={'market_ticker':'t','ts_ms':95000,'up':[['.55','2']],'down':[['.4','3']]}
 def test_duplicate_quote(self):
  self.r.market(self.m,1000)
  self.assertTrue(self.r.quote(self.m,self.b,96000)); self.assertFalse(self.r.quote(self.m,self.b,97000))
 def test_old_quote(self):
  self.assertFalse(self.r.quote(self.m,self.b,110001))
 def test_no_future_label_and_feature(self):
  self.r.market(self.m,1000);self.r.quote(self.m,self.b,96000)
  self.assertEqual(build(self.r.db),[])
  self.r.market(dict(self.m,status='settled',result='up',settled_ts_ms=301500),302000)
  rows=build(self.r.db)
  self.assertEqual(len(rows),1); self.assertEqual(rows[0]['actual_up'],1);self.assertEqual(rows[0]['label_available_ms'],302000)
 def test_conflict_preserved(self):
  self.r.market(dict(self.m,status='settled',result='up',settled_ts_ms=301500),302000)
  self.r.market(dict(self.m,status='settled',result='down',settled_ts_ms=301500),303000)
  self.assertEqual(self.r.db.execute('SELECT result FROM outcomes').fetchone()[0],'up');self.assertEqual(self.r.counts()['errors'],1)
 def test_wrong_market(self):
  self.assertFalse(self.r.quote(self.m,dict(self.b,market_ticker='other'),96000))
if __name__=='__main__':unittest.main()
