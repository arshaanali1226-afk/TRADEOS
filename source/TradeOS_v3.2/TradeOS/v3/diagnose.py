from .study import *
def run():
    q=old.load('15min').asfreq('15min')
    b=q[['open','low','high','close']].values
    d=pd.read_csv(OUT/'btc_trades.csv',parse_dates=['signal','time','exit_bar'])
    s=pd.read_csv('v21/signals.csv',parse_dates=['time'])
    rows=[]; checks=[]
    for period in ['validation','test']:
        g=s[(s.asset=='BTC15')&(s.period==period)&(s.flow>0)]
        a=d[(d.period==period)&(d['mode']=='protected')&(d.delay_min==0)]
        match=a.merge(g,left_on='signal',right_on='time',validate='1:1',suffixes=('','_s'))
        for r in match.itertuples():
            path=b[r.first:r.first+192]
            p=r.entry
            size=.15*(r.equity-r.pnl)
            j,v,why=exit_at(path,p,r.stop*1.5,r.target)
            rows.append(dict(period=period,time=r.time,reason=r.reason,state=r.state,pnl=r.pnl,
                wide_reason=why,wide_pnl=size*(v/p*factor('base')-1),
                hold_pnl=size*(path[-1,3]/p*factor('base')-1),mfe_pct=r.mfe_pct,mae_pct=r.mae_pct,
                entry_touch=r.entry_remaining,cost_touch=r.breakeven_remaining,target_touch=r.target_remaining))
        for label,h in [('all',g),('trend',g[g.state=='trend']),('range',g[g.state=='range']),('buffer',g[g.flow>.004])]:
            log=replay_btc(h,q,0,'research')
            checks.append(dict(period=period,filter=label,**stats(log)))
    pd.DataFrame(rows).to_csv(OUT/'matched.csv',index=False)
    pd.DataFrame(checks).to_csv(OUT/'filters.csv',index=False)
if __name__=='__main__':run()
