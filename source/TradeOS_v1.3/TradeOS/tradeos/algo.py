"""Closed-bar, long-only paper broker. No broker API or secret handling."""
from pathlib import Path
import hashlib,json
from .portfolio import generate,load
from .engine import validate

SYMBOLS=['BTCUSDT','ETHUSDT']
def fingerprint(frames,n):
    h=hashlib.sha256()
    for d in frames:
        h.update(d.iloc[:n].to_csv(index=False,float_format='%.12g').encode())
    return h.hexdigest()

def advance(root,frames,interval,mode='screened',start=None):
    if mode not in ('screened','demo'): raise ValueError('Paper only')
    step={'1d':86400000,'15m':900000}[interval]
    for d in frames:
        validate(d)
        if not (d.timestamp.diff().dropna()==step).all() or not (d.close_time==d.timestamp+step-1).all():
            raise ValueError('Bad bar sequence')
    if len(frames)!=2 or not frames[0].timestamp.equals(frames[1].timestamp): raise ValueError('Unaligned')
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    path=root/f'{mode}-{interval}.json'
    n=len(frames[0])
    if path.exists():
        a=json.loads(path.read_text())
        if a['mode']!=mode or a['interval']!=interval or not 80<=a['start']<=a['n']:
            raise ValueError('Account identity or anchor mismatch')
        if n<a['n'] or a['hash']!=fingerprint(frames,a['n']): raise ValueError('History changed')
        if start is not None and start!=a['start']: raise ValueError('Anchor changed')
        if n==a['n']: return a
    else:
        start=n if start is None else start
        if not 80<=start<=n: raise ValueError('Need 80 warm-up bars')
        a=dict(mode=mode,interval=interval,n=start,start=start,cash=10000.,qty=[0.,0.],
               peak=10000.,equity=10000.,drawdown=0.,halted=False,fills=[],curve=[],
               rule='EMA 8/40' if mode=='demo' else 'Cash • no approved rule')
    signals=generate(frames)['EMA 8/40']
    def target(i):
        if mode=='screened' or a['halted'] or (interval=='15m' and (int(frames[0].close_time.iat[i])+1)%86400000==0):
            return [False,False]
        return signals[i].tolist()
    q=a['qty']
    for i in range(a['n'],n):
        t=int(frames[0].timestamp.iat[i])
        op=[float(x.open.iat[i]) for x in frames]
        cl=[float(x.close.iat[i]) for x in frames]
        def nav(px): return a['cash']+sum(v*p for v,p in zip(q,px))
        def trade(j,size,px,reason):
            if abs(size)<1e-10: return
            price=px*(1.0005 if size>0 else .9995)
            fee=abs(size)*price*.0015
            a['cash']-=size*price+fee
            q[j]+=size
            a['fills'].append(dict(id=len(a['fills'])+1,symbol=SYMBOLS[j],
                signal_close=t-1,time=t if reason!='session' else t+step-1,
                side='BUY' if size>0 else 'SELL',quantity=abs(size),price=price,fee=fee,reason=reason))
        want=target(i-1)
        equity=nav(op)
        for j in range(2):
            if not want[j]: trade(j,-q[j],op[j],'halt' if a['halted'] else 'exit')
            elif q[j]*op[j]>equity*.1998: trade(j,equity*.199/op[j]-q[j],op[j],'trim')
        for j in range(2):
            if want[j] and not q[j]: trade(j,equity*.199/op[j],op[j],'entry')
        if a['cash']<0 or a['cash']<.6*nav(op)-1e-6: raise ValueError('Exposure limit')
        if interval=='15m' and (t+step)%86400000==0:
            for j in range(2): trade(j,-q[j],cl[j],'session')
        a['equity']=nav(cl)
        a['peak']=max(a['peak'],a['equity'])
        a['drawdown']=max(a['drawdown'],1-a['equity']/a['peak'])
        a['halted'] |= a['drawdown']>=.05
        a['curve'].append(round(a['equity'],4))
    a.update(n=n,hash=fingerprint(frames,n),last_close=int(frames[0].close_time.iat[-1]),
             next_target=target(n-1))
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(a,allow_nan=False))
    tmp.replace(path)
    return a

if __name__=='__main__':
    for interval in ('1d','15m'):
        frames,_=load('history',interval)
        for mode in ('screened','demo'):
            a=advance('reports/algo',frames,interval,mode,len(frames[0])*4//5)
            print(interval,mode,len(a['fills']),round(a['equity'],2),a['halted'])
