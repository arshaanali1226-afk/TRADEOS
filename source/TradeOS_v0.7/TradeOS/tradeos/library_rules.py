"""Independent signal adaptations. See STRATEGIES.md for upstream examples."""
import numpy as np
import pandas as pd
import talib as ta
from .portfolio import simulate,load
from .engine import validate

def book(entries,exits,reset):
    state=False
    result=[]
    for enter,leave,flat in zip(entries,exits,reset,strict=True):
        state=bool((state or enter) and not (leave or flat))
        result.append(state)
    return np.asarray(result)

def cross(x,y):
    return np.r_[False,(x[1:]>y[1:]) & (x[:-1]<=y[:-1])]

def signals(d,reset=None):
    o,h,l,c=[d[k].to_numpy(dtype=float) for k in ('open','high','low','close')]
    if reset is None: reset=np.zeros(len(c),bool)
    f,m,s=[ta.EMA(c,timeperiod=n) for n in (20,50,100)]
    ha=(o+h+l+c)/4
    seed=ha.copy()
    seed[0]=(o[0]+c[0])/2
    haopen=pd.Series(np.r_[seed[0],ha[:-1]]).ewm(alpha=.5,adjust=False).mean().to_numpy()
    k,_=ta.STOCH(h,l,c)
    rsi=ta.RSI(c)
    typical=pd.Series((h+l+c)/3).rolling(20)
    lower=(typical.mean()-2*typical.std()).to_numpy()
    hammer=ta.CDLHAMMER(o,h,l,c)>0
    a,b=ta.SMA(c,10),ta.SMA(c,20)
    return {
      'FT001 HA':book(cross(f,m)&(ha>f)&(ha>haopen),cross(m,s)&(ha<f)&(ha<haopen),reset),
      'FT002 hammer':book((rsi<30)&(k<20)&(c<lower)&hammer,(ta.SAR(h,l)>c)&(np.tanh((rsi-50)/10)>.3),reset),
      'SMA 10/20':book(cross(a,b),cross(b,a),reset),
      'Prior EMA 8/40':(d.close.ewm(span=8,adjust=False).mean()>d.close.ewm(span=40,adjust=False,min_periods=40).mean()).to_numpy(),
      'Passive capped':np.ones(len(d),bool),
      'Cash':np.zeros(len(d),bool)}
def compare(pair,interval):
    if pair=='BTC ETH':
        frames,t=load('history',interval)
    else:
        frames=[pd.read_csv(f'comparison/{coin}USDT_{interval}.csv') for coin in pair.split()]
        step={'5m':300000,'1d':86400000}[interval]
        t=frames[0].timestamp.to_numpy()
        for d in frames:
            validate(d)
            if not np.array_equal(d.timestamp,t) or not (np.diff(t)==step).all() or not (d.close_time==t+step-1).all():
                raise ValueError('Invalid history')
    op,cl=[np.column_stack([x[k] for x in frames]) for k in ['open','close']]
    flat=(frames[0].close_time.to_numpy()+1)%86400000==0 if interval!='1d' else np.zeros(len(t),bool)
    bounds=np.linspace(100,len(t),4,dtype=int)
    reset=flat.copy()
    reset[bounds[:-1]-1]=True
    rules=[signals(x,reset) for x in frames]
    rows=[]
    for name in rules[0]:
        mask=np.column_stack([r[name] for r in rules])
        for fold,(i,j) in enumerate(zip(bounds[:-1],bounds[1:]),1):
            end=flat[i:j].copy()
            end[-1]=True
            r=simulate(op[i:j],cl[i:j],mask[i:j],end)
            rows.append(dict(pair=pair,interval=interval,rule=name,window=fold,
                first=str(pd.Timestamp(t[i],unit='ms')),last=str(pd.Timestamp(t[j-1],unit='ms')),
                net_pct=r['change'],drawdown_pct=100*r['dd'],halt=r['halted'],
                entries=sum(f[2]>0 for f in r['fills']),fills=len(r['fills'])))
    return rows

def run():
    table=pd.DataFrame([r for pair,interval in [('BTC ETH','1d'),('BTC ETH','15m'),('SOL XRP','1d'),('SOL XRP','5m')] for r in compare(pair,interval)])
    table.to_csv('reports/strategy_windows.csv',index=False)
    summary=table.groupby(['pair','interval','rule'],sort=False).agg(mean_pct=('net_pct','mean'),positive=('net_pct',lambda x:sum(x>0)),worst_dd_pct=('drawdown_pct','max'),halts=('halt','sum'),entries=('entries','sum')).reset_index()
    summary.to_csv('reports/strategy_summary.csv',index=False)
    print(summary.round(3).to_string(index=False))
if __name__=='__main__':run()
