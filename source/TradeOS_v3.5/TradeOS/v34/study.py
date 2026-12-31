"""Offline four-hour opportunity research."""
from v32.universe import universe
from v32.agent import signals,fill,returns,stats,np,pd,Path
from sklearn.ensemble import RandomForestRegressor
import joblib
OUT=Path('v34')
def candidates(x):
    c,h,l=x['close'],x['high'],x['low']
    v=x['volume']
    atr=(np.maximum(h,c.shift())-np.minimum(l,c.shift())).rolling(14).mean()/c
    risk=(1.6*atr).clip(.012,.06)
    flow=x['buy']/v-.5
    rel=v/v.shift().rolling(42).mean()
    liquid=x['quote'].rolling(42).median()>300000
    drift=c.pct_change(42)
    z=(c-c.rolling(30).mean())/c.rolling(30).std()
    high=h.shift().rolling(24).max()
    low=l.shift().rolling(24).min()
    events=[(i,j,k,s) for i,j,k,s,*_ in signals(x)]
    for s in [1,-1]:
        edge=low if s==1 else high
        wick=l if s==1 else h
        pivot=h.shift().rolling(6).max() if s==1 else l.shift().rolling(6).min()
        turn=(c-x['open'])*s>0
        masks={'counter':(z.shift()*s<-1.8)&turn&(drift*s<0),
               'sweep':((wick-edge)*s<0)&((c-edge)*s>0)&turn&(rel>1.2),
               'structure':((c-pivot)*s>0)&(c.pct_change(18).shift()*s<0)}
        for name,m in masks.items():
            for i,j in zip(*np.where((m&~m.shift(fill_value=False)&liquid).values)):
                events.append((i,j,name,s))
    d=pd.DataFrame(events,columns=['bar','asset','rule','side']).sort_values(['bar','asset','rule','side']).reset_index(drop=True)
    idx=(d.bar.values,d.asset.values)
    d['risk']=risk.values[idx]
    for k,y in dict(drift=drift,day=c.pct_change(6),z=z,pressure=flow,position=(c-low)/(high-low)-.5,market=drift.sub(drift.median(axis=1),axis=0)).items():
        d[k]=y.values[idx]*d.side
    d['volume']=rel.values[idx]
    d['entry']=d.bar+1
    return d.replace([np.inf,-np.inf],np.nan).dropna().reset_index(drop=True),c.ewm(span=6,adjust=False).mean().values,flow.values
def trade(b,ema,flow,r,adaptive=False,delay=0,mult=1):
    i=r.entry+delay
    a=r.asset
    s=r.side
    path=b[i:i+18,a]
    j,v,why=fill(path,s,r.risk)
    if adaptive:
        for t in range(2,j):
            if s*(path[t,3]-ema[i+t,a])<0 and s*flow[i+t,a]<0:
                j=t+1
                v=path[j,0]
                why='reverse'
                break
    px=path[:j+1,3].copy()
    px[-1]=v
    return i,i+j,why,returns(px,path[0,0],s,mult),v
def run():
    x=universe()
    ts=pd.to_datetime(x['close'].index,unit='ms')
    names=x['close'].columns
    b=np.stack([x[k].values for k in ['open','low','high','close']],axis=2)
    d,ema,flow=candidates(x)
    split=ts.searchsorted(pd.Timestamp('2025-01-01'))
    d=d[d.entry+19<=len(ts)].copy()
    train=d.entry+18<=split
    test=d.entry>=split
    features=pd.get_dummies(d.drop(columns=['bar','asset','entry']),dtype=float)
    def outcome(r):
        _,_,why,path,_=trade(b,ema,flow,r)
        return float(why=='target'),path[-1]
    y=np.array([outcome(r) for r in d.itertuples()])
    model=RandomForestRegressor(n_estimators=60,max_depth=8,min_samples_leaf=100,max_features=.7,random_state=42,n_jobs=3)
    model.fit(features[train],y[train])
    joblib.dump((model,list(features.columns)),OUT/'model.joblib',compress=3)
    h=d[test].copy()
    h[['prob','ev']]=model.predict(features[test])
    h[['hit','net']]=y[test]
    print(train.sum(),len(h),y[train,0].mean(),((h.hit-y[train,0].mean())**2).mean(),((h.hit-h.prob)**2).mean(),flush=True)
    h.assign(time=ts[h.entry],symbol=names[h.asset]).to_csv(OUT/'opportunities.csv.gz',index=False)
    ledger=[];rows=[];choices=[]
    for mode in ['fixed','dynamic','protected','double','late','legacy','new','short','long','counter','sweep','structure']:
        g=h[h.ev>0]
        new=['counter','sweep','structure']
        if mode in new:g=g[g.rule==mode]
        if mode=='legacy':g=g[~g.rule.isin(new)]
        if mode=='new':g=g[g.rule.isin(new)]
        if mode in ['short','long']:g=g[g.side==(1 if mode=='long' else -1)]
        best=g.sort_values(['entry','ev','bar','asset','rule'],ascending=[True,False,True,True,True]).drop_duplicates('entry')
        eq=peak=10000.
        last=-1;dd=0;log=[]
        for r in best.itertuples():
            if r.entry<=last or (mode=='protected' and dd>=.05):continue
            i,last,why,path,v=trade(b,ema,flow,r,mode!='fixed',int(mode=='late'),2 if mode=='double' else 1)
            w=min(.15,.005/(r.risk+.004))
            nav=eq*(1+w*path)
            peaks=np.maximum.accumulate(np.r_[peak,nav])[1:]
            peak=peaks[-1];dd=max(dd,(1-nav/peaks).max())
            row=dict(mode=mode,time=ts[i],exit_bar=ts[last],symbol=names[r.asset],rule=r.rule,side=r.side,prob=r.prob,ev=r.ev,entry=b[i,r.asset,0],price=v,reason=why,equity=nav[-1],pnl=nav[-1]-eq,dd=dd)
            if mode=='dynamic':
                _,_,_,fixed,_=trade(b,ema,flow,r)
                row['same_entry_fixed_pnl']=eq*w*fixed[-1]
            eq=nav[-1];log.append(row)
        ledger.extend(log)
        rows.append(dict(mode=mode,**stats(log)))
        if mode=='dynamic':
            actions=pd.DataFrame(index=ts[split:-18])
            actions['action']='cash'
            for r in log:
                actions.loc[r['time']:r['exit_bar'],'action']='holding'
                actions.loc[r['time'],'action']='long' if r['side']==1 else 'short'
            actions.to_csv(OUT/'decisions.csv',index_label='time')
    pd.DataFrame(ledger).to_csv(OUT/'ledger.csv',index=False)
    pd.DataFrame(rows).to_csv(OUT/'results.csv',index=False)
if __name__=='__main__':run()
