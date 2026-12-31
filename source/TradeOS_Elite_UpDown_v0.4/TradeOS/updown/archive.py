"""Bounded read-only recorder. Run periodically on an authorized host to retain rounds."""
import sqlite3,json,time,pathlib,argparse
from adapter import PublicClient
P=pathlib.Path(__file__).parent
def cycle(client,db):
    rows=client.markets('open')+client.markets('settled')
    now=int(time.time()*1000)
    with db:
        db.executemany('INSERT OR IGNORE INTO observations VALUES (?,?,?,?)',[(m['ticker'],now,m['status'],json.dumps(m)) for m in rows])
    print('observed',len(rows),'unique tickers',db.execute('SELECT COUNT(DISTINCT ticker) FROM observations').fetchone()[0])
def main():
    p=argparse.ArgumentParser();p.add_argument('--cycles',type=int,default=1);p.add_argument('--seconds',type=int,default=30);a=p.parse_args()
    if not 1<=a.cycles<=120 or a.seconds<15:p.error('bounded cycles and interval >=15s required')
    db=sqlite3.connect(P/'archive.sqlite');db.execute('CREATE TABLE IF NOT EXISTS observations(ticker TEXT, observed_ms INTEGER,status TEXT,payload TEXT,PRIMARY KEY(ticker,observed_ms,status))')
    c=PublicClient()
    for i in range(a.cycles):
        cycle(c,db)
        if i+1<a.cycles:time.sleep(a.seconds)
if __name__=='__main__':main()
