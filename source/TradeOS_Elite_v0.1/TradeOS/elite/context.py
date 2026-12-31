"""Join real trader entry times to completed *spot proxy* candles. Not UpDown pricing."""
import pathlib,datetime,io,zipfile,concurrent.futures,json
import pandas as pd, numpy as np
from collect import req
ROOT=pathlib.Path(__file__).parent; MARKET=ROOT/'market'; MARKET.mkdir(exist_ok=True)
BASE='https://data.binance.vision/data/spot'
ASSETS=['BTC','ETH','SOL']
def fetch(key):
    coin,period=key
    sym=coin+'USDT'; name=f'{sym}-5m-{period}.zip'; dest=MARKET/name
    scope='daily' if len(period)==10 else 'monthly'
    try:
        if not dest.exists():
            data=req(f'{BASE}/{scope}/klines/{sym}/5m/{name}',timeout=30)
            with zipfile.ZipFile(io.BytesIO(data)) as z: z.testzip()
            dest.write_bytes(data)
        return [coin,period,'ok']
    except Exception as e:return [coin,period,str(e)]
def main():
    e=pd.read_csv(ROOT/'episodes.csv')
    e=e[e.coin.isin(ASSETS)].copy();e['t']=pd.to_datetime(e.entry_ms,unit='ms',utc=True)
    keys=set()
    now=datetime.datetime.now(datetime.timezone.utc).date()
    for r in e.itertuples():
        for day in [r.t.date()+datetime.timedelta(days=i) for i in [-1,0,1]]:
            if day>=now: continue
            period=day.isoformat() if day.strftime('%Y-%m')==now.strftime('%Y-%m') else day.strftime('%Y-%m')
            keys.add((r.coin,period))
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex: status=list(ex.map(fetch,sorted(keys)))
    (ROOT/'market_manifest.json').write_text(json.dumps(status,indent=2))
    result=[]
    for coin in ASSETS:
        parts=[]
        for p in MARKET.glob(f'{coin}USDT-5m-*.zip'):
            a=pd.read_csv(p,compression='zip',header=None,usecols=[0,1,2,3,4,5,6],names=['time','open','high','low','close','volume','closeTime'])
            a['time']=pd.to_numeric(a.time,errors='coerce');a=a.dropna(subset=['time'])
            a['time']=np.where(a.time>1e14,a.time//1000,a.time).astype('int64')
            parts.append(a)
        if not parts:continue
        m=pd.concat(parts).drop_duplicates('time').sort_values('time').set_index('time')
        for r in e[e.coin==coin].to_dict('records'):
            # Last completed five-minute bar at event time. First tradable full boundary after actual fill.
            boundary=(int(r['entry_ms'])//300000+1)*300000
            prev=boundary-600000
            ix=np.arange(prev-23*300000,prev+1,300000)
            h=m.reindex(ix)
            if h.close.isna().any():continue
            x=h.close.to_numpy();v=h.volume.to_numpy()
            r.update(ret5=x[-1]/x[-2]-1,ret15=x[-1]/x[-4]-1,ret60=x[-1]/x[-13]-1,volatility=float(np.std(np.diff(np.log(x)))),volume_ratio=float(v[-1]/max(np.mean(v[:-1]),1e-9)),range5=float((h.high.iloc[-1]-h.low.iloc[-1])/x[-1]))
            r['proxy_start_ms']=boundary
            for n in [5,15,60]:
                start=m.reindex([boundary]).open.iloc[0]; finish=m.reindex([boundary+(n-5)*60000]).close.iloc[0]
                # Require every bar of the settlement interval to be present.
                bars=m.reindex(np.arange(boundary,boundary+n*60000,300000))
                r[f'proxy_ret_{n}']=float(finish/start-1) if bars.close.notna().all() and pd.notna(start) else np.nan
            result.append(r)
    pd.DataFrame(result).to_csv(ROOT/'context.csv',index=False)
    print('context',len(result),'of',len(e),'eligible episodes; downloads',sum(s[-1]=='ok' for s in status),'/',len(status))
if __name__=='__main__':main()
