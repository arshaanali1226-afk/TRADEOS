"""Run one polling cycle manually or repeatedly on your own authorized host. GETs only."""
from adapter import PublicClient
from paper import Ledger
import pathlib,time,argparse,json
ROOT=pathlib.Path(__file__).parent
def cycle(client,ledger):
    crypto={r['ticker'] for r in client.series() if r['category']=='crypto'}
    opened=client.markets('open')
    for m in opened:
        if m['series_ticker'] not in crypto:continue
        try:
            b=client.book(m['ticker']);ledger.record(m,b,int(time.time()*1000))
        except Exception as e:print('skipped',m['ticker'],str(e))
    for m in client.markets('settled'):ledger.settle(m)
    for ticker,close_ms in ledger.db.execute('SELECT ticker,close_ms FROM paper WHERE outcome IS NULL').fetchall():
        if close_ms<=int(time.time()*1000):
            try:ledger.settle(client.market(ticker))
            except Exception as e:print('unresolved',ticker,str(e))
    rows=ledger.db.execute('SELECT * FROM paper').fetchall(); print(json.dumps({'benchmark_paper_rows':len(rows),'settled':sum(r[-2] is not None for r in rows),'rows':rows}))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--cycles',type=int,default=1);parser.add_argument('--seconds',type=int,default=30);a=parser.parse_args()
    if not 1<=a.cycles<=120 or a.seconds<15:parser.error('bounded cycles and interval >=15s required')
    c=PublicClient();l=Ledger(ROOT/'paper.sqlite')
    for i in range(a.cycles):
        cycle(c,l)
        if i+1<a.cycles:time.sleep(a.seconds)
