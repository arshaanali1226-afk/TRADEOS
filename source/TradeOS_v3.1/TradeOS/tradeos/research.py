import argparse, json
from pathlib import Path
import pandas as pd
from .engine import Config, simulate, strategies, validate
def run(path,asof,config):
    d=pd.read_csv(path)
    if 'close_time' not in d: raise ValueError("CSV requires completed candle close_time in Unix milliseconds")
    cutoff=pd.Timestamp(asof)
    if cutoff.tz is None: raise ValueError("asof requires timezone")
    d=d[d.close_time<cutoff.timestamp()*1000].reset_index(drop=True)
    validate(d)
    if len(d)<250: raise ValueError("Need at least 250 closed candles")
    n=len(d); a=int(.5*n); b=int(.75*n)
    signals=strategies(d)
    rows=[]
    for name,s in signals.items():
        for label,lo,hi in [('research',0,a),('validation',a,b),('holdout',b,n)]:
            intraday=Path(path).stem.endswith('_15m')
            r=simulate(d,s,config,lo,hi,session_flat=intraday)
            rows.append(dict(dataset=Path(path).stem,style='UTC session flat' if intraday else 'swing research',strategy=name,split=label,bars=hi-lo,start_utc=str(pd.to_datetime(d.timestamp[lo],unit='ms',utc=True)),end_utc=str(pd.to_datetime(d.timestamp[hi-1],unit='ms',utc=True)),return_pct=round(r['return_pct'],4),max_drawdown_pct=round(r['max_drawdown_pct'],4),trades=len(r['trades']),halted=r['halted'],end_equity=round(r['end_equity'],2)))
    return rows
def main():
    p=argparse.ArgumentParser()
    p.add_argument('paths',nargs='+'); p.add_argument('--asof',required=True); p.add_argument('--output',default='reports/research.csv')
    a=p.parse_args(); cfg=Config()
    rows=[r for path in a.paths for r in run(path,a.asof,cfg)]
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);pd.DataFrame(rows).to_csv(out,index=False)
    print(f'{len(rows)} evaluations saved to {out}')
if __name__=='__main__': main()
