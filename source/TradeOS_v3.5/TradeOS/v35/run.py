from v34.study import *
OUT=Path('v35')
def align(ts,name,field):
    a=pd.read_csv(OUT/(name+'.csv'))
    assert a.time.is_monotonic_increasing and a.time.is_unique
    return pd.merge_asof(pd.DataFrame({'decision':ts.as_unit('ms').asi8}),a,left_on='decision',right_on='time',allow_exact_matches=False,tolerance=12*3600000)[field].values
def run():
    x=universe()
    c=x['close']
    ts=pd.to_datetime(c.index,unit='ms')
    b=np.stack([x[k].values for k in ['open','low','high','close']],axis=2)
    d,ema,flow=candidates(x)
    split=ts.searchsorted(pd.Timestamp('2025-01-01'))
    d=d[d.entry+19<=len(ts)].copy()
    train=d.entry+18<=split
    test=d.entry>=split
    f=pd.get_dummies(d.drop(columns=['bar','asset','entry']),dtype=float)
    def outcome(r):
        _,_,why,path,_=trade(b,ema,flow,r)
        return float(why=='target'),path[-1]
    y=np.array([outcome(r) for r in d.itertuples()])
    h=d[test].copy()
    h[['hit','net']]=y[test]
    orig=pd.read_csv('v34/opportunities.csv.gz')
    np.testing.assert_allclose(orig.net,h.net,atol=1e-10)
    assert (orig.rule.values==h.rule.values).all()
    t=d.bar.values
    fund=align(ts,'fund','value')
    assert np.isfinite(fund[d.entry]).all()
    bitcoin=pd.DataFrame(index=f.index)
    for n in [1,6,42]:
        r=c.pct_change(n)
        bitcoin['btc'+str(n)]=r.BTC.values[t]*d.side
        bitcoin['relative'+str(n)]=(r.values[t,d.asset]-r.BTC.values[t])*d.side
    bitcoin['breadth']=(c.pct_change(6)>0).mean(axis=1).values[t]
    bitcoin['corr']=c.pct_change().rolling(42).corr(c.BTC.pct_change()).values[t,d.asset]
    rates=pd.DataFrame({'fund':fund[d.entry],'signed':fund[d.entry]*d.side,'week':pd.Series(fund).rolling(42).mean().values[d.entry]},index=f.index)
    rows=[];logs=[];metrics=[]
    for label,add in [('baseline',[]),('funding',[rates]),('bitcoin',[bitcoin]),('both',[bitcoin,rates])]:
        if add:
            z=pd.concat([f]+add,axis=1)
            assert np.isfinite(z.values).all()
            m=RandomForestRegressor(n_estimators=60,max_depth=8,min_samples_leaf=100,max_features=.7,random_state=42,n_jobs=3)
            m.fit(z[train],y[train])
            h[['prob','ev']]=m.predict(z[test])
            joblib.dump((m,list(z.columns)),OUT/(label+'.joblib'),compress=3)
        else:h[['prob','ev']]=orig[['prob','ev']].values
        for year in [0,2025,2026]:
            u=h if not year else h[ts[h.entry].year==year]
            metrics.append(dict(model=label,year=year,n=len(u),brier=((u.hit-u.prob)**2).mean(),constant=((u.hit-y[train,0].mean())**2).mean(),ev_mae=(u.ev-u.net).abs().mean()))
        best=h[h.ev>0].sort_values(['entry','ev','bar','asset','rule'],ascending=[True,False,True,True,True]).drop_duplicates('entry')
        for mode in ['dynamic','protected','double','late']:
            eq=peak=10000.;last=-1;dd=0;log=[]
            for r in best.itertuples():
                if r.entry<=last or (mode=='protected' and dd>=.05):continue
                i,last,why,path,v=trade(b,ema,flow,r,True,int(mode=='late'),2 if mode=='double' else 1)
                nav=eq*(1+min(.15,.005/(r.risk+.004))*path)
                peaks=np.maximum.accumulate(np.r_[peak,nav])[1:]
                peak=peaks[-1];dd=max(dd,(1-nav/peaks).max())
                log.append(dict(model=label,mode=mode,time=ts[i],exit_bar=ts[last],asset=c.columns[r.asset],side=r.side,rule=r.rule,prob=r.prob,ev=r.ev,reason=why,pnl=nav[-1]-eq,equity=nav[-1],dd=dd))
                eq=nav[-1]
            logs.extend(log)
            rows.append(dict(model=label,mode=mode,**stats(log)))
        print(label,rows[-4],flush=True)
    for name,data in [('results',rows),('ledger',logs),('metrics',metrics)]:pd.DataFrame(data).to_csv(OUT/(name+'.csv'),index=False)
if __name__=='__main__':run()
