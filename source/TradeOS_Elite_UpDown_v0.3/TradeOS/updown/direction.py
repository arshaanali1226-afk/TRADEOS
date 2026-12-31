"""Independent previous-round baseline using only results published before decision."""
import json,pathlib,collections,csv
P=pathlib.Path(__file__).parent; S=P/'snapshot'
def main():
    crypto={x['ticker'] for x in json.loads((S/'series.json').read_text()) if x['category']=='crypto'}
    by=collections.defaultdict(list)
    for m in json.loads((S/'settled.json').read_text()):
        if m['series_ticker'] in crypto and m.get('result') in ('up','down') and isinstance(m.get('settled_ts_ms'),int):by[m['series_ticker']].append(m)
    rows=[]
    for series,group in by.items():
        group.sort(key=lambda m:m['open_ts_ms'])
        for i,m in enumerate(group):
            cut=m['open_ts_ms']+int((m['close_ts_ms']-m['open_ts_ms'])*.3)
            # Use previous consecutive round only, and only if published before deadline.
            if not i:continue
            prev=group[i-1]
            if prev['close_ts_ms']!=m['open_ts_ms'] or prev['settled_ts_ms']>cut:continue
            rows.append({'ticker':m['ticker'],'series':series,'decision_ms':cut,'prior_settled_ms':prev['settled_ts_ms'],'pred':prev['result'],'actual':m['result'],'repeat_correct':int(prev['result']==m['result'])})
    rows.sort(key=lambda r:r['decision_ms'])
    if rows:
        with (P/'direction.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    def stats(r):
        n=len(r);wins=sum(x['repeat_correct'] for x in r)
        return {'n':n,'repeat_correct':wins,'repeat_accuracy':wins/n if n else None,'reverse_accuracy':(n-wins)/n if n else None,'always_up_accuracy':sum(x['actual']=='up' for x in r)/n if n else None}
    result={'all':stats(rows),'by_horizon':{str(h):stats([r for r in rows if r['series'].endswith(f'-{h}m')]) for h in (5,15,60)},'note':'Fixed baseline, not trained Elite signal; outcome accuracy only. No historical entry quote or P&L. Short overlapping snapshot, no statistical evidence of predictive advantage.'}
    (P/'direction_results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
