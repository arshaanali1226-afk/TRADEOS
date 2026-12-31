import unittest
from reconstruct import reconstruct
def fill(t,start,sz,side,pnl=0,fee=1,coin='BTC'):
    return dict(coin=coin,tid=t,time=t,startPosition=str(start),sz=str(sz),side=side,px='100',closedPnl=str(pnl),fee=str(fee),feeToken='USDC',dir=('Open Long' if side=='B' else 'Close Long'))
class Test(unittest.TestCase):
    def test_win(self):
        e,a=reconstruct('test',[fill(1,0,2,'B'),fill(2,2,1,'A',5),fill(3,1,1,'A',2)],'earliest')
        self.assertEqual(len(e),1);self.assertEqual(e[0]['net_before_funding'],4)
    def test_missing(self):
        e,a=reconstruct('test',[fill(1,0,2,'B'),fill(2,3,3,'A',20)],'earliest')
        self.assertEqual(len(e),0)
    def test_partial(self):
        e,a=reconstruct('test',[fill(1,3,3,'A',20)],'earliest')
        self.assertEqual(len(e),0)
    def test_recent_order(self):
        e,a=reconstruct('test',[fill(2,1,1,'A',4),fill(1,0,1,'B')],'recent')
        self.assertEqual(len(e),1)
    def test_loss_after_fee(self):
        e,a=reconstruct('test',[fill(1,0,1,'B'),fill(2,1,1,'A',1)],'earliest')
        self.assertEqual(e[0]['win'],0)
if __name__=='__main__':unittest.main()
