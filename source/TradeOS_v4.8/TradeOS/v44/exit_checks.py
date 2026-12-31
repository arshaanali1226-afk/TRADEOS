from study import P,pd,np,symbols
l=pd.read_csv(P/'exit_ledger.csv',parse_dates=['entry','exit'])
s=pd.read_csv(P/'exit_summary.csv')
for r in s.itertuples():
 g=l[(l.group==r.group)&(l.policy==r.policy)&(l.cost==r.cost)]
 assert np.isclose(g.pnl.sum()/700,r.return_pct)
 for _,x in g.groupby('offset'):
  assert (x.entry.values[1:]>=x.exit.values[:-1]).all()
  assert np.allclose(10000*(1+.15*x.net_fraction).cumprod(),x.equity)
assert np.allclose(pd.read_csv(P/'exit_curves.csv').filter(regex='^filter_fixed').values,pd.read_csv(P/'persistence_curves.csv').filter(regex='^filter[12]').values)
rows=[]
for name in symbols:
 for policy in ['fixed','combined']:
  g=l[(l.group=='filter')&(l.asset!=name)&(l.policy==policy)&(l.cost==1)]
  rows.append([name,policy,100*((1+.15*g.net_fraction).groupby(g.offset).prod().reindex(range(7),fill_value=1).mean()-1)])
df=pd.DataFrame(rows,columns=['excluded','policy','return_pct'])
df.to_csv(P/'exit_sensitivity.csv',index=False)
print(df.pivot(index='excluded',columns='policy',values='return_pct').round(2))
