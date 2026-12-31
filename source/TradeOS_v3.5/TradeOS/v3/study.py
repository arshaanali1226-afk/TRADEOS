"""TradeOS v3 retrospective diagnostics. No order routing."""
from pathlib import Path
import numpy as np
import pandas as pd
from v21.study import exit_at,factor,old
from v11.data import dataset
from v12.batch import read_new
OUT=Path('v3')
def stats(log):
    p=np.array([r['pnl'] for r in log])
    return dict(n=len(p),wins=int((p>0).sum()),win_pct=100*(p>0).mean() if len(p) else None,
        pf=-p[p>0].sum()/p[p<0].sum() if (p<0).any() else None,
        ret_pct=p.sum()/100,dd_pct=max([r['dd'] for r in log],default=0)*100,
        net_ex_top3=p.sum()-sum(sorted(p[p>0])[-3:]))
def mark(eq,peak,dd,path):
    nav=eq*(1+.15*(path-1))
    peaks=np.maximum.accumulate(np.r_[peak,nav])[1:]
    return nav[-1],peaks[-1],max(dd,(1-nav/peaks).max())
def replay_btc(g,q,delay,mode):
    bars=q[['open','low','high','close']].values
    log=[]
    eq=peak=10000.
    last=-1
    dd=0
    f=factor('base')
    for r in g.itertuples():
        i=r.first+delay
        if i<=last or i+192>len(q): continue
        b=bars[i:i+192]
        assert np.isfinite(b).all()
        p=b[0,0]
        stop=r.stop*(1.5 if mode=='wide' else 1)
        j,v,reason=exit_at(b,p,stop,r.target)
        if mode=='hold': j,v,reason=191,b[-1,-1],'hold'
        last=i+j
        path=b[:j+1,3]/p
        path[-1]=v/p
        prev=eq
        eq,peak,dd=mark(eq,peak,dd,path*f)
        # Only complete bars before exit plus actual fill, avoiding unknown exit-bar order.
        high=max([p,v,*b[:j,2]])
        low=min([p,v,*b[:j,1]])
        row=dict(signal=r.time,time=q.index[i],exit_bar=q.index[last],state=r.state,
            reason=reason,entry=p,price=v,mfe_pct=100*(high/p-1),mae_pct=100*(low/p-1),
            minutes_to_exit_bar=15*j,dd=dd,equity=eq,pnl=eq-prev,delay_min=15*delay,mode=mode)
        if reason=='stop':
            for label,after in [('remaining',b[j+1:]),('24h',bars[last+1:last+97])]:
                mx=max(after[:,2],default=0)
                row['entry_'+label]=mx>=p
                row['breakeven_'+label]=mx*f>=p
                row['target_'+label]=mx>=p*(1+r.target)
            row['deadline_net_pct']=100*(b[-1,3]/p*f-1)
        log.append(row)
        if mode=='protected' and dd>=.05: break
    return log
def btc():
    q=old.load('15min').asfreq('15min')
    s=pd.read_csv('v21/signals.csv',parse_dates=['time'])
    rows=[]; logs=[]
    for period in ['validation','test']:
        g=s[(s.asset=='BTC15')&(s.period==period)&(s.flow>0)]
        for mode in ['protected','research','wide','hold']:
            for delay in ([0,1,4,16] if mode in ['protected','research'] else [0]):
                log=replay_btc(g,q,delay,mode)
                rows.append(dict(period=period,mode=mode,delay_min=15*delay,**stats(log)))
                logs.extend(dict(period=period,**r) for r in log)
    pd.DataFrame(rows).to_csv(OUT/'btc.csv',index=False)
    pd.DataFrame(logs).to_csv(OUT/'btc_trades.csv',index=False)
def masks(x):
    c=x['close']; v=x['volume']; h=x['high']
    r=c.pct_change(6)
    trend=c>c.rolling(120).mean()
    rel=v/v.shift().rolling(42).mean()
    flow=x['buy']/v
    liquid=x['quote'].rolling(42).median()>300000
    fresh_high=c>h.shift().rolling(42).max()
    raw={'strength':trend&(c.pct_change(42)>.08)&(r>0)&(r<.04),
         'pullback':trend&(r.shift()<-.04)&(c>c.shift())&(flow>.5),
         'breakout':fresh_high&(rel>1.5)&trend,
         'reversal':(r.shift()<-.08)&(c>c.shift())&(rel>1.5),
         'pressure':(flow>.57)&(rel>2)&trend&(r>0)}
    score=(c.pct_change(42)/c.pct_change().rolling(42).std()).fillna(0)
    return {k:(m&~m.shift(fill_value=False)&liquid).values for k,m in raw.items()},score.values
def scan(x,panel,period,start,end):
    ts=pd.to_datetime(x['close'].index,unit='ms')
    names=x['close'].columns
    bars=np.stack([x[k].values for k in ['open','low','high','close']],axis=2)
    a,b=ts.searchsorted([pd.Timestamp(start),pd.Timestamp(end)])
    masks_by_rule,score=masks(x)
    for rule,mask in masks_by_rule.items():
        for case in ['base','double','delay']:
            f=factor('stress' if case=='double' else 'base')
            eq=peak=10000.
            last=-1
            dd=0
            log=[]
            for t in np.flatnonzero(mask.any(axis=1)):
                i=t+1+int(case=='delay')
                if i<a or i+42>b or i<=last: continue
                choices=np.flatnonzero(mask[t])
                k=choices[np.argmax(score[t,choices])]
                path=bars[i:i+42,k]
                p=path[0,0]
                j,v,why=exit_at(path,p,.03,.075)
                last=i+j
                curve=path[:j+1,3]/p
                curve[-1]=v/p
                prev=eq
                eq,peak,dd=mark(eq,peak,dd,curve*f)
                log.append(dict(asset=names[k],signal_bar=ts[t],time=ts[i],exit_bar=ts[last],
                    entry=p,price=v,reason=why,pnl=eq-prev,dd=dd,equity=eq))
            yield dict(panel=panel,period=period,rule=rule,case=case,assets=len(names)),log
def discovery():
    rows=[]; trades=[]
    def add(x,panel,period,a,b):
        for key,log in scan(x,panel,period,a,b):
            rows.append(dict(**key,**stats(log)))
            trades.extend(dict(**key,**r) for r in log)
    core=dataset()
    add(core,'core','development','2022-04-01','2025-01-01')
    dev=pd.DataFrame(rows)
    eligible=dev.groupby('rule').filter(lambda g:g.n.min()>=50)
    pick=eligible.groupby('rule').ret_pct.min().idxmax() if len(eligible) else 'none'
    (OUT/'frozen.txt').write_text(pick+'\n')
    for panel,x in [('core',core),('reserve',dataset(True)),('additional',read_new())]:
        add(x,panel,'later','2025-01-01','2026-12-29')
    pd.DataFrame(rows).to_csv(OUT/'scan.csv',index=False)
    pd.DataFrame(trades).to_csv(OUT/'scan_trades.csv',index=False)
if __name__=='__main__':
    btc()
    discovery()
