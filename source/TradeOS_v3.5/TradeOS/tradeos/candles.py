"""Import and verify the closed 365-day spot snapshot. All timestamps UTC milliseconds."""
from pathlib import Path
import json
import pandas as pd
import numpy as np
import duckdb
from .engine import validate

ROOT=Path('candles')
COINS=['BTCUSDT','ETHUSDT']
START=1766966400000
END=1798502400000
STEP=300000
DAY=86400000
COLS='timestamp open high low close volume close_time'.split()
AGG=dict(timestamp='first',open='first',high='max',low='min',close='last',volume='sum',close_time='last')
SIZES={'5m':1,'1h':12,'1d':288,'3d':864,'7d':2016,'15d':4320}

def check(x,start,end,step):
    validate(x)
    if not np.array_equal(x.timestamp,np.arange(start,end,step)) or not (x.close_time==x.timestamp+step-1).all():
        raise ValueError('Gap, duplicate or unexpected candle time')
def group(d,size):
    n=len(d)//size*size
    return d.iloc[:n].groupby(np.arange(n)//size).agg(AGG).reset_index(drop=True)
def align(base,higher):
    return pd.merge_asof(base[['close_time']],higher[['close_time','close']],on='close_time',direction='backward').close
def read(symbol,timeframe):
    return pd.read_csv(ROOT/'csv'/f'{symbol}_{timeframe}.csv')
def build(parts=None):
    (ROOT/'csv').mkdir(exist_ok=True)
    stats=[]
    for symbol in COINS:
        if parts:
            raw=pd.concat([pd.read_csv(Path(parts)/f'{symbol}{i}.csv',names=COLS) for i in range(0,105120,1000)],ignore_index=True)
        else: raw=read(symbol,'5m')[COLS]
        check(raw,START,END,STEP)
        frames={tf:group(raw.iloc[len(raw)%size:],size) if size>1 else raw for tf,size in SIZES.items()}
        ref=pd.read_csv(ROOT/'source'/f'{symbol}_daily.csv')
        check(ref,START-28*DAY,END,DAY)
        for col in COLS:
            np.testing.assert_allclose(frames['1d'][col],ref[col].tail(365),atol=1e-7,rtol=0,err_msg=symbol+col)
        months=ref[ref.timestamp<1796083200000]
        frames['1M']=months.groupby(pd.to_datetime(months.timestamp,unit='ms').dt.to_period('M')).agg(AGG).reset_index(drop=True)
        assert len(frames['1M'])==12
        for tf,d in frames.items():
            validate(d)
            if tf in SIZES: check(d,END-len(d)*SIZES[tf]*STEP,END,SIZES[tf]*STEP)
            d=d.copy()
            d['utc_open']=pd.to_datetime(d.timestamp,unit='ms',utc=True).dt.strftime('%Y-%m-%dT%H:%M:%SZ')
            d.to_csv(ROOT/'csv'/f'{symbol}_{tf}.csv',index=False,float_format='%.8f')
            stats.append(dict(symbol=symbol,interval=tf,bars=len(d),first=d.utc_open.iloc[0],last_close=str(pd.Timestamp(d.close_time.iloc[-1],unit='ms',tz='UTC'))))
    pd.DataFrame(stats).to_csv(ROOT/'inventory.csv',index=False)
    print(pd.DataFrame(stats).to_string(index=False))
def warehouse():
    Path('state').mkdir(exist_ok=True)
    with duckdb.connect('state/year.duckdb') as db:
        db.execute('BEGIN')
        for s in COINS:
            for tf in list(SIZES)+['1M']:
                d=read(s,tf)
                name=s+'_'+('month' if tf=='1M' else tf)
                db.execute(f'CREATE OR REPLACE TABLE {name} AS SELECT * FROM d')
                assert db.execute(f'SELECT count(*) FROM {name}').fetchone()[0]==len(d)
        db.execute('COMMIT')
if __name__=='__main__':
    import sys
    build(sys.argv[1] if len(sys.argv)>1 else None)
    warehouse()
