"""Append paper observations only. No exchange client."""
from study import *
from datetime import datetime,timezone
import sqlite3
def update(db,now):
 c,ds,fs=load()
 start=pd.Timestamp('2026-12-31')
 day=pd.Timedelta(days=1)
 with sqlite3.connect(db) as con:
  con.execute('CREATE TABLE IF NOT EXISTS forecasts(entry TEXT PRIMARY KEY, recorded TEXT, cutoff TEXT, choice TEXT, capped REAL, estimates TEXT)')
  con.execute('CREATE TABLE IF NOT EXISTS outcomes(entry TEXT PRIMARY KEY, realized REAL, capped REAL, basket REAL)')
  for entry,pick,size in con.execute('SELECT entry,choice,capped FROM forecasts').fetchall():
   t=pd.Timestamp(entry)
   if t+7*day>c.index[-1] or t+7*day>=now:continue
   ret={s:path(ds[s],fs[s],t,1)[0][-1] for s in symbols}
   con.execute('INSERT OR IGNORE INTO outcomes VALUES(?,?,?,?)',(entry,.15*ret.get(pick,0),size*ret.get(pick,0),.15*np.mean(list(ret.values()))))
  t=now.normalize()+day
  if t>=start and (t-start).days%7==0 and t-2*day in c.index:
   cutoff=t-2*day
   pick,pred,size=decide(signals(c.loc[:cutoff])[-1])
   con.execute('INSERT OR IGNORE INTO forecasts VALUES(?,?,?,?,?,?)',(str(t.date()),str(now),str(cutoff.date()),pick,size,json.dumps(dict(zip(symbols,pred.tolist())))))
  for name in ['forecasts','outcomes']:pd.read_sql_query('SELECT * FROM '+name,con).to_csv(P/(name+'.csv'),index=False)
if __name__=='__main__':update(P/'paper.sqlite',pd.Timestamp(datetime.now(timezone.utc)).tz_localize(None))
