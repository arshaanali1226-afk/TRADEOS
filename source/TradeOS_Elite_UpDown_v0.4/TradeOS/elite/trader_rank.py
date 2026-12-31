"""Retrospective trader screening, never a copy-trading engine.
Run: python trader_rank.py
Net P&L is from recorded realized fills minus fees, excluding funding.
"""
from pathlib import Path
import math, json
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parent

def metrics(d):
    d=d.sort_values('exit_ms')
    r=d.net_before_funding/d.opening_notional
    day=pd.to_datetime(d.exit_ms,unit='ms',utc=True).dt.floor('D')
    daily=r.groupby(day).mean()
    curve=np.r_[0,r.cumsum()]
    win=d.net_before_funding.clip(lower=0).sum()
    loss=-d.net_before_funding.clip(upper=0).sum()
    gross_positive=float(r.clip(lower=0).sum())
    return {"n":len(d),"days":len(daily),"win_rate":float((r>0).mean()),
            "pnl_usd":float(d.net_before_funding.sum()),
            "mean_bps":float(r.mean()*10000),
            "median_bps":float(r.median()*10000),
            "daily_mean_bps":float(daily.mean()*10000),
            "positive_days":float((daily>0).mean()),
            "profit_factor":float(win/loss) if loss>0 else None,
            "largest_win_share":float(r.max()/gross_positive) if gross_positive>0 else None,
            "fixed_notional_peak_to_trough_bps":float(((np.maximum.accumulate(curve)-curve).max())*10000),
            "median_hold_min":float(d.hold_minutes.median())}

def split(d):
    d=d.sort_values(['entry_ms','entry_tid'])
    if len(d)<25:return None
    # boundary based on time, not outcomes; do not let ongoing train positions cross it.
    cut=int(d.iloc[int(len(d)*.6)].entry_ms)
    tr=d[d.exit_ms<cut]
    te=d[d.entry_ms>=cut]
    if len(tr)<15 or len(te)<10:return None
    return tr,te,cut,len(d)-len(tr)-len(te)

def rank_score(d):
    # Cluster by UTC exit day, then apply a deterministic day-block bootstrap.
    # This is a conservative historical screen, not a formally calibrated CI.
    day=pd.to_datetime(d.exit_ms,unit='ms',utc=True).dt.floor('D')
    daily=(d.net_before_funding/d.opening_notional).groupby(day).mean().to_numpy()
    rng=np.random.default_rng(421)
    boot=rng.choice(daily,size=(4000,len(daily)),replace=True).mean(axis=1)
    return float(np.quantile(boot,.10)*10000)

def run(d):
    d=d[(d.opening_notional>0)&(d.exit_ms>=d.entry_ms)].copy()
    records=[]; excluded=[]
    for wallet,g in d.groupby('wallet'):
        s=split(g)
        if s is None:excluded.append({"wallet":wallet,"n":len(g),"reason":"insufficient purged split"});continue
        tr,te,cut,purged=s
        a,b=metrics(tr),metrics(te)
        if a['days']<5 or b['days']<3:excluded.append({"wallet":wallet,"n":len(g),"reason":"insufficient distinct exit days"});continue
        records.append({"wallet":wallet,"cut_ms":cut,"purged":purged,"score_train_bps":rank_score(tr),"train":a,"test":b})
    records.sort(key=lambda x:x['score_train_bps'],reverse=True)
    positive=[x for x in records if x['score_train_bps']>0]
    def cohort(x):return {"wallets":len(x),"positive_test_wallets":sum(y['test']['mean_bps']>0 for y in x),"mean_wallet_test_bps":float(np.mean([y['test']['mean_bps'] for y in x])) if x else None,"mean_wallet_train_bps":float(np.mean([y['train']['mean_bps'] for y in x])) if x else None}
    pnl_rank=sorted(records,key=lambda x:x['train']['pnl_usd'],reverse=True)
    win_rank=sorted(records,key=lambda x:x['train']['win_rate'],reverse=True)
    k=min(3,len(records))
    return {"dataset_positions":len(d),"dataset_wallets":int(d.wallet.nunique()),"eligible":len(records),"excluded":excluded,"results":records,
            "comparisons":{"all":cohort(records),"score_top3":cohort(records[:k]),"pnl_top3":cohort(pnl_rank[:k]),"win_rate_top3":cohort(win_rank[:k]),"positive_score":cohort(positive)},
            "limitations":["Present-day selected wallets; survivorship and incomplete records.","Per-wallet splits, not a single global forward date.","Opening notional normalized realized returns, not return on capital; no funding, account equity or intraposition drawdown.","Bootstrap across exit days approximates uncertainty; dependence across days and assets can remain.","No followers, verified reputation, market regime data or execution slippage estimates in this dataset. Not an UpDown trading strategy."]}
if __name__=='__main__':
    d=pd.read_csv(ROOT/'episodes.csv')
    out=run(d)
    (ROOT/'trader_rank_results.json').write_text(json.dumps(out,indent=2,allow_nan=False))
    print(json.dumps(out['comparisons'],indent=2));print('Eligible',out['eligible'])
    for x in out['results']:
        print(x['wallet'][-6:],x['train']['n'],x['test']['n'],round(x['score_train_bps'],2),round(x['test']['mean_bps'],2),round(x['test']['pnl_usd'],2))
