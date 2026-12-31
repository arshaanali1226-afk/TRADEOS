from adapter import PublicClient
import concurrent.futures,json,pathlib,time,datetime
ROOT=pathlib.Path(__file__).parent; client=PublicClient()
def main():
    dest=ROOT/'snapshot';dest.mkdir(exist_ok=True)
    series=client.series();opened=client.markets('open');settled=client.markets('settled')
    for name,x in [('series',series),('open',opened),('settled',settled)]: (dest/(name+'.json')).write_text(json.dumps(x,indent=2))
    crypto={s['ticker'] for s in series if s['category']=='crypto'}
    chosen=[r for r in settled if r['series_ticker'] in crypto]
    def fetch(r):
        try:
            rows,complete=client.trades(r['ticker'])
            return {'ticker':r['ticker'],'trades':rows,'complete':complete}
        except Exception as e:return {'ticker':r['ticker'],'error':str(e)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex: out=list(ex.map(fetch,chosen))
    (dest/'trades.json').write_text(json.dumps(out))
    quotes=[]
    for r in opened:
        if r['series_ticker'] in crypto:
            try:quotes.append({'ticker':r['ticker'],'observed_ms':int(time.time()*1000),'book':client.book(r['ticker'])})
            except Exception as e:quotes.append({'ticker':r['ticker'],'error':str(e)})
    (dest/'books.json').write_text(json.dumps(quotes,indent=2))
    result={'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'series':len(series),'open':len(opened),'settled':len(settled),'crypto_settled_requested':len(chosen),'trade_requests_ok':sum('trades' in x for x in out),'complete_trade_pages':sum(x.get('complete',False) for x in out),'trades':sum(len(x.get('trades',[])) for x in out),'books_ok':sum('book' in x for x in quotes),'source':'https://api.updown.fast/trade-api/v1'}
    (dest/'manifest.json').write_text(json.dumps(result,indent=2));print(result)
if __name__=='__main__':main()
