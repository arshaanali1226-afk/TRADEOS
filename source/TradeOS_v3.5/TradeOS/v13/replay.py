"""Four-hour paper replay of completed daily signals. SQLite checkpoint per bar."""
from dataclasses import asdict
import json,hashlib
import numpy as np
from v11.data import STEP,ms
from .strategies import Config,DAY,events
from .broker import Risk,PaperBroker

def replay(x, strategy, start,end,path, cfg=Config(),risk=Risk(), paper=False):
    if strategy not in ('sma','breakout'): raise ValueError(strategy)
    signals,exits=events(x,cfg)
    t=x['close'].index.to_numpy(); names=list(x['close'].columns); ix={a:j for j,a in enumerate(names)}
    op,hi,lo,cl=[x[k].to_numpy() for k in ('open','high','low','close')]
    a,b=np.searchsorted(t,[ms(start),ms(end)])
    if not a<b or t[a]!=ms(start) or t[b-1]+STEP!=ms(end): raise ValueError('coverage')
    digest=hashlib.sha256()
    for arr in [t,op,hi,lo,cl,x['volume'].to_numpy()]: digest.update(np.ascontiguousarray(arr).tobytes())
    broker=PaperBroker(path,risk, json.dumps([strategy,start,end,asdict(cfg),names,paper,digest.hexdigest()],sort_keys=True))
    db=broker.db
    try:
        for i in range(a,b):
            at=int(t[i])
            with db:
                db.execute('BEGIN IMMEDIATE')
                acc=broker.account()
                if at<=acc['cursor']: continue
                if acc['cursor']!=-1 and at!=acc['cursor']+STEP: raise ValueError('checkpoint gap')
                # Opening exits first; pending orders cannot fill before signal or after expiry.
                for o in broker.active():
                    j=ix[o['asset']]; k=o['key']; p=op[i,j]
                    if o['status']=='pending':
                        if acc['halted'] or at>=o['expires']: broker.cancel(k,'halt' if acc['halted'] else 'expired')
                        continue
                    why=None
                    if acc['halted']: why='halt'
                    elif p<=o['stop']: why='gap_stop'
                    elif o['target'] is not None and p>=o['target']: p=o['target']; why='target'
                    elif at-o['entry_at']>=o['hold']: why='time'
                    elif strategy=='sma' and o['asset'] in exits.get(at,set()): why='bearish_cross'
                    if why: broker.close(k,at,p,why)
                filled_late=set()
                if not acc['halted'] and (paper or i<b-1):
                    for asset,limit,origin in signals[strategy].get(at,[]):
                        if origin<ms(start): continue
                        broker.submit(f'{strategy}:{asset}:{origin}',asset,at,limit,at+(cfg.expiry_days*DAY if limit is not None else STEP),cfg.stop,cfg.target,cfg.max_hold_days*DAY)
                    # Marketable orders first; then conditional intrabar touches.
                    # Deterministic order, no ranking by future returns.
                    pending=[o for o in broker.active() if o['status']=='pending']
                    pending.sort(key=lambda o:(o['limit_px'] is not None and op[i,ix[o['asset']]]>o['limit_px'],o['created'],o['key']))
                    for o in pending:
                        j=ix[o['asset']]; lim=o['limit_px']; opening=op[i,j]
                        if lim is not None and opening>lim and lo[i,j]>lim: continue
                        late=lim is not None and opening>lim
                        price=lim if late else opening
                        held=[p for p in broker.active() if p['status']=='filled']
                        gross=sum(p['qty']*op[i,ix[p['asset']]] for p in held)
                        nav=broker.account()['cash']+gross
                        if broker.fill(o['key'],at,float(price),nav,gross) and late: filled_late.add(o['key'])
                # Unknown intrabar order: adverse barrier first; no favorable same-bar target after limit touch.
                for o in broker.active():
                    if o['status']!='filled': continue
                    j=ix[o['asset']]
                    if lo[i,j]<=o['stop']: broker.close(o['key'],at,o['stop'],'stop')
                    elif o['target'] is not None and hi[i,j]>=o['target'] and o['key'] not in filled_late:
                        broker.close(o['key'],at,o['target'],'target')
                if i==b-1 and not paper:
                    for o in broker.active():
                        if o['status']=='pending': broker.cancel(o['key'],'terminal')
                        else: broker.close(o['key'],at,cl[i,ix[o['asset']]],'terminal')
                held=[o for o in broker.active() if o['status']=='filled']
                cash=broker.account()['cash']
                nav=cash+sum(o['qty']*cl[i,ix[o['asset']]] for o in held)
                if cash< -1e-8 or len(held)>risk.max_positions: raise AssertionError('account constraints')
                broker.mark(at,nav)
        trades=[dict(o) for o in db.execute("SELECT * FROM orders WHERE status='closed' ORDER BY exit_at,key")]
        curve=np.array([o[0] for o in db.execute('SELECT nav FROM equity ORDER BY at')])
        p=np.array([o['pnl'] for o in trades]); w=p[p>0]; l=-p[p<0]
        if not paper and abs(risk.capital+p.sum()-curve[-1])>1e-7: raise AssertionError('ledger mismatch')
        stats=dict(trades=len(p),wins=len(w),win_rate=len(w)/len(p) if len(p) else None,
                   pf=float(w.sum()/l.sum()) if len(l) else None,return_pct=100*(curve[-1]/risk.capital-1),
                   dd=float(np.max(1-curve/np.maximum.accumulate(np.r_[risk.capital,curve])[1:])),
                   fees=sum(o['fees'] for o in trades),halted=bool(broker.account()['halted']),
                   submitted=db.execute('SELECT count(*) FROM orders').fetchone()[0],
                   cancelled=db.execute("SELECT count(*) FROM orders WHERE status='cancelled'").fetchone()[0],
                   below_min_exits=sum(o['exit']*o['qty']<risk.min_notional for o in trades),
                   expectancy=float(p.mean()) if len(p) else None)
        return stats,trades,curve
    finally: broker.shutdown()
