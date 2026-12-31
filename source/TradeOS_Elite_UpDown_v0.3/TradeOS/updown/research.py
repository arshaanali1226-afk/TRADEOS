"""Restart-safe public UpDown research recorder, no credentials, no orders."""
import argparse,sqlite3,json,time,pathlib,hashlib
from decimal import Decimal as D
from adapter import PublicClient
from paper import Ledger
P=pathlib.Path(__file__).parent
SCHEMA='''
CREATE TABLE IF NOT EXISTS series(ticker TEXT PRIMARY KEY, observed_ms INTEGER NOT NULL, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS markets(ticker TEXT PRIMARY KEY, series TEXT NOT NULL, open_ms INTEGER NOT NULL, close_ms INTEGER NOT NULL, first_observed_ms INTEGER NOT NULL, last_observed_ms INTEGER NOT NULL, status TEXT NOT NULL, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS outcomes(ticker TEXT PRIMARY KEY, result TEXT NOT NULL CHECK(result IN ('up','down')), settlement_ms INTEGER NOT NULL, observed_ms INTEGER NOT NULL, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS quotes(ticker TEXT NOT NULL, observed_ms INTEGER NOT NULL, book_ms INTEGER NOT NULL, up_bid TEXT NOT NULL, up_ask TEXT NOT NULL, up_size TEXT NOT NULL, down_size TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(ticker,book_ms));
CREATE TABLE IF NOT EXISTS errors(observed_ms INTEGER NOT NULL, stage TEXT NOT NULL, detail TEXT NOT NULL);
'''
def now():return int(time.time()*1000)
class Recorder:
 def __init__(self,path):
  self.db=sqlite3.connect(path);self.db.execute('PRAGMA journal_mode=WAL');self.db.executescript(SCHEMA)
 def error(self,stage,exc):
  with self.db:self.db.execute('INSERT INTO errors VALUES (?,?,?)',(now(),stage,str(exc)[:400]))
 def save_series(self,rows,t):
  with self.db:self.db.executemany('INSERT INTO series VALUES (?,?,?) ON CONFLICT(ticker) DO UPDATE SET observed_ms=excluded.observed_ms,payload=excluded.payload',[(r['ticker'],t,json.dumps(r)) for r in rows])
 def market(self,m,t):
  if m['close_ts_ms']<=m['open_ts_ms']:raise ValueError('invalid boundaries')
  with self.db:
   self.db.execute("""INSERT INTO markets VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(ticker) DO UPDATE SET last_observed_ms=excluded.last_observed_ms,status=excluded.status,payload=excluded.payload WHERE excluded.last_observed_ms>=markets.last_observed_ms AND markets.status!='settled'""",(m['ticker'],m['series_ticker'],m['open_ts_ms'],m['close_ts_ms'],t,t,m['status'],json.dumps(m)))
   if m['status']=='settled' and m.get('result') in ('up','down') and isinstance(m.get('settled_ts_ms'),int) and m['close_ts_ms']<=m['settled_ts_ms']<=t:
    old=self.db.execute('SELECT result FROM outcomes WHERE ticker=?',(m['ticker'],)).fetchone()
    if old and old[0]!=m['result']:
     self.db.execute('INSERT INTO errors VALUES (?,?,?)',(t,'settlement_conflict',m['ticker']))
     return
    self.db.execute('INSERT OR IGNORE INTO outcomes VALUES (?,?,?,?,?)',(m['ticker'],m['result'],m['settled_ts_ms'],t,json.dumps(m)))
 def quote(self,m,b,t):
  if m['status']!='open' or not m['open_ts_ms']<=t<m['close_ts_ms']:return False
  ts=b.get('ts_ms')
  if not isinstance(ts,int) or not 0<=t-ts<=10000 or not b.get('up') or not b.get('down'):return False
  if b.get('market_ticker')!=m['ticker']:return False
  u,us=map(D,b['up'][0]);d,ds=map(D,b['down'][0]);a=1-d
  if not (0<u<a<1 and us>0 and ds>0):return False
  with self.db:
   r=self.db.execute('INSERT OR IGNORE INTO quotes VALUES (?,?,?,?,?,?,?,?)',(m['ticker'],t,ts,str(u),str(a),str(us),str(ds),json.dumps(b)))
  return r.rowcount==1
 def counts(self):
  return {n:self.db.execute('SELECT COUNT(*) FROM '+n).fetchone()[0] for n in ('series','markets','outcomes','quotes','errors')}
def cycle(c,r,ledger):
 try:
  series=c.series();r.save_series(series,now())
 except Exception as e:r.error('series',e);return
 crypto={x['ticker'] for x in series if x['category']=='crypto'}
 for status in ('settled','open'):
  try:ms=c.markets(status)
  except Exception as e:r.error(status,e);continue
  for m in ms:
   try:r.market(m,now())
   except Exception as e:r.error('market',e);continue
   if m['status']=='settled':ledger.settle(m)
   elif m['series_ticker'] in crypto:
    try:
     b=c.book(m['ticker']);t=now()
     if r.quote(m,b,t):ledger.record(m,b,t)
    except Exception as e:r.error('book',e)
 # Fetch pending individual settlements when listing rolls off; limit calls per run.
 for (ticker,) in ledger.db.execute('SELECT ticker FROM paper WHERE outcome IS NULL AND close_ms<=? LIMIT 20',(now(),)).fetchall():
  try:
   m=c.market(ticker);r.market(m,now());ledger.settle(m)
  except Exception as e:r.error('pending',e)
 print(json.dumps({'counts':r.counts(),'paper_positions':ledger.db.execute('SELECT COUNT(*) FROM paper').fetchone()[0],'paper_settled':ledger.db.execute('SELECT COUNT(*) FROM paper WHERE outcome IS NOT NULL').fetchone()[0]}),flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--cycles',type=int,default=1);p.add_argument('--seconds',type=int,default=30);a=p.parse_args()
 if not 1<=a.cycles<=120 or a.seconds<15:p.error('bounded cycles, >=15s')
 r=Recorder(P/'research.sqlite');l=Ledger(P/'paper.sqlite');c=PublicClient()
 # Import only actual original archive observations with their recorded reception clocks.
 old=P/'archive.sqlite'
 if old.exists():
  with sqlite3.connect(old) as db:
   for t,payload in db.execute('SELECT observed_ms,payload FROM observations ORDER BY observed_ms'):
    try:r.market(json.loads(payload),t)
    except Exception as e:r.error('legacy_import',e)
 for i in range(a.cycles):
  cycle(c,r,l)
  if i+1<a.cycles:time.sleep(a.seconds)
 r.db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
if __name__=='__main__':main()
