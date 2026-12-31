import unittest
import numpy as np
import pandas as pd
from tradeos.engine import simulate, validate, strategies, Config

def frame(n=80):
    p=np.linspace(100,130,n)
    return pd.DataFrame(dict(timestamp=np.arange(n),open=p,high=p+1,low=p-1,close=p,volume=np.ones(n)))
class TestEngine(unittest.TestCase):
    def test_next_bar(self):
        d=frame(5); s=pd.Series([False,True,True,False,False])
        r=simulate(d,s,Config(fee_bps=0,slippage_bps=0))
        self.assertEqual(r['trades'][0]['entry_bar'],2)
        self.assertEqual(r['trades'][0]['exit_bar'],4)
    def test_costs(self):
        d=frame(5); s=pd.Series([True]*5)
        self.assertLess(simulate(d,s,Config())['end_equity'],simulate(d,s,Config(fee_bps=0,slippage_bps=0))['end_equity'])
    def test_cash_and_limit(self):
        d=frame(5); r=simulate(d,pd.Series([True]*5),Config())
        self.assertLessEqual(r['trades'][0]['entry_notional'],2500)
        self.assertTrue(all(x>=0 for x in r['equity']))
    def test_prefix_invariance(self):
        d=frame(300)
        for k,s in strategies(d).items():
            a=strategies(d.iloc[:180])[k]
            self.assertTrue(s.iloc[:180].equals(a), k)
    def test_bad_data(self):
        d=frame(); d.loc[3,'low']=1000
        with self.assertRaises(ValueError): validate(d)
    def test_kill_switch(self):
        d=frame(6); d.loc[2:,['open','high','low','close']]=[30,31,29,30]
        r=simulate(d,pd.Series([True]*6),Config(max_drawdown=.05))
        self.assertTrue(r['halted'])
        self.assertEqual(len(r['trades']),1)
if __name__=='__main__': unittest.main()
