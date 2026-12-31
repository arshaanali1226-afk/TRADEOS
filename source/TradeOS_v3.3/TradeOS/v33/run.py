from .agent import *
from v32.universe import universe
x=universe()
rows=[];ledger=[];dec=[]
for delay in (0,1):
    logs,d=replay(x,'combined','2025','2026-12-29',delay)
    dec.extend(d)
    for mode,g in logs.items():
        rows.append(dict(mode=mode,delay=delay,**stats(g)))
        ledger.extend(g)
    print(pd.DataFrame(rows).round(2),flush=True)
pd.DataFrame(rows).to_csv(OUT/'results.csv',index=False)
pd.DataFrame(ledger).to_csv(OUT/'ledger.csv',index=False)
pd.DataFrame(dec).to_csv(OUT/'decisions.csv',index=False)
