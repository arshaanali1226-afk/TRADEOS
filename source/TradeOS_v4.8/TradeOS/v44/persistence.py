"""Offline v4.5 overlay. Reads v4.4 data and signal archive only."""
from study import load,path,P,np,pd,symbols
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
c,frames,funds=load()
delta=c.pct_change()
basket=delta.median(axis=1)
features=[c.pct_change(n) for n in (1,3,7,14,28)]
features.extend([delta.rolling(14).std(),(delta<0).rolling(14).mean(),c/c.rolling(28).max()-1, c.pct_change(7)/delta.abs().rolling(7).sum(),(delta.sub(basket,axis=0)).rolling(7).sum(),pd.DataFrame(np.tile((delta<0).mean(axis=1).rolling(7).mean().values[:,None],(1,len(symbols))), index=c.index,columns=c.columns)])
X=np.stack([a.shift(2).values for a in features],axis=2)
p=np.column_stack([frames[k].open for k in symbols])
Y=np.stack([p[i+1:i+8]<p[i] for i in range(len(c)-7)])
Y=(Y.sum(axis=1)>=4)&Y[:,-1]
a=pd.read_csv(P/'audit.csv',parse_dates=['entry']).query('chosen').copy()
a['i']=c.index.get_indexer(a.entry);a['j']=a.asset.map(symbols.index)
a['persistent']=Y[a.i,a.j]
fits=[]
for month,g in a.groupby(a.entry.dt.to_period('M')):
 cutoff=c.index.searchsorted(month.start_time)-2
 idx=np.arange(30,cutoff-7+1)
 assert idx.max()+7<=g.i.min()-2
 y=Y[idx].ravel()
 model=make_pipeline(StandardScaler(),LogisticRegression(C=.01,max_iter=500)).fit(X[idx].reshape(len(y),-1),y)
 a.loc[g.index,'score']=model.predict_proba(X[g.i,g.j])[:,1]
 a.loc[g.index,'prior']=y.mean()
 a.loc[g.index,'last_label']=str(c.index[idx.max()+7].date())
 fits.append([str(month),len(y),y.mean(),*model[-1].coef_[0]])
a['keep']=a.score>=.5
a.to_csv(P/'persistence_signals.csv',index=False)
pd.DataFrame(fits,columns='month samples prior ret1 ret3 ret7 ret14 ret28 vol down_fraction drawdown efficiency relative breadth'.split()).to_csv(P/'coefficients.csv',index=False)
orig=pd.read_csv(P/'results.csv')
rows=[];curves={}
for cost in [1,2]:
 for tag,h in [('baseline',a),('matched',a),('filter',a[a.keep]),('excluded',a[~a.keep])]:
  accounts=[]
  for offset in range(7):
   eq=peak=10000.;dd=0;pn=[]
   nav=pd.Series(np.nan,index=c.loc['2025':].index);nav.iloc[0]=eq
   for r in h[h.offset==offset].sort_values('entry').itertuples():
    ret=path(frames[r.asset],funds[r.asset],r.entry,cost)[0]
    if cost==1:assert np.isclose(ret[-1],r.realized)
    marks=eq*(1+.15*ret*(a.keep.mean() if tag=='matched' else 1))
    peaks=np.maximum.accumulate(np.r_[peak,marks])[1:]
    dd=max(dd,max(1-marks/peaks));peak=peaks[-1]
    nav.loc[r.entry:r.entry+pd.Timedelta(days=7)]=marks
    pn.append(marks[-1]-eq);eq=marks[-1]
   if tag=='baseline':
    old=orig.query('policy=="original" and offset==@offset and cost==@cost').iloc[0]
    assert np.allclose([eq/100-100,dd*100],[old.return_pct,old.drawdown_pct])
   rows.append([tag,cost,offset,len(pn),sum(x>0 for x in pn),eq/100-100,dd*100,sum(pn)-sum(sorted([x for x in pn if x>0])[-3:])])
   accounts.append(nav.ffill())
  curve=pd.concat(accounts,axis=1).mean(axis=1)
  curves[tag+str(cost)]=curve
  print(tag,cost,round(curve.iloc[-1]/100-100,2),round(100*(1-curve/curve.cummax().clip(lower=10000)).max(),2),round(100*(curve.iloc[-1]/curve.loc['2025-12-31']-1),2))
pd.DataFrame(curves).to_csv(P/'persistence_curves.csv')
res=pd.DataFrame(rows,columns='policy cost offset trades wins return_pct dd_pct ex3'.split())
res.to_csv(P/'persistence_results.csv',index=False)
print(res.query('offset==0').round(2))
print(res.query('cost==1').pivot(index='offset',columns='policy',values='return_pct').round(2))
print(a.groupby('keep').persistent.agg(['mean','size']))
print('Brier',((a.score-a.persistent)**2).mean(),((a.prior-a.persistent)**2).mean())
