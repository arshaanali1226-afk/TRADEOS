from v13.study import candidates,combine,trailing,signals,old_replay,high_replay,Rule,replay,Risk,replace
import pandas as pd
from .clean import out
periods={'train':('2018-01-01','2023-01-01'),'validation':('2023-01-01','2025-01-01'),'test':('2025-01-01','2026-06-15')}
def run():
    d=pd.read_pickle(out/'4h.pkl').loc['2021-10-01':'2026-06-14']
    d.index=d.index.as_unit('ms').asi8
    x={k:d[[k]].rename(columns={k:'BTC'}) for k in 'open high low close volume quote trades buy'.split()}
    sets=candidates()
    masks=signals(x)
    f=trailing(x)
    rows=[]
    logs=[]
    for period,(a,b) in dict(periods,train=('2022-01-01','2023-01-01')).items():
        for cost in [1,2]:
            def record(name,res,capital=107):
                s,l,c=res[:3]
                rows.append(dict(period=period,strategy=name,cost=cost,trades=len(l),wins=sum(o['pnl']>0 for o in l),pct=(c[-1]/capital-1)*100,dd=s['dd'],pf=s['pf']))
                logs.extend(dict(o,period=period,system=name,cost=cost) for o in l)
            for k in ['sma','breakout']:
                record(k,replay(x,k,a,b,':memory:',risk=Risk(fee=.0015*cost,slippage=.0005*cost)))
            for k,spec in sets.items():
                record('v11_'+k,old_replay(x,spec,combine(x,f,spec),a,b,mult=cost),10000)
            for k,m in masks.items():
                record('v12_'+k,high_replay(x,m,Rule(k,.02,5),a,b,mult=cost))
    pd.DataFrame(rows).to_csv(out/'native.csv',index=False)
    pd.DataFrame(logs).to_csv(out/'native_trades.csv',index=False)
if __name__=='__main__':run()
