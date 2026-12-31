"""Deterministic two-asset replay. All balances are simulated USDT."""
from pathlib import Path
from itertools import product
import json
import pandas as pd
import numpy as np
from .engine import validate

def load(root,interval):
    frames=[]
    step={'15m':900000,'1d':86400000}[interval]
    for coin in ('BTC','ETH'):
        x=pd.read_csv(Path(root)/f'{coin}USDT_{interval}.csv')
        validate(x)
        if not (x.timestamp.diff().dropna()==step).all() or not (x.close_time==x.timestamp+step-1).all():
            raise ValueError('Non-contiguous candles')
        frames.append(x)
    if not frames[0].timestamp.equals(frames[1].timestamp): raise ValueError('Misaligned symbols')
    return frames,frames[0].timestamp.to_numpy()

def generate(frames):
    c=pd.concat([x.close for x in frames],axis=1,ignore_index=True)
    v=pd.concat([x.volume for x in frames],axis=1,ignore_index=True)
    out={}
    for a,b,gate in product([8,16,24],[40,80],[False,True]):
        trend=c.ewm(span=a,adjust=False).mean()>c.ewm(span=b,adjust=False,min_periods=b).mean()
        out[f'EMA {a}/{b}'+(' volume' if gate else '')]=(trend & (v>v.rolling(20).mean() if gate else True)).to_numpy()
    for n in (10,20,40,80):
        out[f'Momentum {n}']=(c>c.shift(n)).to_numpy()
    return out

def simulate(op,cl,s,flat=None,whole=False,*,budget=1.,friction=1.):
    if not (0<budget<=1 and 0<=friction<=2): raise ValueError("Invalid budget or friction")
    cash=10000.
    q=np.zeros(op.shape[1])
    peak=cash
    dd=max_weight=0.
    halted=False
    curve=[]
    fills=[]
    for i,(prices,mark) in enumerate(zip(op,cl)):
        want=s[i-1].copy() if i else np.zeros(len(q),bool)
        if halted or (flat is not None and i and flat[i-1]): want[:]=False
        nav=cash+q@prices
        def transact(j,delta,px,phase):
            nonlocal cash
            if abs(delta)<1e-11: return
            executed=px*(1+.0005*friction*np.sign(delta))
            cash-=delta*executed+abs(delta)*executed*.0015*friction
            q[j]+=delta
            fills.append([i,int(j),float(delta),float(executed),phase])
        for j in np.flatnonzero(q):
            target=(q[j] if q[j]*prices[j]<=nav*budget*.1998 else nav*budget*.199/prices[j]) if want[j] else 0
            transact(j,(np.floor(target) if whole else target)-q[j],prices[j],'open')
        for j in np.flatnonzero(want & (q==0)):
            if np.count_nonzero(q)>=2: break
            size=nav*budget*.199/prices[j]
            transact(j,np.floor(size) if whole else size,prices[j],'open')
        exposure=q@prices
        max_weight=max(max_weight,exposure/(cash+exposure))
        if cash<0 or max_weight>.400001: raise ValueError('Exposure invariant failed')
        if flat is not None and flat[i]:
            for j in np.flatnonzero(q): transact(j,-q[j],mark[j],'close')
        value=cash+q@mark
        peak=max(peak,value)
        dd=max(dd,1-value/peak)
        halted=bool(halted or dd>=.05)
        curve.append(round(float(value),4))
    return dict(curve=curve,fills=fills,positions=int(np.count_nonzero(q)),halted=halted,
                max_weight=float(max_weight),dd=float(dd),change=curve[-1]/100-100)

def evaluate(root,interval):
    frames,t=load(root,interval)
    op,cl=[np.column_stack([x[k] for x in frames]) for k in ['open','close']]
    flat=(t+900000)%86400000==0 if interval=='15m' else None
    a,b=int(len(t)*.6),int(len(t)*.8)
    choices=generate(frames)
    def run(name,i,j):
        return simulate(op[i:j],cl[i:j],choices[name][i:j],None if flat is None else flat[i:j])
    rows=[]
    for name in choices:
        train,val=run(name,0,a),run(name,a,b)
        rows.append(dict(name=name,train=train['change'],validation=val['change'],eligible=bool(train['fills'] and val['fills'] and not train['halted'] and not val['halted'])))
    valid=[x for x in rows if x['eligible']]
    winner=max(valid or rows,key=lambda x:x['validation'])['name']
    return dict(interval=interval,bars=len(t),start=int(t[b]),end=int(t[-1]),rules=rows,
                name=winner,eligible=bool(valid),result=run(winner,b,len(t)))

if __name__=='__main__':
    results=[evaluate('history',i) for i in ('1d','15m')]
    Path('reports/portfolio.json').write_text(json.dumps(results,allow_nan=False))
    for x in results: print(x['interval'],x['name'],x['eligible'],x['result']['change'],len(x['result']['fills']))
