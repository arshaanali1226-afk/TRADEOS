"""Public Binance candles and read-only Upstox history."""
import os
import pandas as pd
from .engine import validate
def crypto(pair,interval,since,client=None):
    import ccxt
    client=client or ccxt.binance({'timeout':15000})
    step={'15m':900000,'1d':86400000}[interval]
    rows=client.fetch_ohlcv(pair,interval,since=since,limit=500)
    d=pd.DataFrame(rows,columns='timestamp open high low close volume'.split())
    d['close_time']=d.timestamp+step-1
    return d[d.close_time<client.milliseconds()-5000]
def nse(key,start,end,interval='15m',client=None):
    import upstox_client as u
    if client is None:
        cfg=u.Configuration()
        cfg.access_token=os.environ['UPSTOX_ACCESS_TOKEN']
        client=u.HistoryV3Api(u.ApiClient(cfg))
    unit,n={'15m':('minutes','15'),'1d':('days','1')}[interval]
    rows=client.get_historical_candle_data1(key,unit,n,end,start).data.candles
    d=pd.DataFrame([r[:6] for r in rows],columns='timestamp open high low close volume'.split())
    stamps=[pd.Timestamp(t) for t in d.timestamp]
    if any(t.tzinfo is None for t in stamps):
        raise ValueError('Expected exchange offset')
    d['timestamp']=[t.value//1_000_000 for t in stamps]
    d=d.sort_values('timestamp').reset_index(drop=True)
    validate(d)
    return d
