"""Public UpDown market-data client; GET-only, no credentials/account/order endpoints."""
import json,time,threading,urllib.request,urllib.parse,urllib.error
BASE='https://api.updown.fast/trade-api/v1'
class PublicClient:
    def __init__(self): self.lock=threading.Lock();self.last=0.
    def get(self,path,params=None):
        if not (path in ('/series','/markets') or path.startswith('/markets/')) or '?' in path or '..' in path or '#' in path:raise ValueError('not a public market path')
        url=BASE+path+('?' + urllib.parse.urlencode(params) if params else '')
        for attempt in range(3):
            with self.lock:
                time.sleep(max(0,0.2-(time.monotonic()-self.last)));self.last=time.monotonic()
            try:
                with urllib.request.urlopen(urllib.request.Request(url,headers={'Accept':'application/json','User-Agent':'TradeOS-Research/0.2'},method='GET'),timeout=15) as r:return json.load(r)
            except urllib.error.HTTPError as e:
                if e.code!=429:raise
                time.sleep(max(1,float(e.headers.get('Retry-After','2'))))
        raise RuntimeError('rate limit persisted')
    def series(self):return self.get('/series')['series']
    def markets(self,status=None):return self.get('/markets',{'status':status} if status else None)['markets']
    def market(self,ticker):return self.get('/markets/'+urllib.parse.quote(ticker,safe=''))['market']
    def book(self,ticker):return self.get('/markets/'+urllib.parse.quote(ticker,safe='')+'/orderbook')['orderbook']
    def trades(self,ticker,max_pages=5):
        p='/markets/'+urllib.parse.quote(ticker,safe='')+'/trades';cursor=None;seen=set();out={}
        for _ in range(max_pages):
            r=self.get(p,{'cursor':cursor} if cursor else None)
            for t in r['trades']:out[t['trade_id']]=t
            cursor=r.get('cursor')
            if not cursor:return list(out.values()),True
            if cursor in seen:break
            seen.add(cursor)
        return list(out.values()),False
