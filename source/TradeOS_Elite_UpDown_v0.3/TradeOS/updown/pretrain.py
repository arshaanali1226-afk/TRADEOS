"""Five-year BTC spot proxy: never confuse Binance candles with UpDown settlement."""
import pathlib,urllib.request,concurrent.futures,zipfile,io,datetime,json,hashlib
P=pathlib.Path(__file__).parent;STORE=P/'proxy_btc';STORE.mkdir(exist_ok=True)
BASE='https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/5m'
def fetch(period):
 name=f'BTCUSDT-5m-{period}.zip';dst=STORE/name
 try:
  if not dst.exists():
   with urllib.request.urlopen(f'{BASE}/{name}',timeout=25) as r:blob=r.read()
   with zipfile.ZipFile(io.BytesIO(blob)) as z:
    if z.testzip() is not None:raise ValueError('invalid zip')
   dst.write_bytes(blob)
  return {'period':period,'sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'status':'ok'}
 except Exception as e:return {'period':period,'status':str(e)}
def download():
 periods=[f'{(2021*12+11+i)//12}-{(2021*12+11+i)%12+1:02d}' for i in range(60)]
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:results=list(ex.map(fetch,periods))
 (P/'proxy_manifest.json').write_text(json.dumps(results,indent=2));print('months',sum(r['status']=='ok' for r in results),'/',len(results),flush=True)
if __name__=='__main__':download()
