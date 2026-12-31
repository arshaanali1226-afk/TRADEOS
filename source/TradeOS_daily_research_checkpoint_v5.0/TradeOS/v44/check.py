from study import *
from paper import update
import sqlite3,tempfile
with tempfile.TemporaryDirectory() as folder:
 import paper
 paper.P=Path(folder)
 db=paper.P/'test.db'
 for i in range(2):update(db,pd.Timestamp('2026-12-30 16:00'))
 with sqlite3.connect(db) as con:
  assert con.execute('select count(*) from forecasts').fetchone()[0]==1
  assert con.execute('select count(*) from outcomes').fetchone()[0]==0
  con.execute("insert into forecasts values('2025-01-01','2024-12-31','2024-12-30','JTO',.1,'{}')")
 for i in range(2):update(db,pd.Timestamp('2026-12-30 16:00'))
 with sqlite3.connect(db) as con:
  assert con.execute('select entry from outcomes').fetchall()==[('2025-01-01',)]
print('Duplicate prevention, pending and settlement checks passed')
l=pd.read_csv(P/'ledger.csv');r=pd.read_csv(P/'results.csv')
for a in r.itertuples():
 g=l[(l.offset==a.offset)&(l.policy==a.policy)&(l.cost==a.cost)]
 assert len(g)==a.trades and np.isclose(g.pnl.sum()/100,a.return_pct)
 assert pd.to_datetime(g.entry).diff().dropna().min()>=pd.Timedelta('7D')
print('Ledger reconciled')
print(l.query('offset==0 and policy=="original" and cost==1').groupby('asset').pnl.agg(['size','sum']))
