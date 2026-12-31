from .universe import *
def run():
    x=universe()
    log=pd.read_csv(OUT/'combined_trades.csv')
    rows=[]
    for mode in ['agent','short','all']:
        d=log[(log['mode']==mode)&(log.delay==0)]
        for cost in [1,2]:
            eq=10000.
            for r in d.itertuples():
                ratio=r.price/r.entry
                n=1+(pd.Timestamp(r.exit_bar)-pd.Timestamp(r.time))/pd.Timedelta('4h')
                eq*=1+r.weight*(r.side*(ratio-1)-cost*(.002*(1+ratio)+(.0001*n if r.side==-1 else 0)))
            if cost==1:assert np.isclose(eq,d.equity.iloc[-1])
            rows.append(dict(mode=mode,case='normal' if cost==1 else 'double',n=len(d),return_pct=eq/100-100))
    delayed,_=replay(x,'combined','2025','2026-12-29',1,extra=True)
    for mode,d in delayed.items():
        rows.append(dict(mode=mode,case='late',n=len(d),return_pct=stats(d)['ret_pct']))
    pd.DataFrame(rows).to_csv(OUT/'robust.csv',index=False)
    pd.DataFrame([r for d in delayed.values() for r in d]).to_csv(OUT/'delayed.csv',index=False)
if __name__=='__main__':run()
