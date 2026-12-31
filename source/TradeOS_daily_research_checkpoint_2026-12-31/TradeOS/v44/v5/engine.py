"""Single-slot counterfactual simulator. No order-routing functionality."""
from signals5 import ROOT,pd,np,read,grid,retrieve
from rule47 import exit_rule
from dataclasses import dataclass
from functools import lru_cache
from itertools import groupby

START=10_000.
GOAL=1_000.
TOTAL=(len(grid)-1)//24
@dataclass(frozen=True)
class Trade:
    symbol: str
    begin: int
    end: int
    reason: str
    price: np.ndarray
    funding: np.ndarray
    high: np.ndarray
    open_price: float

class Replay:
    def __init__(self, panel):
        self.panel=panel
        dev=panel=='dev'
        self.signals=pd.read_csv(ROOT/(panel+'.csv.gz'),parse_dates=['date','last_training_outcome']).query('eligible')
        assert (self.signals.date-self.signals.last_training_outcome>=pd.Timedelta(days=2)).all()
        self.market={}
        self.events={}
        self.coverage=[]
        for s,g in self.signals.groupby('asset'):
            root=ROOT.parent/'hour' if dev else ROOT/'data'
            files=sorted(root.glob(s+'_*.csv'))
            h=pd.concat([read(q) for q in files])
            assert h.groupby(level=0).nunique().max().max()==1,s
            h=h[~h.index.duplicated()].sort_index()
            assert (h>0).all().all() and (h[2]>=h[[1,3]].max(axis=1)).all()
            _,daily=retrieve(s,dev)
            same=h.index.intersection(daily.index)
            assert np.allclose(h.loc[same,1],daily.loc[same],rtol=1e-8),s
            a=h.reindex(grid).values
            f=read((ROOT.parent/'fresh' if dev else ROOT/'data')/(s+'.fund'))
            assert f.index.min()<=grid[0] and f.index.max()>=grid[-1] and f.index.to_series().diff().max()<=pd.Timedelta(hours=8)
            assert (f[2]>0).all()
            fund=(f[1]*f[2]).cumsum().reindex(grid,method='ffill').values
            self.market[s]=a,fund
            self.coverage.append([panel,s,len(h),len(f),len(g)])
            for event in g.itertuples():
                i=grid.get_loc(event.date)
                assert np.isfinite(a[i:i+350]).all(),(s,event.date)
                self.events.setdefault(i,[]).append((event.ev,s,event.sigma))
    @lru_cache(None)
    def opportunities(self,delay):
        # One highest-ranked qualifying name per common timestamp.
        result=[]
        for i in sorted(self.events):
            for score,s,sigma in sorted(self.events[i],reverse=True):
                h,f=self.market[s]
                b=i+delay
                if delay and h[b-1,2]>=h[i,0]:continue
                start=h[b,0]
                daily=h[b:b+337:24,0]/start
                k,why=exit_rule(daily,sigma,'combined')
                end=len(grid)-1 if why=='data end' else b+24*k
                assert b<end<len(grid)
                result.append(Trade(s,b,end,why,h[b:end+1,0]/start,(f[b:end+1]-f[b])/start,h[b:end,1]/start,start))
                break
        return result
    def simulate(self,delay,multiple,cost,withdraw=False,maintenance=.05,lag=0):
        fee=.002*cost
        chosen=self.opportunities(delay)
        account=np.full(len(grid),np.nan)
        distributions=np.zeros(len(grid));busy=np.zeros(len(grid),dtype=bool)
        account[0]=START
        cash=START;cursor=0;records=[];failed=False;worst_hour=0
        # At UTC day boundaries with no open position, draw only realized surplus.
        def flat(first,last):
            nonlocal cash
            if first>last:return
            account[first:last+1]=cash
            if not withdraw or cash<=START:return
            i=max(24,((first+23)//24)*24)
            while i<=last and cash>START:
                amt=min(GOAL,cash-START)
                distributions[i]=amt;cash-=amt
                account[i:last+1]=cash;i+=24
        for event in chosen:
            b=event.begin+lag
            if b<cursor or b>=len(grid)-1:continue
            if lag:
                h,f=self.market[event.symbol]
                stop=min(len(grid)-1,event.end+lag)
                price=h[b:stop+1,0]/h[b,0];high=h[b:stop,1]/h[b,0]
                funding=(f[b:stop+1]-f[b])/h[b,0]
                assert np.isfinite(price).all()
            else:price,high,funding=event.price,event.high,event.funding
            flat(cursor,b)
            notional=multiple*cash
            balance=cash+notional*(1-price+funding-fee)
            # Adverse high prior to planned exit. Funding is booked at hour boundaries.
            high_nav=cash+notional*(1-high+funding[:-1]-fee)
            fail=np.flatnonzero(high_nav<=maintenance*notional*high)
            why=event.reason
            if len(fail):
                j=int(fail[0])
                threshold=(cash/notional+1+funding[j]-fee)/(1+maintenance)
                fill=max(price[j],threshold)
                end=b+j
                balance=balance[:j+1]
                balance[-1]=max(0,cash+notional*(1-fill+funding[j]-fee*(1+fill)))
                failed=True;why='margin'
            else:
                j=len(price)-1;end=b+j;fill=price[-1]
                balance[-1]-=fee*notional*fill
            worst_hour=min(worst_hour,high_nav[:j].min(initial=cash)/cash-1,balance[-1]/cash-1)
            account[b:end+1]=balance
            busy[b:end]=True
            if failed:busy[end]=True
            pnl=balance[-1]-cash
            records.append([event.symbol,grid[b],grid[end],why,cash,notional,fill,funding[j]*notional,fee*notional*(1+fill),pnl,balance[-1]])
            cash=balance[-1];cursor=end
            if failed:break
        flat(cursor,len(grid)-1)
        assert np.isfinite(account).all()
        wealth=account+distributions.cumsum()
        assert np.isclose(sum(r[-2] for r in records),wealth[-1]-START)
        if withdraw:assert (account[distributions>0]>=START*(1-multiple*fee)-1e-6).all()
        pnl=np.diff(np.r_[START,wealth[24::24]])
        paid=distributions[24::24]
        assert len(pnl)==TOTAL
        peaks=np.maximum.accumulate(np.maximum(wealth,START))
        dd=1-wealth/peaks
        monthly=pd.Series(pnl,index=grid[:-1:24]).resample('MS').sum()
        goal=pnl>=GOAL
        losses=np.array([r[-2] for r in records])
        result=dict(trades=len(records),end_capital=cash,wealth=wealth[-1],daily_mean=pnl.mean(),median=np.median(pnl),daily_min=pnl.min(),daily_max=pnl.max(),goal_days=int(goal.sum()),positive_days=int((pnl>0).sum()),negative_days=int((pnl<0).sum()),active_days=int(busy[:-1].reshape(-1,24).any(axis=1).sum()),flat_pnl_days=int((pnl==0).sum()),longest_miss=max((len(list(group)) for flag,group in groupby(goal) if not flag),default=0),dd_pct=100*dd.max(),worst_intratrade_pct=-100*worst_hour,margin=failed,full_payout_days=int((paid>=GOAL).sum()),drawn=paid.sum(),mean_drawn=paid.mean(),positive_months=int((monthly>0).sum()),net_without_top3=wealth[-1]-START-sum(sorted(losses[losses>0])[-3:]),year1=wealth[365*24]-START,year2=wealth[-1]-wealth[365*24])
        return result,records,np.column_stack([account[24::24],pnl,paid,wealth[24::24]]),wealth
