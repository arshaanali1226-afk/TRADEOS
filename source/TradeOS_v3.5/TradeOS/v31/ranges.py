"""Long spot range hypotheses. Offline only."""
from v3.study import old,stats,mark,dataset,read_new,factor,np,pd,Path
OUT=Path('v31')
def signals(x):
    c,h,l,v=[x[k] for k in ('close','high','low','volume')]
    eff=c.diff(72).abs()/c.diff().abs().rolling(72).sum()
    side=eff.lt(.18)&(v>0)
    lower=l.shift().rolling(48).min()
    upper=h.shift().rolling(48).max()
    mid=(upper+lower)/2
    loc=(c-lower)/(upper-lower)
    avg=c.rolling(20).mean()
    band=avg-2*c.rolling(20).std()
    delta=c.diff()
    rsi=100*delta.clip(lower=0).rolling(14).sum()/delta.abs().rolling(14).sum()
    vw=x['quote'].rolling(24).sum()/v.rolling(24).sum()
    flow=x['buy']/v
    atr=pd.DataFrame(np.maximum(h,c.shift())-np.minimum(l,c.shift())).rolling(14).mean()
    stop=(1.6*atr/c).clip(.01,.05)
    rules={
      'range_bounce':((loc.shift()<.2)&(loc>=.2),mid),
      'false_break':((l<lower)&(c>lower)&(c>x['open']),mid),
      'bollinger':((c.shift()<band.shift())&(c>=band),avg),
      'rsi':((rsi.shift()<30)&(rsi>=30),avg),
      'vwap':((c.shift()<vw.shift()-1.5*atr.shift())&(delta>0),vw),
      'buy_reversal':((loc<.3)&(flow>.55)&(flow.shift()<=.5)&(delta>0),mid),
      'upper_half':((loc.shift()<.2)&(loc>=.2),lower+.8*(upper-lower))}
    out={}
    for name,(event,target) in rules.items():
        room=target/c-1
        ok=side&event&(room>=.008)&(room>=stop*.75)
        out[name]=(ok.values,target.values)
    # Exploratory second pass: stable channel, repeated support and resistance.
    width=upper-lower
    flat=(mid-mid.shift(12)).abs()<=.15*width
    tested=(loc.shift().rolling(36).min()<.2)& (loc.shift().rolling(36).max()>.8)
    stable=flat&tested&(eff<.10)
    for k in ["false_break","range_bounce","rsi"]:
        m,t=out[k]
        out["flat_"+k]=(m&stable.values,t)
    return out,stop.values,eff.values
def paths(x,grid,ts,step,period,a,b,panel):
    masks,stops,eff=signals(x)
    names=x['close'].columns
    start,end=ts.searchsorted([pd.Timestamp(a),pd.Timestamp(b)])
    for name,(mask,targets) in masks.items():
        for delay in (0,1):
            for t in np.flatnonzero(mask.any(axis=1)):
                i=(t+1+delay)*step
                if i<start or i+48*step>end: continue
                for k in np.flatnonzero(mask[t]):
                    bars=grid[i:i+48*step,k]
                    if not np.isfinite(bars).all():continue
                    p=bars[0,0]
                    target=targets[t,k]
                    if target<=p:continue
                    stop=p*(1-stops[t,k])
                    for j,(o,l,h,c) in enumerate(bars):
                        if o<=stop: price,why=o,'gap'
                        elif o>=target: price,why=target,'target'
                        elif l<=stop: price,why=stop,'stop'
                        elif h>=target: price,why=target,'target'
                        elif j==len(bars)-1: price,why=c,'expiry'
                        else: continue
                        break
                    path=bars[:j+1,3]/p
                    path[-1]=price/p
                    yield dict(panel=panel,period=period,rule=name,delay=delay,asset=names[k],
                        decision=ts[(t+1)*step],time=ts[i],exit_bar=ts[i+j],entry=p,price=price,
                        target=target,stop=stop,efficiency=eff[t,k],reason=why),path
def run_panel(x,grid,ts,step,period,a,b,panel):
    books={}
    for row,path in paths(x,grid,ts,step,period,a,b,panel):
        for case in (['late'] if row['delay'] else ['base','stress','zero','protected']):
            key=(row['rule'],case,row['asset'])
            log=books.setdefault(key,[])
            if log and (row['time']<=log[-1]['exit_bar'] or (case=='protected' and log[-1]['dd']>=.05)):continue
            prev,peak,dd=(log[-1][k] for k in ['equity','peak','dd']) if log else (10000.,10000.,0.)
            eq,peak,dd=mark(prev,peak,dd,path*factor(case if case in ('stress','zero') else 'base'))
            log.append(dict(**row,case=case,equity=eq,peak=peak,dd=dd,pnl=eq-prev))
    for rule in ['range_bounce','false_break','bollinger','rsi','vwap','buy_reversal','upper_half','flat_false_break','flat_range_bounce','flat_rsi']:
        for case in ['base','stress','late','zero','protected']:
            for asset in x['close'].columns:
                log=books.get((rule,case,asset),[])
                results.append(dict(panel=panel,period=period,asset=asset,rule=rule,case=case,**stats(log)))
                trades.extend(log)
results=[];trades=[]
def run():
    results.clear();trades.clear()
    d=old.load('1h').asfreq('1h')
    q=old.load('15min').asfreq('15min')
    assert d.index[0]==q.index[0] and len(q)==4*len(d)
    x={k:d[k].to_frame('BTC') for k in 'open low high close quote volume buy'.split()}
    for p,a,b in [('development','2018','2023'),('validation','2023','2025'),('test','2025','2026-06-15')]:
        run_panel(x,q[['open','low','high','close']].values[:,None,:],q.index,4,p,a,b,'hourly')
    for panel,x in [('core',dataset()),('reserve',dataset(True)),('additional',read_new())]:
        ts=pd.to_datetime(x['close'].index,unit='ms')
        grid=np.stack([x[k].values for k in ['open','low','high','close']],axis=2)
        for period,a,b in [('prior','2024','2025'),('later','2025','2026-12-29')]:
            run_panel(x,grid,ts,1,period,a,b,panel)
    pd.DataFrame(results).to_csv(OUT/'results.csv',index=False)
    pd.DataFrame(trades).to_csv(OUT/'ledger.csv',index=False)
if __name__=='__main__':run()
