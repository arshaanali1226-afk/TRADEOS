"""Stress the unchanged decisions using mark highs, lower exposure and explicit loss rules."""
from engine import Replay,ROOT,pd,np,grid,read,START
from itertools import product
def marks(sim):
    out={}
    for s in sim.market:
        data=pd.concat([read(q) for q in sorted((ROOT/'marks').glob(s+'_*.csv'))])
        assert data.groupby(level=0).nunique().max().max()==1
        data=data[~data.index.duplicated()]
        assert (data>0).all().all() and (data[2]>=data[[1,3]].max(axis=1)).all()
        out[s]=data[2].reindex(grid).values
    return out

def stress(sim,m,scale,limit,cost,maintenance,delay=4):
    # Loss rules are checked against mark highs and exit at next hourly contract open.
    # A margin event during that hour takes priority. Threshold and adverse gaps are approximate.
    cash=START;fee=.002*cost;nav=np.full(len(grid),np.nan);nav[0]=cash
    last=0;records=[];liq=False
    for t in sim.opportunities(delay):
        if t.begin<last:continue
        amt=scale*cash
        high=m[t.symbol][t.begin:t.end]/t.open_price
        assert np.isfinite(high).all()
        hourly=cash+amt*(1-t.price+t.funding-fee)
        threshold=(1+1/scale+t.funding[:-1]-fee)/(1+maintenance)
        hit=np.flatnonzero(high>=threshold)
        j=hit[0] if len(hit) else len(t.high)
        stops=np.flatnonzero(amt*(high-1-t.funding[:-1]+fee*(1+high))>=limit*cash) if limit else []
        why=t.reason
        if len(stops) and stops[0]<j:
            j=stops[0]+1;why='next_open_stop'
            if j<len(high) and t.price[j]>=threshold[j]:why='margin'
        elif len(hit):why='margin'
        if why=='margin':
            liq=True;price=max(threshold[j],t.price[j])
        else:price=t.price[j]
        finish=max(0,cash+amt*(1-price+t.funding[j]-fee*(1+price)))
        last=t.begin+j
        nav[t.begin:last]=hourly[:j];nav[last]=finish
        records.append([grid[t.begin],grid[last],t.symbol,why,amt,price,finish-cash,finish])
        cash=finish
        if liq:break
    nav=pd.Series(nav).ffill().values
    pnl=np.diff(np.r_[START,nav[24::24]])
    dd=1-nav/np.maximum.accumulate(np.maximum(START,nav))
    assert np.isclose(sum(r[-2] for r in records),cash-START)
    return [cash,pnl.mean(),pnl.min(),pnl.max(),int((pnl>=1000).sum()),100*dd.max(),len(records),sum(r[3]=='next_open_stop' for r in records),liq],records

def minute_check(sim):
    ref=next(x for x in sim.opportunities(4) if x.symbol=='ZRO' and grid[x.begin]==pd.Timestamp('2025-03-19 04:00'))
    price=read(ROOT/'ZRO_last_minutes.csv')
    mark=read(ROOT/'ZRO_mark_price_minutes.csv')
    assert mark.index.equals(price.index) and len(mark)==1440
    assert mark.index.equals(pd.date_range('2025-03-21',periods=1440,freq='min'))
    f=read(ROOT/'data/ZRO.fund')
    net=(f[1]*f[2]).cumsum()
    fund=(net.reindex(mark.index,method='ffill')-net.asof(grid[ref.begin]))/ref.open_price
    tr=ref.open_price*(1+1/3+fund-.002)/1.05
    m=read_mark_series(sim,ref)
    earlier=grid[ref.begin:ref.end]<mark.index[0]
    assert (m[earlier]<ref.open_price*(1+1/3+ref.funding[:-1][earlier]-.002)/1.05).all()
    i=mark.index[mark[2]>=tr][0]
    check=pd.DataFrame(dict(mark_high=mark[2],contract_high=price[2],threshold=tr,short_entry=ref.open_price))
    check.loc[i-pd.Timedelta(minutes=5):i+pd.Timedelta(minutes=5)].to_csv(ROOT/'trigger_check.csv')
    print('First minute mark crossed the simulated threshold',i,check.loc[i].round(6).to_dict())
def read_mark_series(sim,t):
    return marks(sim)[t.symbol][t.begin:t.end]
if __name__=='__main__':
    summary=[];logs=[]
    for name in ['dev','transfer']:
        sim=Replay(name)
        m=marks(sim) if name=='transfer' else {k:v[0][:,1] for k,v in sim.market.items()}
        for scale,loss,cost,maintenance in product([.15,.5,1,2,3,5],[0,.02],[1,2],[.01,.05]):
            key=[name,scale,loss,cost,maintenance]
            result,trades=stress(sim,m,scale,loss,cost,maintenance)
            summary.append(key+result)
            logs.extend(key+t for t in trades)
        if name=='transfer':minute_check(sim)
    keys='panel scale stop cost maintenance'.split()
    pd.DataFrame(logs,columns=keys+'entry exit symbol reason size fill_ratio pnl balance'.split()).to_csv(ROOT/'protection_trades.csv',index=False)
    df=pd.DataFrame(summary,columns=keys+'end mean worst best target_days dd_pct trades stops margin'.split())
    df.to_csv(ROOT/'protection.csv',index=False)
    print(df.query("panel=='transfer' and cost==1 and maintenance==.05").round(3).to_string(index=False))
