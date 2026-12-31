"""Fixed daily tests. See DESIGN.md for the predeclared comparisons."""
from pathlib import Path
import numpy as np
import pandas as pd
from .engine import validate
from .portfolio import simulate
from .library_rules import signals

def rules(frames):
    prices=pd.concat([x.close for x in frames],axis=1,ignore_index=True)
    returns=prices.pct_change(30,fill_method=None)
    regime=(prices>prices.rolling(100).mean()).all(axis=1).to_numpy()
    top=(returns.rank(axis=1,ascending=False,method='min')==1)&(returns>0)
    leader=top.to_numpy() & (top.sum(axis=1).to_numpy()[:,None]==1)
    both=np.ones_like(leader)
    ref=[signals(d) for d in frames]
    return {'Combined':leader & regime[:,None],'Leader':leader,'Regime':both & regime[:,None],
            'Matched passive':both,'Passive pair':both,'EMA 8/40':np.column_stack([r['Prior EMA 8/40'] for r in ref]),
            'FT001':np.column_stack([r['FT001 HA'] for r in ref]),'Cash':~both}

def dataset(coin):
    p=('history/'+coin+'USDT_1d.csv' if coin in ('BTC','ETH') else
       'comparison/'+coin+'USDT_1d.csv' if coin in ('SOL','XRP') else 'external/'+coin+'.csv')
    x=pd.read_csv(p if Path(p).exists() else 'ml_data/'+coin+'.csv')
    end=int(pd.Timestamp('2026-12-28',tz='UTC').timestamp()*1000)
    x=x[x.timestamp<end].tail(2000).reset_index(drop=True)
    validate(x)
    if not np.array_equal(x.timestamp,end+np.arange(-2000,0)*86400000) or not (x.close_time==x.timestamp+86399999).all():
        raise ValueError('Unaligned data '+coin)
    return x

def run():
    rows=[]
    for pair in ['BTC/ETH','SOL/XRP','ADA/LINK','LTC/BNB']:
        frames=[dataset(c) for c in pair.split('/')]
        op,cl=[np.column_stack([x[k] for x in frames]) for k in ('open','close')]
        choices=rules(frames)
        for name,mask in choices.items():
            for start,end in [(i,i+365) for i in range(175,2000,365)]+[(175,2000)]:
                # Reset event-based rule at each window start.
                if name=='FT001':
                    reset=np.zeros(len(mask),bool)
                    reset[start-1]=True
                    mask=np.column_stack([signals(x,reset)['FT001 HA'] for x in frames])
                flat=np.zeros(end-start,bool)
                flat[-1]=True
                for cost in [1,2]:
                    r=simulate(op[start:end],cl[start:end],mask[start:end],flat,
                               budget=.5 if name=='Matched passive' else 1.,friction=cost)
                    date=lambda i:str(pd.Timestamp(frames[0].timestamp.iat[i],unit='ms').date())
                    rows.append(dict(pair=pair,rule=name,window='continuous' if end-start>365 else str((start-175)//365+1),
                                     first=date(start),last=date(end-1),cost=cost,net_pct=r['change'],dd=100*r['dd'],
                                     halt=r['halted'],entries=sum(x[2]>0 for x in r['fills']),fills=len(r['fills'])))
    df=pd.DataFrame(rows)
    df.to_csv('reports/regimes.csv',index=False)
    print(df[(df.rule=='Combined')&(df.cost==1)].round(2).to_string(index=False))
if __name__=='__main__': run()
