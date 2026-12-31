"""Offline paper ledger only; no orders, keys, or network writes."""
from decimal import Decimal as D
import sqlite3,time
FEE_RATE=D('0.095') # documented new account schedule; not user-specific
def net(side,outcome,p,qty=1,rate=FEE_RATE):
    p=D(str(p));q=D(str(qty))
    if side not in ('up','down') or outcome not in ('up','down') or not 0<p<1 or q<=0:raise ValueError('invalid simulation')
    return q*((D(1) if side==outcome else D(0))-p-rate*p*(1-p))
def choose(book,market,now_ms):
    # Benchmark, not trained Elite signal. Only execute hypothetical buy when both sides have depth.
    if market['status']!='open' or not market['open_ts_ms']<=now_ms<market['close_ts_ms'] or market['close_ts_ms']-now_ms<15000:return None
    ts=book.get('ts_ms')
    if ts is None or not 0<=now_ms-ts<=10000:return None
    up=book.get('up',[]);down=book.get('down',[])
    if not up or not down:return None
    ub,us=map(D,up[0]);db,ds=map(D,down[0])
    if not (0<ub<1 and 0<db<1 and ub+db<1 and us>=1 and ds>=1):return None
    mid=(ub+(1-db))/2
    if mid==D('.5'):return None
    side='up' if mid>D('.5') else 'down'
    price=1-db if side=='up' else 1-ub
    return side,price
class Ledger:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS paper (ticker TEXT PRIMARY KEY, observed_ms INTEGER NOT NULL, close_ms INTEGER NOT NULL, side TEXT NOT NULL, price TEXT NOT NULL, fee_rate TEXT NOT NULL,outcome TEXT,pnl TEXT)')
    def record(self,market,book,observed_ms):
        c=choose(book,market,observed_ms)
        if not c:return False
        with self.db:
            r=self.db.execute('INSERT OR IGNORE INTO paper VALUES (?,?,?,?,?,?,NULL,NULL)',(market['ticker'],observed_ms,market['close_ts_ms'],c[0],str(c[1]),str(FEE_RATE)))
        return r.rowcount==1
    def settle(self,market):
        if market.get('status')!='settled' or market.get('result') not in ('up','down') or not isinstance(market.get('settled_ts_ms'),int):return False
        r=self.db.execute('SELECT side,price,fee_rate,close_ms FROM paper WHERE ticker=? AND outcome IS NULL',(market['ticker'],)).fetchone()
        if r is None or market['settled_ts_ms']<r[3]:return False
        with self.db:
            self.db.execute('UPDATE paper SET outcome=?,pnl=? WHERE ticker=? AND outcome IS NULL',(market['result'],str(net(r[0],market['result'],r[1],rate=D(r[2]))),market['ticker']))
        return True
