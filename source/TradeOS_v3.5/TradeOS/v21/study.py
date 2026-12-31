"""Offline BTC-trained regime models. Run with python -m v21.study."""
from pathlib import Path
import joblib
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from v1.datafeed import volumes,dataset
from v1.signals import make,INPUTS,RULES
from v2 import research as old
OUT=Path('v21')
FLOW=['rv','buy_share','delta6','trade_activity','imbalance24','volume_impulse']
BASE=[k for k in INPUTS if k not in FLOW]+['efficiency']
COST={'zero':(0,0),'lower':(7.5,2.5),'base':(15,5),'stress':(30,10)}
def factor(k):
    fee,slip=np.array(COST[k])/10000
    return (1-fee)*(1-slip)/((1+fee)*(1+slip))
def enrich(d,x):
    c=d.close
    f=pd.DataFrame(index=c.index)
    f['efficiency']=c.diff(72).abs()/c.diff().abs().rolling(72).sum()
    f['imbalance24']=(2*d.buy-d.volume).rolling(24).sum()/d.volume.rolling(24).sum()
    f['volume_impulse']=(2*d.buy-d.volume)/d.volume.rolling(24).mean()
    f.index+=pd.Timedelta('1h')
    x=x.join(f).replace([np.inf,-np.inf],np.nan).dropna()
    x['state']=np.where(x.efficiency>=.18,'trend','range')
    x['stop']=(2*x.atr_pct).clip(.01,.04)
    x['target']=x.stop*np.where(x.state=='trend',2.5,1.5)
    return x
def hourly(d):
    x=make(d)
    d=d.set_index(pd.to_datetime(d.timestamp,unit='ms'))
    x.index=d.index+pd.Timedelta('1h')
    x=x.iloc[720:]
    return d,enrich(d,x.loc[x[list(RULES)].any(axis=1)])
def exit_at(bars,p,s,t):
    lo,hi=p*(1-s),p*(1+t)
    for j,(o,l,h,c) in enumerate(bars):
        if o<=lo: return j,o,'gap'
        if o>=hi: return j,hi,'target'
        if l<=lo: return j,lo,'stop'
        if h>=hi: return j,hi,'target'
    return j,c,'timeout'
def labels(x,q,step):
    bars=q[['open','low','high','close']].values
    rows=[]
    n=48*step
    for r,i in zip(x.itertuples(),q.index.get_indexer(x.index)):
        if i<0 or i+n>len(q): continue
        path=bars[i:i+n]
        if not np.isfinite(path).all(): continue
        p=path[0,0]
        row=dict(time=r.Index,first=i,entry=p)
        for k,s,t in [('fixed',.02,.05),('atr',r.stop,r.target)]:
            j,price,why=exit_at(path,p,s,t)
            row[k+'_last']=i+j
            row[k+'_ratio']=price/p
            row[k+'_why']=why
        rows.append(row)
    return x.join(pd.DataFrame(rows).set_index('time'),how='inner')
def fit(g,cols):
    m=RandomForestRegressor(n_estimators=120,min_samples_leaf=35,random_state=42,max_features=.6,n_jobs=2)
    return m.fit(g[cols],g.atr_ratio*factor('base')-1)
def train(g):
    return {'pooled':fit(g,BASE+FLOW),**{k+mode:fit(h,cols) for k,h in g.groupby('state') for mode,cols in [('price',BASE),('flow',BASE+FLOW)]}}
def score(x,models):
    x=x.copy()
    x['pooled']=models['pooled'].predict(x[BASE+FLOW])
    for state,h in x.groupby('state'):
        for k,cols in [('price',BASE),('flow',BASE+FLOW)]:
            x.loc[h.index,k]=models[state+k].predict(h[cols])
    return x
def replay(q,x,variant,cost,key,ledger):
    k='fixed' if variant in ['fixed','v2'] else 'atr'
    eq=peak=10000.
    dd=0.
    last=-1
    profits=[]
    close=q.close.values
    f=factor(cost)
    for r in x.itertuples():
        if dd>=.05: break
        if r.first<=last: continue
        last=getattr(r,k+'_last')
        path=close[r.first:last+1]/r.entry
        path[-1]=getattr(r,k+'_ratio')
        nav=eq*(1+.15*(path*f-1))
        peaks=np.maximum.accumulate(np.r_[peak,nav])[1:]
        peak=peaks[-1]
        dd=max(dd,(1-nav/peaks).max())
        pnl=nav[-1]-eq
        eq=nav[-1]
        profits.append(pnl)
        ledger.append(dict(**key,time=r.Index,last_bar=q.index[last],state=r.state,reason=getattr(r,k+'_why'),pnl=pnl,equity=eq))
    loss=-sum(v for v in profits if v<0)
    return dict(**key,signals=len(x),n=len(profits),win_pct=100*np.mean(np.array(profits)>0) if profits else None,
                pf=sum(v for v in profits if v>0)/loss if loss else None,dd_pct=100*dd,ending=eq,return_pct=eq/100-100,halt=dd>=.05)
def window(x,a,b):
    return x[(x.index>=a)&(x.index<pd.Timestamp(b)-pd.Timedelta('48h'))]
def run():
    q=old.load('15min')
    x=labels(enrich(old.load('1h'),old.setups(q)),q.asfreq('15min'),4)
    trainset=window(x,'2018','2023')
    print(trainset.state.value_counts(),flush=True)
    models=train(trainset)
    joblib.dump(models,OUT/'models.joblib',compress=3)
    frames=volumes(dataset())
    ledger,results,library=[],[],[]
    def evaluate(asset,q,h,period,model):
        h=score(h,model)
        variants={'fixed':h,'atr':h,**{k:h[h[k]>0] for k in ['pooled','price','flow']}}
        if asset=='BTC15' and not period.startswith('walk'):
            prior=joblib.load('v2/filter.joblib')
            variants['v2']=h[prior.predict(h[old.features])>0]
        library.append(h.assign(asset=asset,period=period))
        for v,z in variants.items():
            for cost in COST:
                key=dict(asset=asset,period=period,variant=v,cost=cost)
                results.append(replay(q,z,v,cost,key,ledger))
    grid=q.asfreq('15min')
    for p in ('validation','test'):
        evaluate('BTC15',grid,window(x,*old.periods[p]),p,models)
    for year in range(2020,2025):
        a,b=str(year),str(year+1)
        evaluate('BTC15',grid,window(x,a,b),'walk'+a,train(window(x,'2018',a)))
    for asset,d in frames.items():
        hourly_q,h=hourly(d)
        h=labels(h,hourly_q,1)
        evaluate(asset,hourly_q,window(h,'2025','2026-06-15'),'transfer',models)
        evaluate(asset,hourly_q,window(h,'2026-06-15','2026-12-29'),'extension',models)
    pd.concat(library).to_csv(OUT/'signals.csv',index_label='time')
    pd.DataFrame(ledger).to_csv(OUT/'ledger.csv',index=False)
    pd.DataFrame(results).to_csv(OUT/'results.csv',index=False)
if __name__=='__main__':run()
