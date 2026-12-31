"""Fixed-rule smoke tests on the seven imported intervals."""
import pandas as pd
import numpy as np
from .candles import COINS,ROOT,SIZES,read,align
from .portfolio import simulate
from .ml import closed

def replay(tf,fast,slow,multi=False):
    bars=[read(s,tf) for s in COINS]
    assert bars[0].timestamp.equals(bars[1].timestamp)
    op,cl=[np.column_stack([d[k] for d in bars]) for k in ['open','close']]
    def trend(x):
        return x.ewm(span=fast,adjust=False,min_periods=fast).mean()>x.ewm(span=slow,adjust=False,min_periods=slow).mean()
    signals=[]
    for s,d in zip(COINS,bars):
        hold=trend(d.close)
        if multi:
            for higher in ['1h','1d']:
                h=read(s,higher)
                h['close']=trend(h.close).astype(float)
                hold &= align(d,h).eq(1)
        signals.append(hold)
    target=np.column_stack(signals)
    flat=(bars[0].close_time.to_numpy()+1)%86400000==0 if tf in ('5m','1h') else np.zeros(len(op),bool)
    flat[-1]=True
    r=simulate(op,cl,target,flat)
    trades=closed(r['fills'],1)
    assert abs(sum(a[-1] for a in trades)-r['change']*100)<.001
    return dict(interval=tf,rule=f'EMA {fast}/{slow}'+(' with hourly and daily agreement' if multi else ''),bars=len(op),trades=len(trades),
                wins=sum(a[-1]>0 for a in trades),net_pct=r['change'],max_dd_pct=r['dd']*100,halt=r['halted'])
if __name__=='__main__':
    rows=[replay(tf,3,8) for tf in [*SIZES,'1M']]
    rows.extend([replay('5m',8,40),replay('5m',8,40,True)])
    d=pd.DataFrame(rows)
    d.to_csv(ROOT/'replay.csv',index=False)
    print(d.round(3).to_string(index=False))
