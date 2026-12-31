"""Pilot walk-forward comparison. Each fold starts flat. No deployment."""
from pathlib import Path
import pandas as pd,numpy as np,vectorbt as vbt,optuna,quantstats as qs,talib
from purgedcv import WalkForwardSplit
from .engine import simulate,Config

def study(path):
    d=pd.read_parquet(path)
    t=pd.to_datetime(d.timestamp,unit='ms')
    splitter=WalkForwardSplit(3,len(d)//8,prediction_times=t,evaluation_times=t+pd.Timedelta('2D'))
    rows=[]
    for fold,(train,test) in enumerate(splitter.split(d)):
        assert train[-1]+1<test[0]
        def signal(period,until):
            c=d.close.iloc[:until]
            return pd.Series(talib.EMA(c.to_numpy(),timeperiod=period)>talib.EMA(c.to_numpy(),timeperiod=50))
        def objective(trial):
            s=signal(trial.suggest_categorical('fast',[8,12,20]),train[-1]+1)
            return simulate(d.iloc[:len(s)],s,Config(),int(train[0]))['return_pct']
        search=optuna.create_study(direction='maximize',sampler=optuna.samplers.GridSampler({'fast':[8,12,20]},seed=12))
        search.optimize(objective,n_trials=3)
        fast=search.best_params['fast']
        x=d.iloc[test].reset_index(drop=True)
        s=signal(fast,test[-1]+1).iloc[test].reset_index(drop=True)
        r=simulate(x,s)
        eq=pd.Series(r['equity'],index=pd.DatetimeIndex(t.iloc[test]))
        dd=qs.stats.max_drawdown(eq)
        want=s.shift(1,fill_value=False)
        want.iloc[-1]=False
        portfolio=vbt.Portfolio.from_signals(x.close,entries=want,exits=~want,price=x.open.where(x.index!=len(x)-1,x.close),init_cash=10000,size=.25,size_type='percent',fees=.0015,slippage=.0005,freq='1D')
        rows.append([path.stem,fold,train[-1],test[0],test[-1],fast,r['return_pct'],float(dd)*100,float(portfolio.total_return())*100])
    return rows
if __name__=='__main__':
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    rows=[row for path in sorted(Path('state').glob('*_1d.parquet')) for row in study(path)]
    assert rows
    pd.DataFrame(rows,columns='dataset fold train_end test_start test_end fast_ema replay_pct quantstats_signed_dd_pct vectorbt_pct'.split()).to_csv('reports/walkforward.csv',index=False)
