from .weekly import early,recent,pd,np,root
logs=[];rows=[]
def sim(o,c,label,start,end):
 for names in [list(o.columns)]:
  basket='BTC' if len(names)==1 else 'majors' if len(names)==2 else 'all'
  for policy in ['hedged','defensive','switch']:
   for mode,delay,fee in [('base',0,.002),('double',0,.004),('late',1,.002)]:
    px=o[names];a=c[names];sma=a.rolling(200).mean();mom=a.pct_change(90)
    cash=peak=10000.;units=np.zeros(len(names));dd=0;fees=0;turns=0
    for i in range(o.index.searchsorted(pd.Timestamp(start)),o.index.searchsorted(pd.Timestamp(end),side='right')):
     carry=np.maximum(-units,0)@px.iloc[i-1].values*.0006*(fee/.002);cash-=carry;fees+=carry
     day=o.index[i];p=px.iloc[i].values;pre=cash+units@p;change=0
     stop=i==o.index.searchsorted(pd.Timestamp(end),side='right')-1
     if day.day==1+delay or stop:
      j=i-2-delay
      assert j>=200
      good=a.iloc[j].values>sma.iloc[j].values
      # BTC as anchor, under-trend alts as synthetic short sleeve
      weak=(~good)
      weak[names.index("BTC")]=False
      w=-.075*weak/max(1,weak.sum())
      bull=good[names.index("BTC")]
      if policy=="switch" and bull:w*=0
      w[names.index("BTC")]=(.15 if policy=="switch" else .075) if bull or policy=="hedged" else 0
      new=pre*w/p if not stop else units*0
      change=abs(new-units)@p
      cash-=(new-units)@p+change*fee;units=new;fees+=change*fee;turns+=int(change>0)
     eq=cash+units@p;peak=max(peak,eq);dd=max(dd,1-eq/peak)
     assert cash>0
     logs.append([label,basket,policy,mode,day,eq,units@p,change*fee+carry])
    rows.append([label,basket,policy,mode,eq/100-100,dd*100,fees,turns])
if __name__=='__main__':
 sim(*early(),'earlier','2022-01-01','2023-12-31')
 sim(*recent(),'recent','2025-01-01','2026-12-28')
 df=pd.DataFrame(rows,columns='panel basket policy mode return_pct dd_pct fees rebalance_days'.split())
 df.to_csv(root/'hedge_results.csv',index=False)
 pd.DataFrame(logs,columns='panel basket policy mode date equity exposure fee'.split()).to_csv(root/'hedge_daily.csv.gz',index=False)
 print(df.pivot(index=['panel','basket','policy'],columns='mode',values='return_pct').round(2))
