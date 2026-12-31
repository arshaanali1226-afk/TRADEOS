import tempfile,unittest
from pathlib import Path
import numpy as np,pandas as pd
from v13.broker import PaperBroker,Risk
from v13.strategies import Config,events,DAY
from v13.replay import replay
from v11.data import STEP,ms

def sample():
    d=np.r_[np.full(35,100.),110.,111.,100.,90.,100.,100.]
    v=np.r_[np.full(35,1.),5.,1.,1.,1.,1.,1.]
    t=ms('2025-01-01')+np.arange(len(d)*6)*STEP
    p=np.repeat(d,6)
    return {k:pd.DataFrame({'A':a},index=t) for k,a in dict(open=p,close=p,high=p*1.005,low=p*.995,volume=np.repeat(v,6)).items()}
class Tests(unittest.TestCase):
    def test_closed_daily_and_breakout(self):
        x=sample(); sig,exit=events(x)
        self.assertEqual(list(sig['sma']),[ms('2025-02-06')])
        self.assertEqual(list(sig['breakout']),[ms('2025-02-07')])
        self.assertAlmostEqual(sig['breakout'][ms('2025-02-07')][0][1],109.45)
        # Change future prices: no impact on decisions before that candle closes.
        x['close'].iloc[-6:]=1
        self.assertEqual(events(x)[0]['breakout'],sig['breakout'])
    def test_restart_and_duplicate(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'state.sqlite'; b=PaperBroker(p)
            with b.db:
                self.assertTrue(b.submit('1','A',0,None,STEP,.05,0,DAY))
                self.assertFalse(b.submit('1','A',0,None,STEP,.05,0,DAY))
                self.assertFalse(b.submit('2','A',0,None,STEP,.05,0,DAY))
                self.assertTrue(b.fill('1',0,100,107,0))
                self.assertIsNotNone(b.get('1')['stop'])
                self.assertFalse(b.fill('1',0,100,107,0))
            b.shutdown(); b=PaperBroker(p)
            with b.db:
                self.assertEqual(b.get('1')['status'],'filled')
                self.assertTrue(b.close('1',STEP,95,'stop'))
                self.assertFalse(b.close('1',STEP,95,'stop'))
                self.assertAlmostEqual(b.account()['cash'],107+b.get('1')['pnl'])
                b.mark(STEP,100)
                self.assertTrue(b.account()['halted'])
                self.assertFalse(b.submit('3','B',STEP,None,2*STEP,.05,0,DAY))
            b.shutdown()
    def test_replay_idempotent(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'run.sqlite'; x=sample()
            first=replay(x,'breakout','2025-01-01','2025-02-11',path)
            second=replay(x,'breakout','2025-01-01','2025-02-11',path)
            self.assertEqual(first[0],second[0]); self.assertEqual(first[1],second[1])
            self.assertEqual(first[0]['trades'],1)
            self.assertEqual(first[1][0]['reason'],'gap_stop')
    def test_config(self):
        with self.assertRaises(ValueError): Config(fast=30)
        with self.assertRaises(ValueError): Risk(max_exposure=1.1)
    def test_expiry_rollback_and_minimum(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'r.sqlite'; b=PaperBroker(p,Risk(capital=10))
            with b.db:
                b.submit('old','A',0,100,STEP,.05,0,DAY)
                self.assertFalse(b.fill('old',STEP,100,10,0))
                b.cancel('old','expired')
                b.submit('new','A',STEP,None,2*STEP,.05,0,DAY)
                self.assertFalse(b.fill('new',STEP,100,10,0))
                self.assertEqual(b.get('new')['reason'],'minimum_or_exposure')
            try:
                with b.db:
                    b.submit('rollback','B',STEP,None,2*STEP,.05,0,DAY)
                    raise RuntimeError('simulated interruption')
            except RuntimeError: pass
            b.shutdown(); b=PaperBroker(p,Risk(capital=10))
            self.assertIsNone(b.get('rollback'))
            self.assertEqual(b.account()['cash'],10)
            b.shutdown()
    def test_double_cost_and_limit(self):
        with tempfile.TemporaryDirectory() as t:
            b=PaperBroker(Path(t)/'a.sqlite',Risk(fee=.003,slippage=.001))
            with b.db:
                b.submit('a','A',0,100,STEP,.05,0,DAY)
                self.assertFalse(b.fill('a',0,101,107,0))
                self.assertTrue(b.fill('a',0,100,107,0))
                a=b.get('a')
                self.assertEqual(a['entry'],100)
                self.assertAlmostEqual(a['stop'],95)
                b.close('a',STEP,100,'test')
                self.assertLess(b.get('a')['pnl'],0)
            b.shutdown()
    def test_operator_halt_persists(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'halt.sqlite'; b=PaperBroker(p)
            b.halt(); b.shutdown(); b=PaperBroker(p)
            self.assertTrue(b.account()['halted'])
            with b.db:
                self.assertFalse(b.submit('a','A',0,None,STEP,.05,0,DAY))
            b.shutdown()
