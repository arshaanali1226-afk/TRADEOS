"""Exploratory duration sensitivity on unchanged confirmed entries.
All trials are diagnostics, not replacement holdouts."""
from engine import Replay,ROOT,pd,np,grid,START,GOAL
from itertools import product
rows=[];journal=[]
for cell in ['dev','transfer']:
 sim=Replay(cell)
 for delay,hours,cost in product([4,12],[4,12,24,48,72,96,168],[1,2]):
  available=sim.opportunities(delay);nav=np.full(len(grid),np.nan);nav[0]=equity=START
  freed=0;pn=[];fee=.002*cost
  for t in available:
   b=t.begin
   if b<freed:continue
   end=min(b+hours,len(grid)-1)
   a,f=sim.market[t.symbol]
   assert np.isfinite(a[b:end+1]).all()
   ratio=a[b:end+1,0]/t.open_price
   flow=(f[b:end+1]-f[b])/t.open_price
   move=1-ratio+flow-fee
   move[-1]-=fee*ratio[-1]
   size=.15*equity
   worst=equity+size*(1-a[b:end,1]/t.open_price+flow[:-1]-fee)
   assert (worst>.05*size*a[b:end,1]/t.open_price).all()
   marks=equity+size*move
   nav[b:end+1]=marks
   freed=end
   pn.append(marks[-1]-equity)
   journal.append([cell,delay,hours,cost,t.symbol,grid[b],grid[end],size,move[-1],pn[-1],marks[-1]])
   equity=marks[-1]
  curve=pd.Series(nav).ffill().values
  assert np.isclose(curve[-1]-START,sum(pn))
  daily=np.diff(np.r_[START,curve[24::24]])
  dd=100*(1-curve/np.maximum.accumulate(np.maximum(START,curve))).max()
  rows.append([cell,delay,hours,cost,len(pn),equity,daily.mean(),int((daily>=GOAL).sum()),dd,
    (equity/START-1)*100,(curve[365*24]/START-1)*100,100*(equity/curve[365*24]-1),
    (sum(pn)-sum(sorted([p for p in pn if p>0])[-3:]))/100])
df=pd.DataFrame(rows,columns='panel delay duration cost trades end mean cleared dd_pct return_pct year1_pct year2_pct ex3_pct'.split())
df.to_csv(ROOT/'horizons.csv',index=False)
pd.DataFrame(journal,columns='panel delay duration cost asset entry exit size fractional_net pnl balance'.split()).to_csv(ROOT/'horizon_ledger.csv',index=False)
print(df.pivot(index=['delay','duration'],columns=['panel','cost'],values='return_pct').round(2))
print('Top daily mean',df['mean'].max())
