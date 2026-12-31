"""Causal four-hour strategy selector. No broker connection."""
from v3.study import np,pd,Path,dataset,read_new,stats
from collections import defaultdict,deque
OUT=Path('v32')
LEVELS={'fib382':.382,'fib618':.618,'fib786':.786,'plain330':.33,'plain550':.55,'plain720':.72}
def signals(x):
    c,h,l,v=[x[k] for k in ('close','high','low','volume')]
    atr=(np.maximum(h,c.shift())-np.minimum(l,c.shift())).rolling(14).mean()
    risk=(1.6*atr/c).clip(.012,.06)
    top=h.shift().rolling(55).max()
    bot=l.shift().rolling(55).min()
    up_age=h.shift().rolling(55).apply(np.argmax,raw=True)
    low_age=l.shift().rolling(55).apply(np.argmin,raw=True)
    momentum=c.diff(42)
    efficiency=momentum.abs()/c.diff().abs().rolling(42).sum()
    bull=(efficiency>.18)&(momentum>0)
    bear=(efficiency>.18)&(momentum<0)
    state=pd.DataFrame(np.where(bull,'up',np.where(bear,'down','range')),index=c.index,columns=c.columns)
    rel=v/v.shift().rolling(42).mean()
    liquid=(x['quote'].rolling(42).median()>300000)&(v>0)&risk.notna()
    quiet=(atr/c)<(atr/c).shift().rolling(120).median()*.8
    rules={}
    for side,trend in [(1,bull),(-1,bear)]:
        edge=top if side==1 else bot
        extreme=l if side==1 else h
        breakout=(c-edge)*side>0
        turn=(c-x['open'])*side>0
        impulse=(up_age-low_age)*side>0
        rules['breakout',side]=breakout&trend&(rel>1.3)
        rules['squeeze',side]=breakout&quiet.shift(fill_value=False).rolling(6).max().eq(1)&(rel>1.2)
        floor=bot if side==1 else top
        rules['reclaim',side]=(efficiency<.15)&((extreme-floor)*side<0)&((c-floor)*side>0)&turn
        for name,depth in LEVELS.items():
            level=edge-side*depth*(top-bot)
            rules[name,side]=trend&impulse&turn&((extreme-level)*side<=0)&((c-level)*side>0)&((c.shift()-level)*side>0)
    for (name,side),m in rules.items():
        hit=m&~m.shift(fill_value=False)&liquid
        for i,j in zip(*np.where(hit.values)):
            yield i,j,name,side,state.iat[i,j],risk.iat[i,j],rel.iat[i,j]
def fill(path,side,risk):
    p=path[0,0]
    stop=p*(1-side*risk)
    target=p*(1+side*2*risk)
    for j,(o,l,h,c) in enumerate(path):
        bad,good=(l,h) if side==1 else (h,l)
        if (o-stop)*side<=0:return j,o,'gap'
        if (o-target)*side>=0:return j,target,'target'
        if (bad-stop)*side<=0:return j,stop,'stop'
        if (good-target)*side>=0:return j,target,'target'
    return j,c,'expiry'
def returns(price,p,side,mult=1):
    # Synthetic unlevered short with 1 bp per 4h holding charge.
    ratio=price/p
    return side*(ratio-1)-mult*(.002*(1+ratio)+(.0001*np.arange(1,len(price)+1) if side==-1 else 0))
def replay(x,panel,start,end,delay=0,extra=False):
    names=x['close'].columns
    ts=pd.to_datetime(x['close'].index,unit='ms')
    bars=np.stack([x[k].values for k in ['open','low','high','close']],axis=2)
    a,b=ts.searchsorted([pd.Timestamp(start),pd.Timestamp(end)])
    events=defaultdict(list)
    for i,j,name,side,state,risk,vol in signals(x):
        events[i+1].append((j,name,side,state,risk,vol))
    history=defaultdict(deque)
    pending=defaultdict(list)
    modes=['agent','all','fib','plain','no_fib','long','short','protected','stress','fib_raw','plain_raw']
    if delay:modes=['agent','all','short'] if extra else ['agent']
    logs={k:[] for k in modes}
    threshold=.001
    decisions=[]
    for i in range(max(0,a-1080),b):
        for key,val in pending.pop(i,[]):
            history[key].append((i,val))
        options=[]
        for j,name,side,state,risk,vol in events[i]:
            key=(name,side,state)
            hist=history[key]
            while hist and hist[0][0]<i-1080:hist.popleft()
            score=sum(z[1] for z in hist)/(len(hist)+30)
            options.append((score,vol,j,name,side,state,risk,len(hist)))
            # Isolated shadow fills update evidence only after the exit bar closes.
            u=i+delay
            if u+18>b:continue
            path=bars[u:u+18,j]
            n,v,_=fill(path,side,risk)
            px=path[:n+1,3].copy()
            px[-1]=v
            pending[u+n+1].append((key,returns(px,path[0,0],side)[-1]))
        if i<a:continue
        for mode,log in logs.items():
            allowed=[o for o in options if
                (mode in ('all','fib_raw','plain_raw') or (o[0]>threshold and o[-1]>=20))
                and (mode not in ('fib','fib_raw') or o[3].startswith('fib'))
                and (mode not in ('plain','plain_raw') or o[3].startswith('plain'))
                and (mode!='no_fib' or not o[3].startswith('fib'))
                and (mode!='long' or o[4]==1) and (mode!='short' or o[4]==-1)]
            status='eligible'
            if log and log[-1]['last']>=i:status='holding'
            elif mode=='protected' and log and log[-1]['dd']>=.05:status='halt'
            elif i+delay+18>b:status='window end'
            elif not allowed:status='cash'
            if mode=='agent': decisions.append(dict(panel=panel,delay=delay,time=ts[i],signals=len(options),qualified=len(allowed),action=status))
            if status!='eligible':continue
            score,vol,j,name,side,state,risk,count=max(allowed,key=lambda o:o[1] if mode in ('all','fib_raw','plain_raw') else (o[0],o[1]))
            u=i+delay
            path=bars[u:u+18,j]
            p=path[0,0]
            n,v,why=fill(path,side,risk)
            px=path[:n+1,3].copy()
            px[-1]=v
            eq,peak,dd=(log[-1][k] for k in ['equity','peak','dd']) if log else (10000.,10000.,0.)
            weight=min(.15,.005/(risk+.004))
            nav=eq*(1+weight*returns(px,p,side,2 if mode=='stress' else 1))
            peaks=np.maximum.accumulate(np.r_[peak,nav])[1:]
            log.append(dict(panel=panel,mode=mode,delay=delay,decision=ts[i],time=ts[u],exit_bar=ts[u+n],last=u+n,
                asset=names[j],rule=name,side=side,state=state,score=score,samples=count,weight=weight,entry=p,
                stop=p*(1-side*risk),target=p*(1+side*2*risk),price=v,why=why,pnl=nav[-1]-eq,
                equity=nav[-1],peak=peaks[-1],dd=max(dd,(1-nav/peaks).max())))
            if mode=='agent':decisions[-1].update(action='long' if side==1 else 'short',asset=names[j],rule=name)
    return logs,decisions
def run():
    rows=[];ledger=[];decisions=[]
    core=dataset()
    for panel,x,a,b in [('early',core,'2023','2025'),('core',core,'2025','2026-12-29'),('reserve',dataset(True),'2025','2026-12-29'),('additional',read_new(),'2025','2026-12-29')]:
        for delay in (0,1):
            logs,d=replay(x,panel,a,b,delay)
            decisions.extend(d)
            for mode,log in logs.items():
                rows.append(dict(panel=panel,mode=mode,delay=delay,longs=sum(t['side']==1 for t in log),**stats(log)))
                ledger.extend(log)
    pd.DataFrame(rows).to_csv(OUT/'results.csv',index=False)
    pd.DataFrame(ledger).to_csv(OUT/'ledger.csv',index=False)
    pd.DataFrame(decisions).to_csv(OUT/'decisions.csv',index=False)
if __name__=='__main__':run()
