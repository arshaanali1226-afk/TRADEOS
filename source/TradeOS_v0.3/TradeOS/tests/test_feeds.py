import unittest
from unittest.mock import Mock
from tradeos.feeds import nse,crypto
class Feeds(unittest.TestCase):
 def test_equity(self):
    c=Mock()
    c.get_historical_candle_data1.return_value.data.candles=[['2026-01-02T09:'+m+':00+05:30',100,102,99,101,20,0] for m in ['30','15']]
    self.assertEqual(nse('NSE_EQ|TEST','2026-01-02','2026-01-02',client=c).timestamp.diff().iat[1],900000)
 def test_closed(self):
    c=Mock()
    c.milliseconds.return_value=910000
    c.fetch_ohlcv.return_value=[[t,1,2,1,2,3] for t in [0,900000]]
    self.assertEqual(len(crypto('BTC/USDT','15m',0,c)),1)
