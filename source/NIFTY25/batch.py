import pandas as pd,numpy as np,glob
x=pd.read_csv(glob.glob('upload/*.csv')[0],index_col=0).iloc[::-1]
x.index=pd.to_datetime(x.index,format='%d-%b-%Y')
assert x.index.is_unique and x.index.is_monotonic_increasing and len(x)==247
o,h,l,c,v,_=[x[k] for k in x]
def ema(a,n):return a.ewm(span=n,adjust=False).mean()
def ma(n):return c.rolling(n).mean()
def cross(a,b):return (a>b)&(a.shift()<=b.shift())
def channel(n):return h.rolling(n).max().shift()
def floor(n):return l.rolling(n).min().shift()
def rsi(n):
 d=c.diff()
 return 100*d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean()/d.abs().ewm(alpha=1/n,adjust=False).mean()
a=ma(20);s=c.rolling(20).std(ddof=0);m=ema(c,12)-ema(c,26);g=ema(m,9)
tr=h.combine(c.shift(),max)-l.combine(c.shift(),min);atr=tr.rolling(14).mean()
b=c>channel(20);z=c<floor(10);u=c>ma(30);f=c>=ma(5)
nr=(h-l)==(h-l).rolling(7).min()
inside=(h<h.shift())&(l>l.shift())
high=atr/c>(atr/c).rolling(15).mean()*1.15
low=atr/c<(atr/c).rolling(15).mean()*.85
trend=u&(ma(20)>ma(20).shift(5))
flat=(c/ma(30)-1).abs()<.02
breaknr=nr.shift().eq(True)&(c>h.shift())
vol=c>c.shift()+atr.shift()
rules={}
def add(name,buy,sell):rules[name]=(buy.to_numpy(),sell.to_numpy())
for name,p,q in [('SMA6-30',ma(6),ma(30)),('EMA9-21',ema(c,9),ema(c,21)),('MACD',m,g),('Price vs SMA20',c,a),('EMA5-13',ema(c,5),ema(c,13)),('Momentum10',c,c.shift(10)),('Momentum20',c,c.shift(20))]:add(name,cross(p,q),cross(q,p))
add('Bollinger',c<a-2*s,c>=a)
add('Three declines',(c.diff()<0).rolling(3).sum()==3,f)
add('Pullback',u&~f,f)
add('Donchian20',b,z)
add('Volume1.2',b&(v>1.2*v.rolling(20).mean().shift()),z)
add('Donchian10',c>channel(10),c<floor(5))
add('RSI2',rsi(2)<10,rsi(2)>70)
add('RSI14',rsi(14)<30,rsi(14)>55)
add('RSI trend',u&(rsi(2)<20),f)
add('ATR surge',vol,c<a)
add('Keltner',c>ema(c,20)+1.5*atr,c<ema(c,20))
add('NR7',breaknr,c<floor(5))
add('Inside day',inside.shift().eq(True)&(c>h.shift()),c<floor(5))
add('Gap recovery',(o<c.shift()*.995)&(c>c.shift()),c<ma(5))
add('MACD trend',cross(m,g)&u,cross(g,m))
add('Bollinger expansion',c>a+2*s,c<a)
add('Five session trend',cross(ma(5),a),cross(a,ma(5)))
add('Regime', (high&vol&u)|(low&breaknr&u)|(~high&~low&trend&cross(m,g))|(~high&~low&~trend&flat&(rsi(2)<15)&(c<a-s)),cross(g,m)|(c<floor(10))|((~trend)&(c>=a)))
assert len(rules)==25
trades=[];rows=[]
def run(name,start,end,cost,label):
 buy,sell=rules[name];cash=peak=10000;dd=q=0;pn=[]
 fee=cost*.75;sl=cost*.25
 for i in range(start,end):
  d=x.index[i];op=o.iloc[i]
  if not q and buy[i-1]:
   day=d;paid=cash*.06;cash-=paid;entry=op*(1+sl);q=paid/(entry*(1+fee))
  if q:
   if op<=entry*.95:price,why=op,'gap'
   elif (d-day).days>=30:price,why=op,'time'
   elif sell[i-1] and day!=d:price,why=op,'signal'
   elif l.iloc[i]<=entry*.95:price,why=entry*.95,'stop'
   elif i==end-1:price,why=c.iloc[i],'window end'
   else:price=0
   if price:
    net=q*price*(1-sl)*(1-fee);cash+=net;q=0;pn.append(net-paid)
    trades.append([label,name,cost,day.date(),d.date(),why,net-paid])
  nav=cash+q*c.iloc[i];peak=max(peak,nav);dd=max(dd,100*(1-nav/peak))
 gain=sum(max(j,0) for j in pn);loss=gain-sum(pn)
 out=[label,name,cost,len(pn),sum(j>0 for j in pn),cash-10000,dd,gain/loss if loss else None,np.mean(pn) if pn else None,sum(pn)-max(pn,default=0)]
 rows.append(out);return out[5]
for cost in [.001,.002,.004]:
 for name in rules:run(name,31,247,cost,'Full')
for name in rules:run(name,173,247,.002,'Last30')
for i,(st,en) in enumerate([(127,167),(167,207),(207,247)],1):
 scores={name:run(name,31,st,.002,'Train'+str(i)) for name in rules}
 winner=max(scores,key=scores.get)
 test={name:run(name,st,en,.002,'Test'+str(i)) for name in rules}
 print(x.index[st],winner,test[winner],test['MACD'],test['Regime'])
df=pd.DataFrame(rows,columns='window strategy cost trades wins net_INR drawdown_pct profit_factor expectancy_INR excluding_best'.split())
df.to_csv('results.csv',index=False,float_format='%.6f')
pd.DataFrame(trades,columns='window strategy cost entry exit reason net_INR'.split()).to_csv('trades.csv',index=False)
base=df[(df.window=='Full')&(df.cost==.002)].sort_values('net_INR',ascending=False)
print(base.round(2).to_string(index=False))
print(df[(df.window=='Full')&df.strategy.isin([*base.strategy[:3],'Regime'])][['strategy','cost','net_INR']])
