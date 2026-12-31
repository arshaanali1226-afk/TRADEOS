"""Reconstruct only fully observed flat-to-flat perp episodes. No gap stitching."""
import json,csv, pathlib,collections,datetime,decimal
D=decimal.Decimal
ROOT=pathlib.Path(__file__).parent
DATA=ROOT/'data'
def reconstruct(wallet, rows, segment):
    episodes=[]; audit=collections.Counter(); states={}
    for f in sorted({(x['coin'],str(x['tid'])):x for x in (rows[::-1] if segment=='recent' else rows)}.values(),key=lambda x:x['time']):
        coin=f['coin']
        if coin.startswith('@') or f['dir'] not in ('Open Long','Open Short','Close Long','Close Short','Long > Short','Short > Long') or f.get('feeToken')!='USDC':
            audit['unsupported_fill']+=1;states.pop(coin,None);continue
        start=D(f['startPosition']);sz=D(f['sz']);end=start+(sz if f['side']=='B' else -sz)
        st=states.get(coin)
        if st and (st['position']!=start or start*end<0):
            audit['discard_discontinuity_or_flip']+=1;states.pop(coin,None);st=None
        if start==0:
            st={'position':start,'entry_ms':f['time'],'entry_tid':str(f['tid']),'direction':'UP' if end>0 else 'DOWN','entry_px':D(f['px']),'entry_notional':D(f['px'])*sz,'gross':D(0),'fee':D(0),'fills':0,'opening_notional':D(0)}
            states[coin]=st
        if st is None:
            audit['left_censored_fill']+=1;continue
        st['fills']+=1
        if abs(end)>abs(start): st['opening_notional']+=D(f['px'])*sz
        st['gross']+=D(f['closedPnl']);st['fee']+=D(f['fee']);st['position']=end
        if end==0:
            net=st['gross']-st['fee']
            episodes.append(dict(wallet=wallet,coin=coin,segment=segment,entry_ms=st['entry_ms'],entry_tid=st['entry_tid'],exit_ms=f['time'],direction=st['direction'],entry_px=float(st['entry_px']),entry_notional=float(st['entry_notional']),opening_notional=float(st['opening_notional']),fills=st['fills'],gross_pnl=float(st['gross']),fees=float(st['fee']),net_before_funding=float(net),win=int(net>0),hold_minutes=(f['time']-st['entry_ms'])/60000))
            states.pop(coin)
    audit['right_censored_episodes']+=len(states)
    return episodes,audit
def main():
    unique={}; audit=collections.Counter(); unique_fills=set()
    for path in sorted(DATA.glob('0x*.json')):
        wallet,seg=path.stem.split('_'); rows=json.loads(path.read_text())
        unique_fills.update((wallet,x['coin'],str(x['tid'])) for x in rows)
        ep,a=reconstruct(wallet,rows,seg); audit.update(a)
        for e in ep: unique[(wallet,e['coin'],e['entry_tid'])]=e
    rows=sorted(unique.values(),key=lambda e:e['entry_ms'])
    with (ROOT/'episodes.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary={'unique_fills':len(unique_fills),'episodes':len(rows),'wallets':len(set(e['wallet'] for e in rows)),'wins':sum(e['win'] for e in rows),'losses_or_flat':sum(not e['win'] for e in rows),'net_before_funding':sum(e['net_before_funding'] for e in rows),'coins':collections.Counter(e['coin'] for e in rows).most_common(),'audit':dict(audit),'earliest_episode':datetime.datetime.fromtimestamp(rows[0]['entry_ms']/1000,datetime.timezone.utc).isoformat(),'latest_exit':datetime.datetime.fromtimestamp(max(e['exit_ms'] for e in rows)/1000,datetime.timezone.utc).isoformat()}
    (ROOT/'episode_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
