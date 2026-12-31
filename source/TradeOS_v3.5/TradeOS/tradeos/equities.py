"""Import a matched pair of daily Indian cash equity histories."""
import argparse
from pathlib import Path
import pandas as pd
import numpy as np
from .feeds import nse
from .portfolio import generate,simulate

def study(data):
    dates=[pd.to_datetime(d.timestamp,unit='ms',utc=True).dt.tz_convert('Asia/Kolkata').dt.date for d in data]
    if not dates[0].equals(dates[1]) or dates[0].duplicated().any() or len(dates[0])<250: raise ValueError('Require 250+ aligned unique sessions')
    op,cl=[np.column_stack([x[k] for x in data]) for k in ['open','close']]
    rows=[]
    for name,s in generate(data).items():
        r=simulate(op,cl,s,whole=True)
        rows.append(dict(rule=name,return_pct=r['change'],dd_pct=100*r['dd'],fills=len(r['fills'])))
    return pd.DataFrame(rows)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('keys',nargs=2)
    p.add_argument('start')
    p.add_argument('end')
    args=p.parse_args()
    if len(set(args.keys))!=2 or not all(k.startswith('NSE_EQ|') for k in args.keys): p.error('Two distinct NSE equity keys required')
    if pd.Timestamp(args.end).date()>=pd.Timestamp.now(tz='Asia/Kolkata').date(): p.error('End before today')
    data=[nse(k,args.start,args.end,'1d') for k in args.keys]
    out=study(data)
    Path('private').mkdir(exist_ok=True)
    out.to_csv('private/nse.csv',index=False)
