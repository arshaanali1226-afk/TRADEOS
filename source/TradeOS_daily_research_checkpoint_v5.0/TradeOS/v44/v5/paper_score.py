"""Read-only evaluation of dated paper records. This never sends orders."""
import sqlite3
from datetime import datetime,timezone
from signals5 import ROOT,pd,np
from study import load,symbols
DAY=pd.Timedelta('1D')
def score(forecasts,ds,fs,now):
    if forecasts.entry.duplicated().any():raise ValueError('Duplicate forecast date')
    start=pd.Timestamp('2026-12-31')
    first_open=min(z.index[-1] for z in ds.values())
    last_funding=min(z.index[-1] for z in fs.values())
    ready=min(first_open,last_funding.floor('D'),now.normalize())
    ledger=[];status=[];rows={}
    for row in forecasts.itertuples():
        t=pd.Timestamp(row.entry)
        if (t-start).days%7 or t<start or t!=t.normalize():raise ValueError('Unexpected weekly schedule')
        if not t-DAY<=pd.Timestamp(row.recorded)<t:raise ValueError('Late or stale forecast')
        if pd.Timestamp(row.cutoff)!=t-2*DAY:raise ValueError('Invalid feature cutoff')
        if row.choice not in symbols+['cash'] or not 0<=row.capped<=.15:raise ValueError('Invalid paper forecast')
        if row.choice=='cash' and row.capped!=0:raise ValueError('Cash forecast sized')
        rows[t]=row
    if not rows:raise ValueError('Missing forecast history')
    weeks=pd.date_range(start,max(max(rows),now.normalize()),freq='7D')
    levels={'original':10000.,'capped':10000.,'basket':10000.}
    for t in weeks:
        if t not in rows:
            status.append([t,'missing forecast','unknown',0])
            continue
        row=rows[t];end=min(t+7*DAY,ready)
        n=max(0,(end-t).days)
        status.append([t,'settled' if n==7 else 'partial' if n else 'pending',row.choice,n])
        if n==0:continue
        # Each day's P&L uses that day's endpoint only, even during an open week.
        ix=pd.date_range(t,end)
        fractions={}
        for s in symbols:
            p=ds[s].open.reindex(ix)
            if not (p>0).all():raise ValueError('Missing or invalid contract opens')
            f=fs[s]
            if f.index.min()>t or f.index.max()<end:raise ValueError('Incomplete funding')
            if f.index.to_series().diff().max()>pd.Timedelta('8h'):raise ValueError('Funding gap')
            cf=(f.mark*f.rate).cumsum().reindex(ix,method='ffill')
            value=1-p/p.iloc[0]+(cf-cf.iloc[0])/p.iloc[0]-.002
            if n==7:value.iloc[-1]-=.002*p.iloc[-1]/p.iloc[0]
            fractions[s]=value.values
        r=fractions.get(row.choice,np.zeros(n+1))
        agents={'original':.15*r,'capped':row.capped*r,'basket':.15*np.mean(list(fractions.values()),axis=0)}
        for tag,frac in agents.items():
            base=levels[tag];values=base*(1+frac[1:])
            if not np.isfinite(values).all() or min(values)<=0:raise ValueError('Invalid equity or paper insolvency')
            for date,v,change in zip(ix[1:],values,np.diff(np.r_[base,values])):
                ledger.append([tag,t,date,v,change,change>=1000])
            levels[tag]=values[-1]
    return (pd.DataFrame(status,columns='entry status original_choice days_observed'.split()),
            pd.DataFrame(ledger,columns='model week day_end_utc equity daily_net target_met'.split()))
def run():
    now=pd.Timestamp(datetime.now(timezone.utc)).tz_localize(None)
    _,ds,fs=load()
    with sqlite3.connect((ROOT.parent/'paper.sqlite').as_uri()+'?mode=ro',uri=True) as db:
        rows=pd.read_sql_query('SELECT * FROM forecasts ORDER BY entry',db)
        settled=pd.read_sql_query('SELECT * FROM outcomes',db)
    state,days=score(rows,ds,fs,now)
    for t in settled.itertuples():
        for model,expected in [('original',t.realized),('capped',t.capped),('basket',t.basket)]:
            g=days[(days.week==pd.Timestamp(t.entry))&(days.model==model)]
            if len(g)!=7 or not np.isclose(g.daily_net.sum()/(g.equity.iloc[0]-g.daily_net.iloc[0]),expected):
                raise ValueError('Settlement mismatch. Verify the source history.')
    state.to_csv(ROOT/'forward_status.csv',index=False)
    days.to_csv(ROOT/'forward_days.csv',index=False)
    print(state.tail().to_string(index=False))
    print('Complete daily observations per policy:',len(days)//3)
    if (state.status=='missing forecast').any():print('Missing weeks excluded. Do not report continuous performance.')
    if len(days):print(days.groupby('model').daily_net.agg(['sum','mean','median','min','max']))
if __name__=='__main__':run()
