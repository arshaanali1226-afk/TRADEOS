"""Local atomic paper broker. No networking, credentials, real-order methods or live mode."""
from dataclasses import dataclass,asdict
from typing import Protocol
import sqlite3,json,math

@dataclass(frozen=True)
class Risk:
    capital:float=107.
    fraction:float=.06
    max_positions:int=3
    max_exposure:float=.18
    max_risk:float=.005
    min_notional:float=5.
    drawdown:float=.05
    fee:float=.0015
    slippage:float=.0005
    def __post_init__(self):
        if not (self.capital>0 and 0<self.fraction<=1 and self.max_positions>0 and
                0<self.max_exposure<=1 and 0<self.max_risk<=1 and self.min_notional>0 and
                0<self.drawdown<1 and 0<=self.fee<.1 and 0<=self.slippage<.1):
            raise ValueError("invalid risk parameters")

class Broker(Protocol):
    def submit(self,key,asset,at,limit,expires,stop,target,hold): ...
    def cancel(self,key,reason): ...
    def fill(self,key,at,price,nav,gross): ...
    def close(self,key,at,price,reason): ...

class PaperBroker:
    routing=False
    def __init__(self,path,risk=Risk(),namespace='paper'):
        self.risk=risk
        self.db=sqlite3.connect(path,timeout=30)
        self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS account(id INTEGER PRIMARY KEY CHECK(id=1), config TEXT, cash REAL, peak REAL, halted INTEGER, cursor INTEGER);
        CREATE TABLE IF NOT EXISTS orders(key TEXT PRIMARY KEY, asset TEXT, created INTEGER, limit_px REAL, expires INTEGER, stop_pct REAL, target_pct REAL, hold INTEGER, status TEXT, entry_at INTEGER, entry REAL, qty REAL, paid REAL, stop REAL, target REAL, exit_at INTEGER, exit REAL, pnl REAL, fees REAL, reason TEXT);
        CREATE UNIQUE INDEX IF NOT EXISTS one_active_asset ON orders(asset) WHERE status IN ('pending','filled');
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, key TEXT, action TEXT, reason TEXT);
        CREATE TABLE IF NOT EXISTS equity(at INTEGER PRIMARY KEY, nav REAL);
        """)
        conf=json.dumps([namespace,asdict(risk)],sort_keys=True)
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO account VALUES(1,?,?,?,0,-1)',(conf,risk.capital,risk.capital))
            if self.account()['config']!=conf: raise ValueError('database configuration mismatch')
    def account(self): return self.db.execute('SELECT * FROM account').fetchone()
    def active(self): return self.db.execute("SELECT * FROM orders WHERE status IN ('pending','filled') ORDER BY created,key").fetchall()
    def get(self,key): return self.db.execute('SELECT * FROM orders WHERE key=?',(key,)).fetchone()
    def event(self,key,action,reason=''): self.db.execute('INSERT INTO events(key,action,reason) VALUES(?,?,?)',(key,action,reason))
    def submit(self,key,asset,at,limit,expires,stop,target,hold):
        if self.get(key): return False
        if self.account()['halted']: return False
        if expires<=at or hold<=0 or not 0<stop<1 or target<0 or (limit is not None and (limit<=0 or not math.isfinite(limit))):
            raise ValueError('invalid order')
        try:
            self.db.execute("INSERT INTO orders(key,asset,created,limit_px,expires,stop_pct,target_pct,hold,status) VALUES(?,?,?,?,?,?,?,?,'pending')",(key,asset,at,limit,expires,stop,target,hold))
        except sqlite3.IntegrityError:
            self.event(key,'duplicate_asset'); return False
        self.event(key,'submitted'); return True
    def cancel(self,key,reason):
        if self.db.execute("UPDATE orders SET status='cancelled',reason=? WHERE key=? AND status='pending'",(reason,key)).rowcount: self.event(key,'cancelled',reason)
    def fill(self,key,at,price,nav,gross):
        o=self.get(key); a=self.account(); r=self.risk
        if not o or o['status']!='pending' or a['halted'] or not o['created']<=at<o['expires']: return False
        if not all(math.isfinite(z) and z>0 for z in (price,nav)) or not math.isfinite(gross) or gross<0: raise ValueError('invalid fill')
        if o['limit_px'] is not None and price>o['limit_px']: return False
        n=self.db.execute("SELECT count(*) FROM orders WHERE status='filled'").fetchone()[0]
        if n>=r.max_positions: self.cancel(key,'capacity'); return False
        budget=min(nav*r.fraction,nav*r.max_risk/(o['stop_pct']+2*(r.fee+r.slippage)),nav*r.max_exposure-gross,a['cash'])
        if budget<r.min_notional*1.1*(1+r.fee): self.cancel(key,'minimum_or_exposure'); return False
        px=price*(1+r.slippage)
        if o['limit_px'] is not None: px=min(px,o['limit_px'])
        qty=budget/(px*(1+r.fee))
        self.db.execute("UPDATE orders SET status='filled',entry_at=?,entry=?,qty=?,paid=?,stop=?,target=?,fees=? WHERE key=?",(at,px,qty,budget,px*(1-o['stop_pct']),px*(1+o['target_pct']) if o['target_pct'] else None,qty*px*r.fee,key))
        self.db.execute('UPDATE account SET cash=cash-?',(budget,)); self.event(key,'filled_and_protected'); return True
    def close(self,key,at,price,reason):
        o=self.get(key); r=self.risk
        if not o or o['status']!='filled': return False
        if not math.isfinite(price) or price<=0 or at<o['entry_at']: raise ValueError('invalid exit')
        px=price*(1-r.slippage); gross=px*o['qty']; fee=gross*r.fee; net=gross-fee
        self.db.execute("UPDATE orders SET status='closed',exit_at=?,exit=?,pnl=?,fees=fees+?,reason=? WHERE key=?",(at,px,net-o['paid'],fee,reason,key))
        self.db.execute('UPDATE account SET cash=cash+?',(net,)); self.event(key,'closed',reason)
        return True
    def mark(self,at,nav):
        a=self.account(); peak=max(a['peak'],nav)
        halted=a['halted'] or nav<=peak*(1-self.risk.drawdown)
        if halted and not a['halted']: self.event('account','halted','drawdown')
        self.db.execute('UPDATE account SET peak=?,halted=?,cursor=?',(peak,int(halted),at))
        self.db.execute('INSERT INTO equity VALUES(?,?)',(at,nav))
    def halt(self):
        # Operator kill switch; irreversible within this account. Next replay bar
        # cancels pending entries and exits filled positions at the open.
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if not self.account()['halted']:
                self.db.execute('UPDATE account SET halted=1')
                self.event('account','halted','operator')
    def shutdown(self): self.db.close()
