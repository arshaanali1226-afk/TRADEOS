"""One public-data refresh. Invoke periodically with a single scheduler."""
from pathlib import Path
import pandas as pd
from .feeds import crypto
from .platform import ingest,replay,snapshot
import json
def refresh():
    root=Path('forward')
    root.mkdir(exist_ok=True)
    for path in sorted(Path('data').glob('*.csv')):
        key=path.stem
        symbol,interval=key.split('_')
        store=root/path.name
        prior=ingest(store if store.exists() else path,root,'2100-01-01T00:00:00Z' if store.exists() else '2026-12-29T00:00:00Z')
        since=int(prior.close_time.iat[-1])+1
        new=crypto(symbol[:-4]+'/USDT',interval,since)
        if len(new):
            if new.timestamp.iat[0]!=since: raise ValueError('Missing history')
            tmp=root/(key+'.tmp')
            pd.concat([prior,new],ignore_index=True).to_csv(tmp,index=False)
            prior=ingest(tmp,root,pd.Timestamp.now(tz='UTC'))
            tmp.replace(store)
        replay(prior,key,root)
    tmp=root/'snapshot.tmp'
    tmp.write_text(json.dumps(snapshot(root),allow_nan=False))
    tmp.replace(root/'snapshot.json')
if __name__=='__main__': refresh()
