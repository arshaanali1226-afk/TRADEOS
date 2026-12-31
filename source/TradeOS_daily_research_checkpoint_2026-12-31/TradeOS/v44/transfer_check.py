from study import P,np,pd
ledger=pd.read_csv(P/'transfer_ledger.csv',parse_dates=['entry','exit'])
daily=pd.read_csv(P/'transfer_equity.csv.gz')
results=pd.read_csv(P/'transfer_results.csv')
key=['panel','mode','timing','cost']
assert len(results.drop_duplicates(key))==len(results)==90
lg=ledger.groupby(key);dg=daily.groupby(key)
for r in results.itertuples():
 k=tuple(getattr(r,x) for x in key)
 a=lg.get_group(k);b=dg.get_group(k)
 assert len(a)==r.trades and (a.pnl>0).sum()==r.wins
 assert np.allclose([a.pnl.sum(),b.nav.iloc[-1]-10000],100*r.return_pct)
 assert b.positions.max()<=3 and len(b)==1455
 for _,z in a.groupby('asset'):
  assert (z.entry.values[1:]>=z.exit.values[:-1]).all()
for s,g in ledger.groupby('asset'):
 def load(ext):
  a=pd.read_csv(P/'fresh'/(s+'.'+ext),header=None,index_col=0)
  a.index=pd.to_datetime(a.index,unit='ms').round('min')
  return a
 b=load('bars');f=load('fund')
 cf=(f[1]*f[2]).cumsum()
 for r in g.itertuples():
  start=b.at[r.entry,1];end=b.at[r.exit,1]
  flow=cf.asof(r.exit)-cf.asof(r.entry)
  assert np.isclose(r.size*(r.side*(end-start-flow)-.002*r.cost*(start+end))/start,r.pnl)
  if r.timing=='confirm':assert r.side*(b.at[r.entry-pd.Timedelta(hours=12),2]-b.at[r.entry-pd.Timedelta(hours=12),1])>0
print(len(results),'runs,',len(ledger),'trade records checked')
print(results.query('mode=="short" and cost==1').round(2).to_string(index=False))
