import unittest
import numpy as np
import pandas as pd
from trader_rank import metrics, split, rank_score, run

def rows(n=40):
    day=86400000
    return pd.DataFrame({'wallet':['test']*n,'entry_ms':np.arange(n)*day,'entry_tid':np.arange(n),
        'exit_ms':np.arange(n)*day+1,'opening_notional':[100.]*n,'hold_minutes':[1.]*n,
        'net_before_funding':[1.]*n})
class RankTests(unittest.TestCase):
    def test_no_overlap(self):
        d=rows();d.loc[22,'exit_ms']=d.loc[26,'entry_ms']
        a,b,c,p=split(d)
        self.assertTrue((a.exit_ms<c).all());self.assertTrue((b.entry_ms>=c).all());self.assertEqual(p,1)
    def test_score_independent_of_test_outcomes(self):
        d=rows();a,b,c,p=split(d)
        d.loc[d.entry_ms>=c,'net_before_funding']=-100
        aa,bb,cc,pp=split(d)
        self.assertEqual(rank_score(a),rank_score(aa))
        self.assertNotEqual(metrics(b)['mean_bps'],metrics(bb)['mean_bps'])
    def test_notional_normalization(self):
        d=rows();a=metrics(d)
        d.opening_notional*=10;d.net_before_funding*=10
        self.assertAlmostEqual(a['mean_bps'],metrics(d)['mean_bps'])
    def test_short_history_excluded(self):
        self.assertEqual(run(rows(10))['eligible'],0)
    def test_negative_train_score(self):
        d=rows();d.net_before_funding=-1
        self.assertLess(rank_score(d),0)
if __name__=='__main__':unittest.main()
