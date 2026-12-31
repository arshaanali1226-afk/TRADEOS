import unittest,tempfile
from pathlib import Path
from tradeos.algo import advance
from tradeos.portfolio import load
class Algo(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    self.root=Path(self.tmp.name)
    self.frames,_=load('history','1d')
 def runbars(self,n,mode='demo'):
    return advance(self.root,[d.iloc[:n] for d in self.frames],'1d',mode,100)
 def test_closed(self):
    r=self.runbars(300,'screened')
    self.assertEqual(r['fills'],[])
    self.assertEqual(r['cash'],10000)
 def test_repeat(self):
    self.runbars(170)
    a=self.runbars(300)
    self.assertTrue(a['fills'])
    self.assertEqual(a,self.runbars(300))
    self.assertTrue(all(f['signal_close']<f['time'] for f in a['fills']))
    self.assertEqual(a,advance(self.root/'new',[d.iloc[:300] for d in self.frames],'1d','demo',100))
 def test_rewrite(self):
    self.runbars(140)
    self.frames[0].loc[3,'volume']+=1
    with self.assertRaises(ValueError): self.runbars(141)
 def test_unknown(self):
    with self.assertRaises(ValueError): self.runbars(130,'live')
 def test_halt(self):
    a=self.runbars(len(self.frames[0]))
    self.assertTrue(a['halted'])
    self.assertFalse(any(a['qty']))
    self.assertFalse(any(a['next_target']))
    self.assertEqual(a['fills'][-1]['reason'],'halt')
 def test_session(self):
    frames,t=load('history','15m')
    a=advance(self.root,frames,'15m','demo',len(t)*4//5)
    self.assertTrue(any(f['reason']=='session' for f in a['fills']))
    for f in a['fills']:
        if f['reason']=='session': self.assertEqual((f['time']+1)%86400000,0)
