"""Prediction diagnostics, chronological split and strict research readiness gates."""
import sqlite3,pathlib,json,csv,datetime,statistics
P=pathlib.Path(__file__).parent
def build(db):
 # one observed quote in first 45% of market, closest AFTER fixed 30% decision
 markets={r[0]:r for r in db.execute('SELECT ticker,series,open_ms,close_ms FROM markets')}
 outcomes={r[0]:r for r in db.execute('SELECT ticker,result,observed_ms,settlement_ms FROM outcomes')}
 by={}
 for m in markets.values():by.setdefault(m[1],[]).append(m)
 for group in by.values():group.sort(key=lambda r:r[2])
 rows=[]
 for t,m in markets.items():
  if t not in outcomes:continue
  _,s,op,cl=m;cut=op+int(.3*(cl-op));deadline=op+int(.45*(cl-op))
  q=db.execute('SELECT observed_ms,book_ms,up_bid,up_ask,up_size,down_size FROM quotes WHERE ticker=? AND observed_ms>=? AND observed_ms<=? ORDER BY observed_ms LIMIT 1',(t,cut,deadline)).fetchone()
  if not q:continue
  obs,book,bid,ask,us,ds=q;bid=float(bid);ask=float(ask);us=float(us);ds=float(ds)
  if not (0<=obs-book<=10000 and 0<bid<ask<1 and us>0 and ds>0):continue
  prior=[p for p in by[s] if p[3]<=op and p[0] in outcomes and outcomes[p[0]][2]<=obs]
  last=outcomes[prior[-1][0]][1] if prior else None
  settled=outcomes[t]
  if settled[3]<cl or obs>=cl:continue
  row={'ticker':t,'series':s,'observation_ms':obs,'close_ms':cl,'label_available_ms':settled[2],'up_bid':bid,'up_ask':ask,'mid':(bid+ask)/2,'spread':ask-bid,'imbalance':(us-ds)/(us+ds),'prior_up':int(last=='up') if last else None,'actual_up':int(settled[1]=='up'),'elapsed':(obs-op)/(cl-op)}
  rows.append(row)
 return sorted(rows,key=lambda x:x['observation_ms'])
def run():
 with sqlite3.connect(P/'research.sqlite') as db:rows=build(db)
 days=sorted(set(datetime.datetime.fromtimestamp(r['observation_ms']/1000,datetime.timezone.utc).date().isoformat() for r in rows))
 result={'usable_labeled_rounds':len(rows),'utc_days':len(days),'gate_min_rounds':500,'gate_min_days':7,'status':'insufficient','note':'One quote per market; first quote in fixed 30–45% elapsed window. Outcome available timestamps are observed receipt times. Overlapping markets correlated. No profit claim.'}
 if rows:
  with (P/'research_features.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
  result['market_mid_brier']=statistics.mean((r['mid']-r['actual_up'])**2 for r in rows)
  result['market_favourite_accuracy']=statistics.mean(int((r['mid']>=.5)==bool(r['actual_up'])) for r in rows)
 if len(rows)>=500 and len(days)>=7:
  import numpy as np
  from sklearn.linear_model import LogisticRegression
  from sklearn.pipeline import make_pipeline
  from sklearn.preprocessing import StandardScaler
  from sklearn.metrics import brier_score_loss
  test_day=days[int(len(days)*.7)]
  cut=int(datetime.datetime.fromisoformat(test_day).replace(tzinfo=datetime.timezone.utc).timestamp()*1000)
  train=[r for r in rows if r['label_available_ms']<cut and r['observation_ms']<cut];test=[r for r in rows if r['observation_ms']>=cut]
  if len(train)>=250 and len(test)>=100 and len({r['actual_up'] for r in train})==2:
   def X(rs):return [[r['mid'],r['spread'],r['imbalance'],.5 if r['prior_up'] is None else r['prior_up'],float(r['prior_up'] is None),r['elapsed']] for r in rs]
   model=make_pipeline(StandardScaler(),LogisticRegression(C=.2,max_iter=1000))
   model.fit(X(train),[r['actual_up'] for r in train]);prob=model.predict_proba(X(test))[:,1];y=[r['actual_up'] for r in test];base=[r['mid'] for r in test]
   result.update(status='exploratory_holdout',train=len(train),test=len(test),model_brier=float(brier_score_loss(y,prob)),test_mid_brier=float(brier_score_loss(y,base)),accuracy=float(np.mean((prob>=.5)==y)),benchmark_accuracy=float(np.mean((np.array(base)>=.5)==y)))
 (P/'research_evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':run()
