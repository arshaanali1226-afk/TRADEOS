"""Train fixed market-only BTC baseline on historical 5m spot data.
For comparison only; no UpDown contract quote, trader identity, actual TWAP or payout."""
import pathlib,json,argparse
import pandas as pd,numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import brier_score_loss
P=pathlib.Path(__file__).parent
def main(horizon=5):
 parts=[]
 for f in sorted((P/'proxy_btc').glob('*.zip')):
  a=pd.read_csv(f,compression='zip',header=None,usecols=[0,1,2,3,4,5],names=['time','open','high','low','close','volume'])
  a['time']=pd.to_numeric(a.time,errors='coerce');a=a.dropna()
  a['time']=np.where(a.time>1e14,a.time//1000,a.time).astype('int64');parts.append(a)
 if not parts:raise RuntimeError('no source archives')
 d=pd.concat(parts).drop_duplicates('time').sort_values('time').reset_index(drop=True)
 for c in ['open','high','low','close','volume']:d[c]=pd.to_numeric(d[c],errors='coerce')
 d=d[(d[['open','high','low','close']]>0).all(axis=1)&(d.volume>=0)].copy()
 d['date']=pd.to_datetime(d.time,unit='ms',utc=True)
 close=d.close.shift(1);vol=d.volume.shift(1);log=np.log(close);ret=log.diff()
 feats=[]
 for n in (1,3,12,48,288):
  c=f'momentum{n}';d[c]=log-log.shift(n);feats.append(c)
 for n in (12,48,288):
  c=f'volatility{n}';d[c]=ret.rolling(n).std();feats.append(c)
  c=f'volume_ratio{n}';d[c]=np.log1p(vol)-np.log1p(vol.rolling(n).mean());feats.append(c)
 d['prev_range']=(d.high.shift(1)-d.low.shift(1))/close;feats.append('prev_range')
 d['prev_up']=((d.close.shift(1)>=d.open.shift(1))).astype(int);feats.append('prev_up')
 # Exclude any sample where 289 preceding intervals aren't continuous.
 d=d[(d.time-d.time.shift(289)==289*300000)].dropna(subset=feats).copy()
 if horizon==5:
  d['target']=(d.close>=d.open).astype(int)
 else:
  n=horizon//5
  # Resample non-overlapping UTC epoch-aligned windows; require every bar.
  last=d.close.shift(-(n-1));last_t=d.time.shift(-(n-1))
  good=(d.time%(horizon*60000)==0)&(last_t-d.time==(n-1)*300000)
  # A missing intermediate bar would change the end timestamp; all usable times unique.
  d=d.assign(target=(last>=d.open).astype(int))[good].copy()

 train=d[d.date<'2025-01-01'];valid=d[(d.date>='2025-01-01')&(d.date<'2026-01-01')];test=d[d.date>='2026-01-01']
 if min(map(len,[train,valid,test]))<1000:raise RuntimeError('incomplete date splits')
 model=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=1000))
 model.fit(train[feats],train.target)
 prior=float(train.target.mean())
 def metrics(x):
  y=x.target.to_numpy();p=model.predict_proba(x[feats])[:,1];calls=np.maximum(p,1-p)>=.55
  return {'n':len(x),'accuracy':float(np.mean((p>=.5)==y)),'always_up':float(np.mean(y)),'always_down':float(np.mean(1-y)),'previous_direction':float(np.mean(x.prev_up==y)),'brier':float(brier_score_loss(y,p)),'prior_brier':float(brier_score_loss(y,np.full(len(y),prior))),'selected_n':int(calls.sum()),'selected_accuracy':float(np.mean((p[calls]>=.5)==y[calls])) if calls.any() else None}
 result={'market':f'BTCUSDT Binance spot {horizon}m','first':str(d.date.min()),'last':str(d.date.max()),'training':len(train),'validation_2025':metrics(valid),'holdout_2026':metrics(test),'threshold':.55,'warning':'Market-only spot candle label, not UpDown TWAP and not individual trader history. No quote probability, fee, payoff or P&L; overlapping samples and no guarantee of transfer. Fixed feature set, 0.55 threshold, no validation tuning.'}
 (P/f'proxy_evaluation_{horizon}m.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
 # Portable coefficients, never executable serialized model.
 sc,lr=model.steps[0][1],model.steps[1][1]
 (P/f'proxy_model_{horizon}m.json').write_text(json.dumps({'features':feats,'mean':sc.mean_.tolist(),'scale':sc.scale_.tolist(),'coef':lr.coef_[0].tolist(),'intercept':float(lr.intercept_[0]),'threshold':.55,'status':'research only, no UpDown deployment'},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--horizon',type=int,choices=[5,15,60],default=5);main(p.parse_args().horizon)
