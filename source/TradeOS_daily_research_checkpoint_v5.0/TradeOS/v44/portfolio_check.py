from study import P,np,pd,load
_,d,f=load()
l=pd.read_csv(P/'portfolio_ledger.csv',parse_dates=['entry','exit'])
r=pd.read_csv(P/'portfolio_results.csv')
a=pd.read_csv(P/'portfolio_daily.csv.gz')
keys=['mode','scope','cost','delay']
assert len(r)==len(r.drop_duplicates(keys))==72
for key,g in l.groupby(keys):
 nav=a.groupby(keys).get_group(key)
 assert np.isclose(nav.equity.iloc[-1]-10000,g.pnl.sum())
 assert nav.positions.max()<=3
 for _,z in g.groupby('asset'):
  assert (z.entry.values[1:]>=z.exit.values[:-1]).all()
for row in l.itertuples():
 b=d[row.asset];u=f[row.asset];start=b.at[row.entry,'open'];end=b.at[row.exit,'open']
 rates=u[(u.index>row.entry)&(u.index<=row.exit)]
 ret=(row.side*(end-start-(rates.rate*rates.mark).sum())-.002*row.cost*(start+end))/start
 assert np.isclose(ret*row.size,row.pnl)
print('Checked',len(r),'scenarios and',len(l),'trade records')
