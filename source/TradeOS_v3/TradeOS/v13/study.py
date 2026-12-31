"""Fixed-rule retrospective evaluation; no tuning on any panel."""
from dataclasses import replace
from pathlib import Path
import json
import pandas as pd
from v11.data import dataset
from v11.swing import replay as old_replay,combine,trailing
from v11.candidates import candidates
from v12.batch import read_new,signals,Rule,replay as high_replay
from .strategies import Config
from .broker import Risk
from .replay import replay
OUT=Path(__file__).resolve().parent/'results'
PANELS=[('development','2022-04-01','2025-01-01'),('later_core','2025-01-01','2026-12-29'),('seen_reserve','2024-01-01','2026-12-29'),('newer_reserve','2024-01-01','2026-12-29')]
def main():
    OUT.mkdir(exist_ok=True)
    rows=[]; trades=[]; curves=[]
    base=Risk(); cfg=Config()
    (OUT/'protocol.json').write_text(json.dumps(dict(config=cfg.__dict__,risk=base.__dict__,panels=PANELS,notes='Fixed tutorial defaults; no selection or tuning. Historical already-seen datasets, retrospective only.'),indent=2))
    for panel,start,end in PANELS:
        x=dataset(panel=='seen_reserve') if panel!='newer_reserve' else read_new()
        rules=candidates()['mixed']; m=combine(x,trailing(x),rules); hm=signals(x)['breakout120']
        for cost in (1,2):
            r=replace(base,fee=base.fee*cost,slippage=base.slippage*cost)
            for strategy in ('sma','breakout'):
                key=f'{panel}_{strategy}_{cost}'
                stat,l,curve=replay(x,strategy,start,end,OUT/(key+'.sqlite'),cfg,r)
                rows.append(dict(panel=panel,start=start,end=end,assets=len(x['close'].columns),strategy=strategy,cost=cost,capital=base.capital,**stat))
                trades.extend(dict(panel=panel,strategy=strategy,cost=cost,**o) for o in l)
                curves.extend(dict(panel=panel,strategy=strategy,cost=cost,bar=i,equity=v) for i,v in enumerate(curve))
            s,l,c=high_replay(x,hm,Rule('breakout120',.02,5),start,end,mult=cost)
            rows.append(dict(panel=panel,start=start,end=end,assets=len(x['close'].columns),strategy='v12_high_payoff',cost=cost,capital=107,**{k:s[k] for k in ('trades','wins','win_rate','pf','return_pct','dd','fees','halted','below_sell')},expectancy=s['net']/s['trades'] if s['trades'] else None))
            s,l,c,w=old_replay(x,rules,m,start,end,mult=cost)
            rows.append(dict(panel=panel,start=start,end=end,assets=len(x['close'].columns),strategy='v11_mixed_native',cost=cost,capital=10000,trades=s['n'],wins=sum(o['pnl']>0 for o in l),win_rate=s['win'],pf=s['pf'],return_pct=s['pnl']/100,dd=s['dd'],fees=s['fees'],halted=s['halt'],expectancy=s['mean']))
            pd.DataFrame(rows).to_csv(OUT/'comparison.csv',index=False)
            print(panel,cost,[(v['strategy'],round(v['return_pct'],2),v['trades']) for v in rows[-4:]],flush=True)
    pd.DataFrame(trades).to_csv(OUT/'trades.csv',index=False)
    pd.DataFrame(curves).to_parquet(OUT/'equity.parquet',index=False)
if __name__=='__main__': main()
