from .agent import *
def universe():
    groups=[dataset(),dataset(True),read_new()]
    return {k:pd.concat([x[k] for x in groups],axis=1,join='inner') for k in groups[0]}
def main():
    x=universe()
    assert x['close'].shape[1]==57 and x['close'].columns.is_unique
    rows=[];trades=[];decisions=[]
    for delay in (0,1):
        logs,d=replay(x,'combined','2025','2026-12-29',delay)
        decisions.extend(d)
        for mode,log in logs.items():
            rows.append(dict(mode=mode,delay=delay,longs=sum(t['side']==1 for t in log),**stats(log)))
            trades.extend(log)
    pd.DataFrame(rows).to_csv(OUT/'combined.csv',index=False)
    pd.DataFrame(trades).to_csv(OUT/'combined_trades.csv',index=False)
    pd.DataFrame(decisions).to_csv(OUT/'combined_decisions.csv',index=False)
if __name__=='__main__':main()
