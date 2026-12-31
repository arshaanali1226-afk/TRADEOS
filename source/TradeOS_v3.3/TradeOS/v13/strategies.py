"""Daily tutorial signals, derived only from six completed UTC 4h bars."""
from dataclasses import dataclass
import numpy as np
from v11.data import STEP
DAY=6*STEP

@dataclass(frozen=True)
class Config:
    fast:int=6
    slow:int=30
    lookback:int=20
    volume_multiple:float=3.0
    tolerance:float=.01
    expiry_days:int=7
    confirm_days:int=1
    stop:float=.05
    target:float=0.0
    max_hold_days:int=30
    def __post_init__(self):
        if not (1<=self.fast<self.slow and self.lookback>=2 and self.volume_multiple>0
                and 0<=self.tolerance<1 and 1<=self.confirm_days<=self.expiry_days
                and 0<self.stop<1 and self.target>=0 and self.max_hold_days>0):
            raise ValueError("invalid strategy configuration")

def daily(x):
    t=x['close'].index.to_numpy()
    if len(t)%6 or t[0]%DAY or not np.all(np.diff(t)==STEP):
        raise ValueError("requires complete, contiguous UTC days")
    result={}
    for k,method in [('open','first'),('high','max'),('low','min'),('close','last'),('volume','sum')]:
        result[k]=getattr(x[k].groupby(t//DAY*DAY),method)()
    return result

def events(x,cfg=Config()):
    d=daily(x); c=d['close']; h=d['high']; l=d['low']; v=d['volume']
    f=c.rolling(cfg.fast).mean(); s=c.rolling(cfg.slow).mean()
    bull=(f>s)&(f.shift()<=s.shift()); bear=(f<s)&(f.shift()>=s.shift())
    raw=(c>h.shift().rolling(cfg.lookback).max())&(v>cfg.volume_multiple*v.shift().rolling(cfg.lookback).mean())
    signals={'sma':{},'breakout':{}}; exits={}; candidates={}
    for i,day in enumerate(c.index):
        # The next 4h open is the first moment at which this decision is actionable.
        at=int(day+DAY)
        for j,a in enumerate(c.columns):
            if bull.iat[i,j]: signals['sma'].setdefault(at,[]).append((a,None,at))
            if bear.iat[i,j]: exits.setdefault(at,set()).add(a)
            old=candidates.get(a)
            if old:
                k,high,low,origin=old
                within=abs(c.iat[i,j]/high-1)<=cfg.tolerance
                if not within or i-k>cfg.expiry_days: candidates.pop(a,None)
                elif i-k==cfg.confirm_days:
                    signals['breakout'].setdefault(at,[]).append((a,float(low),origin))
                    candidates.pop(a,None)
            if raw.iat[i,j]:
                candidates[a]=(i,h.iat[i,j],l.iat[i,j],int(day+DAY))
    return signals,exits
