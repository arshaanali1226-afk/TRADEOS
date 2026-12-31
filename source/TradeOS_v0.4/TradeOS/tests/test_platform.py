import unittest,tempfile
from pathlib import Path
from tradeos.platform import ingest, replay, snapshot
class Platform(unittest.TestCase):
 def test_restart(self):
    with tempfile.TemporaryDirectory() as p:
        d=ingest('data/BTCUSDT_1d.csv',p)
        replay(d.iloc[:200],'BTCUSDT_1d',p)
        replay(d,'BTCUSDT_1d',p)
        a=snapshot(p)
        replay(d,'BTCUSDT_1d',p)
        self.assertEqual(a,snapshot(p))
        self.assertEqual(len(a['books']),6)
        self.assertTrue(len(a['fills']))
        d.loc[3,'close']+=1
        with self.assertRaises(ValueError): replay(d,'BTCUSDT_1d',p)
