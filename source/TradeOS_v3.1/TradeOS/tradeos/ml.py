"""Walk-forward entry filter. No order API."""
from pathlib import Path
import numpy as np
import pandas as pd
import lightgbm as lgb
from .regimes import dataset,rules
from .portfolio import simulate

PAIRS='BTC/ETH SOL/XRP ADA/LINK LTC/BNB DOGE/DOT BCH/ETC ATOM/XLM TRX/VET FIL/UNI AAVE/NEAR'.split()
OUT=Path('reports/ml')

def features(x,y):
    c=x.close
    p=y.close
    r=c.pct_change()
    return pd.DataFrame(dict(day=r,week=c.pct_change(7),month=c.pct_change(30),
        lead=c.pct_change(30)-p.pct_change(30),trend=c/c.rolling(100).mean()-1,
        peertrend=p/p.rolling(100).mean()-1,vol=r.rolling(20).std(),
        volume=x.volume/x.volume.rolling(20).mean(),spread_proxy=(x.high-x.low)/c,
        pullback=c/c.rolling(30).max()-1,corr=r.rolling(30).corr(p.pct_change())
        )).replace([np.inf,-np.inf],np.nan)

def episodes(mask):
    edges=np.diff(np.r_[0,mask,0].astype(int))
    return list(zip(np.where(edges==1)[0].tolist(),np.where(edges==-1)[0].tolist()))

def training(df,start):
    return df.loc[df.exit<start]

def closed(fills,cost):
    positions={}
    trades=[]
    for t,j,q,px,phase in fills:
        if q>0:
            assert j not in positions
            positions[j]=[t,0.,0.]
        a=positions[j]
        a[1]+=q
        a[2]-=px*q+abs(q)*px*.0015*cost
        if abs(a[1])<1e-9:
            trades.append((a[0],t,j,a[2]))
            del positions[j]
    assert not positions
    return trades

def fit(df,cols):
    model=lgb.LGBMClassifier(n_estimators=60,num_leaves=7,max_depth=3,learning_rate=.05,
        min_child_samples=25,reg_lambda=2,random_state=7,n_jobs=1,verbosity=-1)
    model.fit(df[cols],df.win.astype(int))
    return model.booster_

def run():
    OUT.mkdir(exist_ok=True)
    books={}
    rows=[]
    for pair in PAIRS:
        ds=[dataset(c) for c in pair.split('/')]
        op,cl=[np.column_stack([x[k] for x in ds]) for k in ('open','close')]
        mask=rules(ds)['Combined']
        books[pair]=(op,cl,mask)
        for j in range(2):
            x=features(ds[j],ds[1-j])
            cols=x.columns.tolist()
            for i,e in episodes(mask[:,j]):
                if i+1>=len(op): continue
                # Unconstrained net unit return is a label proxy. The portfolio replay
                # below independently enforces actual trims, forced exits and halts.
                done=e+1<len(op)
                win=op[e+1,j]*.9995*.9985>op[i+1,j]*1.0005*1.0015 if done else None
                rows.append(dict(pair=pair,asset=j,start=i,end=e,exit=e+1 if done else np.nan,
                                 win=win,**x.iloc[i].to_dict()))
    df=pd.DataFrame(rows)
    dates=pd.to_datetime(ds[0].timestamp,unit='ms').dt.strftime('%Y-%m-%d')
    results=[];ledger=[];audit=[]
    for lo in [905,1270,1635]:
        hi=lo+365
        train=training(df,lo)
        test=df[(df.start>=lo)&(df.start<hi-1)].copy()
        assert train.exit.max()<lo and test.start.min()>=lo
        model=fit(train,cols)
        test['score']=model.predict(test[cols],num_threads=1)
        test['training_count']=len(train)
        test['last_training_exit']=dates.iloc[int(train.exit.max())]
        test['signal_date']=test.start.map(dates)
        test['fold']=dates.iloc[lo]
        audit.append(test)
        for pair,(op,cl,base) in books.items():
            for threshold in [0,.5,.6]:
                s=np.zeros_like(base[lo:hi])
                for row in test[(test.pair==pair)&(test.score>=threshold)].itertuples():
                    s[row.start-lo:min(row.end,hi)-lo,row.asset]=True
                for cost in (1,2):
                    r=simulate(op[lo:hi],cl[lo:hi],s,np.arange(365)==364,friction=cost)
                    trades=closed(r['fills'],cost)
                    assert abs(sum(a[3] for a in trades)-r['change']*100)<.001
                    meta=dict(pair=pair,fold=dates.iloc[lo],threshold=threshold,cost=cost)
                    results.append(dict(**meta,net_pct=r['change'],dd_pct=r['dd']*100,
                                        halt=r['halted'],trades=len(trades)))
                    for a,b,j,pnl in trades:
                        ledger.append(dict(**meta,coin=pair.split('/')[j],entry=dates.iloc[lo+a],
                                           exit=dates.iloc[lo+b],pnl=pnl))
    windows=pd.DataFrame(results)
    trades=pd.DataFrame(ledger)
    windows.to_csv(OUT/'windows.csv',index=False)
    trades.to_csv(OUT/'closed.csv',index=False)
    pd.concat(audit).to_csv(OUT/'predictions.csv',index=False)
    summary=[]
    for (threshold,cost),g in windows.groupby(['threshold','cost']):
        z=trades[(trades.threshold==threshold)&(trades.cost==cost)].pnl
        loss=-z[z<0].sum()
        summary.append(dict(threshold=threshold,cost=cost,trades=len(z),wins=(z>0).sum(),
            win_pct=100*(z>0).mean(),profit_factor=z[z>0].sum()/loss if loss else np.nan,
            avg_pnl=z.mean(),mean_pct=g.net_pct.mean(),worst_dd=g.dd_pct.max(),halts=g.halt.sum()))
    table=pd.DataFrame(summary)
    table.to_csv(OUT/'summary.csv',index=False)
    print(table.round(4).to_string(index=False))
    fit(training(df,2000),cols).save_model(str(OUT/'shadow.txt'))

if __name__=='__main__':run()

def shadow(frames):
    """Score fresh BTC/ETH daily entries for observation only."""
    m=rules(frames)['Combined']
    j=np.flatnonzero(m[-1]&~m[-2])
    if not len(j): return {'status':'no new entry'}
    i=int(j[0])
    model=lgb.Booster(model_file=str(OUT/'shadow.txt'))
    x=features(frames[i],frames[1-i]).iloc[[-1]]
    score=float(model.predict(x,validate_features=True,num_threads=1)[0])
    return {'status':'research only','symbol':['BTC','ETH'][i],'score':score,'above_cutoff':score>=.6}
