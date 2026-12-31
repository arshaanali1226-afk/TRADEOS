"""Read-only market monitor. Refuses to activate research candidates."""
from pathlib import Path
import time,json,logging
import pandas as pd
from .algo import advance
from .regimes import rules as regime_rules
from .library_rules import signals as library_signals
from .feeds import crypto
from .portfolio import load,generate
from .engine import validate

def cycle(root='monitor',fetch=crypto):
    root=Path(root)
    root.mkdir(exist_ok=True)
    status={'scope':'screened accounts only','mode':'paper','positions':0,'decision':'CASH','reason':'No approved rule','feeds':[]}
    for interval,step in [('1d',86400000),('15m',900000)]:
        path=root/(interval+'.parquet')
        if path.exists():
            both=pd.read_parquet(path)
            frames=[both[both.asset==coin].drop(columns='asset').reset_index(drop=True) for coin in ['BTC','ETH']]
        else: frames,_=load('history',interval)
        since=int(frames[0].close_time.iat[-1])+1
        for j,coin in enumerate(['BTC','ETH']):
            x=fetch(coin+'/USDT',interval,since)
            if len(x): frames[j]=pd.concat([frames[j],x],ignore_index=True)
            d=frames[j]
            validate(d)
            if not (d.timestamp.diff().dropna()==step).all() or not (d.close_time==d.timestamp+step-1).all(): raise ValueError('Feed gap')
        if not frames[0].timestamp.equals(frames[1].timestamp): raise ValueError('Out of sync')
        tmp=path.with_suffix('.tmp')
        pd.concat([d.assign(asset=c) for d,c in zip(frames,['BTC','ETH'])]).to_parquet(tmp,index=False)
        status.setdefault("accounts",[] )
        for mode in ("screened","demo"):
            book=advance(root/"accounts",frames,interval,mode)
            status["accounts"].append({**{k:v for k,v in book.items() if k not in ("hash","fills","curve")},"orders":len(book["fills"]),"recent":book["fills"][-10:]})
        tmp.replace(path)
        status['feeds'].append(dict(interval=interval,last_close_ms=int(frames[0].close_time.iat[-1]),bars=len(frames[0]),signals={k:v[-1].tolist() for k,v in generate(frames).items()}))
        reset=(frames[0].close_time.to_numpy()+1)%86400000==0 if interval=='15m' else None
        shadow=[library_signals(d,reset) for d in frames]
        status['feeds'][-1]['library_shadow']={k:[bool(x[k][-1]) for x in shadow] for k in ('FT001 HA','FT002 hammer','SMA 10/20')}
        if interval=='1d':
            status['feeds'][-1]['regime_shadow']=regime_rules(frames)['Combined'][-1].tolist()
            from .ml import shadow
            status['feeds'][-1]['ml_shadow']=shadow(frames)
    return status

def tick(root='monitor',fetch=crypto):
    root=Path(root)
    root.mkdir(exist_ok=True)
    try: result=cycle(root,fetch)
    except Exception as e:
        result={'mode':'paper','decision':'PAUSED','positions':None,'status':'feed error','error':type(e).__name__}
        logging.warning('Refresh failed: %s',type(e).__name__)
    result['checked_ms']=int(time.time()*1000)
    p=root/'status.tmp'
    p.write_text(json.dumps(result))
    p.replace(root/'status.json')
    return result

if __name__=='__main__':
    while True:
        tick()
        time.sleep(300)
