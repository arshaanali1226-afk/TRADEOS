from .weekly import early,recent,pd,np,root
logs=[];rows=[]
def sim(o,c,label,start,end):
 for names in [['BTC'],['BTC','ETH'],list(o.columns)]:
  basket='BTC' if len(names)==1 else 'majors' if len(names)==2 else 'all'
  for policy in ['hold','trend','relative','regression']:
   for mode,delay,fee in [('base',0,.002),('double',0,.004),('late',1,.002)]:
    px=o[names];a=c[names];sma=a.rolling(200).mean();mom=a.pct_change(90)
    cash=peak=10000.;units=np.zeros(len(names));dd=0;fees=0;turns=0
    for i in range(o.index.searchsorted(pd.Timestamp(start)),o.index.searchsorted(pd.Timestamp(end),side='right')):
     day=o.index[i];p=px.iloc[i].values;pre=cash+units@p;change=0
     stop=i==o.index.searchsorted(pd.Timestamp(end),side='right')-1
     if day.day==1+delay or stop:
      j=i-2-delay
      assert j>=200
      good=a.iloc[j].values>sma.iloc[j].values
      if policy=='hold':good[:]=True
      if policy=='relative':good=good&(mom.iloc[j].rank(ascending=False).values<=max(1,len(names)//5))
      if policy=='regression':
       # expanding monthly linear forecast of 28-day absolute returns
       ix=np.arange(200,j-28,28)
       z=(a/sma-1).values
       X=np.column_stack([np.ones(len(ix)*len(names)),z[ix].ravel(),mom.values[ix].ravel()])
       y=(a.values[ix+28]/a.values[ix]-1).ravel().clip(-.5,.5)
       beta=np.linalg.solve(X.T@X+np.diag([0,1,1]),X.T@y)
       good=good&((beta[0]+z[j]*beta[1]+mom.values[j]*beta[2])>.004)
      new=pre*.15*good/max(1,good.sum())/p if not stop else units*0
      change=abs(new-units)@p
      cash-=(new-units)@p+change*fee;units=new;fees+=change*fee;turns+=int(change>0)
     eq=cash+units@p;peak=max(peak,eq);dd=max(dd,1-eq/peak)
     assert cash>0
     logs.append([label,basket,policy,mode,day,eq,units@p,change*fee])
    rows.append([label,basket,policy,mode,eq/100-100,dd*100,fees,turns])
if __name__=='__main__':
 sim(*early(),'earlier','2022-01-01','2023-12-31')
 sim(*recent(),'recent','2025-01-01','2026-12-28')
 df=pd.DataFrame(rows,columns='panel basket policy mode return_pct dd_pct fees rebalance_days'.split())
 df.to_csv(root/'spot_results.csv',index=False)
 pd.DataFrame(logs,columns='panel basket policy mode date equity exposure fee'.split()).to_csv(root/'daily.csv.gz',index=False)
 print(df.pivot(index=['panel','basket','policy'],columns='mode',values='return_pct').round(2))
