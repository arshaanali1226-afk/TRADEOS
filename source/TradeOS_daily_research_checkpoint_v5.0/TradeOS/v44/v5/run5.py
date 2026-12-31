from engine import Replay,ROOT,pd,np,grid,TOTAL
from itertools import product
def run():
    rows=[];trades=[];days=[];cov=[]
    base=pd.read_csv(ROOT.parent/'goal_results.csv')
    for panel in ['dev','transfer']:
        sim=Replay(panel);cov.extend(sim.coverage)
        for delay,multiple,cost,withdraw in product([0,1,4,12],[1,2,3,5],[1,2],[False,True]):
            key=dict(panel=panel,hours=delay,exposure=multiple,cost=cost,withdraw=withdraw)
            result,ledger,series,wealth=sim.simulate(delay,multiple,cost,withdraw)
            if panel=='dev' and not withdraw:
                old=base[(base.hours==delay)&(base['mode']==str(multiple)+'x')&(base.cost==cost)].iloc[0]
                assert np.allclose([result['end_capital'],result['daily_min'],result['daily_max'],result['dd_pct'],result['trades'],result['goal_days']],[old.equity,old.worst,old.best,old.dd_pct,old.trades,old.cleared]),(key,old,result)
            rows.append({**key,**result})
            trades.extend([list(key.values())+line for line in ledger])
            days.extend([list(key.values())+[dt,*line] for dt,line in zip(grid[24::24],series)])
    frame=pd.DataFrame(rows);frame.to_csv(ROOT/'summary.csv',index=False)
    pd.DataFrame(cov,columns='panel symbol hourly_rows funding_rows candidates'.split()).to_csv(ROOT/'data_check.csv',index=False)
    pd.DataFrame(trades,columns=list(key)+'symbol entry exit reason initial notional exit_ratio funding fees pnl end_balance'.split()).to_csv(ROOT/'trades.csv',index=False)
    pd.DataFrame(days,columns=list(key)+'end_utc account net payout wealth'.split()).to_csv(ROOT/'daily.csv.gz',index=False)
    print('All 32 archived exposures replicated. Results for the locked rule:')
    print(frame.query('hours==4 and exposure==3').round(3).to_string(index=False))
if __name__=='__main__':run()
