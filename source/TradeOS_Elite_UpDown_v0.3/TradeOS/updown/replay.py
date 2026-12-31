"""Observed contract-price prediction diagnostics. No claim of historical fillability."""
import pathlib,json,csv,collections,statistics
from paper import net
P=pathlib.Path(__file__).parent; S=P/'snapshot'
def main():
    markets={x['ticker']:x for x in json.loads((S/'settled.json').read_text())}
    data=json.loads((S/'trades.json').read_text()); rows=[];rejected=collections.Counter()
    for batch in data:
        m=markets[batch['ticker']];start=m['open_ts_ms'];end=m['close_ts_ms']; outcome=m.get('result')
        if not batch.get('complete'):rejected['missing_or_truncated_tape']+=1;continue
        if outcome not in ('up','down'):rejected['unknown_outcome']+=1;continue
        tape=sorted([t for t in batch['trades'] if start<=t['ts_ms']<end],key=lambda t:t['ts_ms'])
        # Fixed decision deadline at 30% of round, use prior print only. Entry pricing at same print is a hypothetical benchmark, not an executable quote.
        cut=start+(end-start)*.3
        known=[t for t in tape if t['ts_ms']<=cut]
        if not known:rejected['no_early_print']+=1;continue
        t=known[-1];p=float(t['up_price'])
        if not 0<p<1 or p==.5:rejected['invalid_or_tie_price']+=1;continue
        side='up' if p>.5 else 'down';price=p if side=='up' else 1-p
        rows.append(dict(ticker=m['ticker'],series=m['series_ticker'],close_ms=end,decision_ms=int(cut),print_ms=t['ts_ms'],prob_up=p,side=side,outcome=outcome,win=int(side==outcome),brier=(p-(outcome=='up'))**2,fee_adjusted_print_proxy=float(net(side,outcome,price))))
    rows.sort(key=lambda x:x['decision_ms'])
    if rows:
        with (P/'replay.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    def stats(r):
        return {'n':len(r),'wins':sum(x['win'] for x in r),'accuracy':sum(x['win'] for x in r)/len(r) if r else None,'brier':statistics.mean(x['brier'] for x in r) if r else None,'always_up_accuracy':sum(x['outcome']=='up' for x in r)/len(r) if r else None,'hypothetical_print_price_pnl':sum(x['fee_adjusted_print_proxy'] for x in r)}
    result={'all':stats(rows),'by_horizon':{str(h):stats([x for x in rows if x['series'].endswith(f'-{h}m')]) for h in (5,15,60)},'rejected':dict(rejected),'note':'Market-price benchmark only, not Elite model. Print price is not executable historical ask; no fill or profitability claim. Actual official settlement result; no model fitted on this tiny sample.'}
    (P/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
