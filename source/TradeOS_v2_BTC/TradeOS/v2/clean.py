import pandas as pd, numpy as np, zipfile,sys
from pathlib import Path
out=Path('v2')
def clean(path):
    z=zipfile.ZipFile(path)
    audit=[]
    for tf in ['15min','1h','4h','1d']:
        step=pd.Timedelta(tf)
        name=next(n for n in z.namelist() if '_'+tf.replace('min','m')+'_' in n)
        d=pd.read_csv(z.open(name))
        d.columns='time open high low close volume end quote trades buy buyquote ignore'.split()
        n=len(d)
        for k in ['time','end']:
            d[k]=pd.to_datetime(d[k].str.strip().str.replace(' UTC',''),errors='coerce')
        bad=d.time.isna()|((d.end-d.time)!=step-pd.Timedelta('1ms'))|(d.time.dt.floor(tf)!=d.time)
        a=d.drop(columns=['time','end'])
        bad |= ~np.isfinite(a).all(axis=1)|(a<0).any(axis=1)|(d.low<=0)|(d.low>d[['open','close']].min(axis=1))|(d.high<d[['open','close']].max(axis=1))|(d.buy>d.volume)|(d.buyquote>d.quote)
        dup=d.time.duplicated(False)&~bad
        d[bad|dup].to_csv(out/(tf+'_excluded.csv'),index=False)
        d=d[~bad&~dup].set_index('time').sort_index()
        gaps=pd.date_range(d.index.min(),d.index.max(),freq=tf).difference(d.index)
        print(tf,n,bad.sum(),dup.sum(),len(gaps),gaps[-4:],d.index[-1])
        pd.Series(gaps,name='missing').to_csv(out/(tf+'_gaps.csv'),index=False)
        audit.append(dict(tf=tf,raw=n,invalid=bad.sum(),duplicate_rows=dup.sum(),missing=len(gaps),kept=len(d),last=d.index[-1]))
        d.to_pickle(out/(tf+'.pkl'))
    pd.DataFrame(audit).to_csv(out/'audit.csv',index=False)
if __name__=='__main__':clean(sys.argv[1])
