"""BTC spot only. No network calls or broker routing."""
import json
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from v1.signals import make, INPUTS, RULES
from .native import periods
from .clean import out

def load(tf):
    return pd.read_pickle(out/(tf+'.pkl')).loc[:'2026-06-14']

def setups(q):
    d=load('1h')
    d['delta']=2*d.buy-d.volume
    d['close_time']=d.index.as_unit('ms').asi8+3599999
    x=make(d.reset_index(drop=True))
    x.index=d.index+pd.Timedelta('1h')
    four=load('4h').close.asfreq('4h')
    day=four.resample('1D').last().where(four.resample('1D').count()==6)
    for c,tf,k in [(four,'4h','four_hour'),(day,'1d','daily')]:
        r=c.pct_change(fill_method=None).shift(freq=tf)
        x[k]=r.reindex(x.index,method='ffill')
    x['pressure']=((q.buy/q.volume)-.5).shift(freq='15min').reindex(x.index)
    complete=pd.Series(d.index,index=x.index).diff().eq(pd.Timedelta('1h')).rolling(720).sum()==720
    return x.loc[complete & x[list(RULES)].any(axis=1)].dropna().copy()

def simulate(x,q):
    grid=q.asfreq('15min')
    bars=grid[['open','low','high','close']].values
    rows=[]
    intact=grid.open.notna()[::-1].rolling(192).sum()[::-1].eq(192).values
    for t,i in zip(x.index,grid.index.get_indexer(x.index)):
        if i<0 or not intact[i]: continue
        p=bars[i,0]
        stop,target=p*.98,p*1.05
        for j,(op,low,high,close) in enumerate(bars[i:i+192]):
            if np.isnan(op):
                raise ValueError('missing execution bar at '+str(grid.index[i+j]))
            if op<=stop: price,why=op,'gap'
            elif op>=target: price,why=target,'target'
            elif low<=stop: price,why=stop,'stop'
            elif high>=target: price,why=target,'target'
            elif j==191: price,why=close,'time'
            else: continue
            rows.append((t,grid.index[i+j]+pd.Timedelta('15min'),p,price,why,i,i+j))
            break
    return x.join(pd.DataFrame(rows,columns='time exit entry price reason first last'.split()).set_index('time'),how='inner')

def factor(cost):
    return (1-.0015*cost)*(1-.0005*cost)/((1+.0015*cost)*(1+.0005*cost))

features=INPUTS+['pressure']
def fit(train,test):
    m=RandomForestRegressor(n_estimators=100,min_samples_leaf=60,max_features=.6,random_state=42,n_jobs=2)
    m.fit(train[features],train.net)
    return m,m.predict(test[features])

def portfolio(g,curve,period,name,cost):
    equity=peak=10000.
    busy=-1
    dd=0
    pnl=[]
    for r in g.itertuples():
        if r.first<=busy or dd>=.05: continue
        busy=r.last
        path=curve[r.first:r.last+1].copy()
        path[-1]=r.price
        nav=equity*(1+.15*(path/r.entry*factor(cost)-1))
        peaks=np.maximum.accumulate(np.r_[peak,nav])[1:]
        dd=max(dd,float((1-nav/peaks).max()))
        peak=peaks[-1]
        gain=nav[-1]-equity
        equity=nav[-1]
        pnl.append(gain)
        trades.append([period,name,cost,r.Index,r.exit,r.reason,gain,equity])
    loss=-sum(v for v in pnl if v<0)
    stats.append(dict(period=period,system=name,cost=cost,n=len(pnl),win_pct=100*np.mean(np.array(pnl)>0) if pnl else None,pf=sum(v for v in pnl if v>0)/loss if loss else None,dd_pct=100*dd,ending=equity,return_pct=equity/100-100,expectancy=np.mean(pnl) if pnl else None))

stats=[]
trades=[]
def run():
    stats.clear()
    trades.clear()
    q=load('15min')
    for tf in ['1h','4h','1d']:
        g=q.close.resample(tf)
        err=(g.last()/load(tf).close-1).abs().where(g.count()==pd.Timedelta(tf)/pd.Timedelta('15min'))
        print(tf,'close mismatches',sum(err>.0001))
    x=simulate(setups(q),q)
    x['net']=x.price/x.entry*factor(1)-1
    x['rule']=x[list(RULES)].apply(lambda a:'+'.join(a.index[a]),axis=1)
    curve=q.asfreq('15min').close.values
    def window(a,b):
        return x[(x.index>=a)&(x.index<pd.Timestamp(b)-pd.Timedelta('48h'))].copy()
    train=window(*periods['train'])
    for period,(a,b) in periods.items():
        h=window(a,b)
        variants={'all':h,**{r:h[h[r]] for r in RULES}}
        if period!='train':
            model,h['score']=fit(train,h)
            x.loc[h.index,'score']=h.score
            variants['filtered']=h[h.score>0]
        for k,s in variants.items():
            for cost in [1,2]:
                portfolio(s,curve,period,k,cost)
    import joblib
    joblib.dump(model,out/'filter.joblib',compress=3)
    for year in range(2020,2025):
        a=str(year)+'-01-01'
        h=window(a,str(year+1)+'-01-01')
        _,score=fit(window('2018-01-01',a),h)
        for k,s in [('all',h),('filtered',h[score>0])]:
            portfolio(s,curve,'walk'+str(year),k,1)
    x.to_csv(out/'opportunities.csv',index_label='time')
    pd.DataFrame(trades,columns='period system cost time exit reason pnl equity'.split()).to_csv(out/'ledger.csv',index=False)
    pd.DataFrame(stats).to_csv(out/'results.csv',index=False)
    print(len(x),len(train))
if __name__=='__main__':run()
