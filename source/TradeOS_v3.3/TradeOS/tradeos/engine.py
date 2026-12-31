"""Long-only, single asset, paper research. All signals use completed bars."""
from dataclasses import dataclass
import numpy as np
import pandas as pd

@dataclass(frozen=True)
class Config:
    capital: float=10000
    max_exposure: float=.25
    fee_bps: float=15
    slippage_bps: float=5
    max_drawdown: float=.05
    def __post_init__(self):
        if not (np.isfinite(self.capital) and self.capital>0 and 0<self.max_exposure<=1 and 0<self.max_drawdown<1 and 0<=self.fee_bps<10000 and 0<=self.slippage_bps<10000):
            raise ValueError("Invalid configuration")

def validate(d):
    cols=['timestamp','open','high','low','close','volume']
    if not set(cols)<=set(d) or len(d)<2: raise ValueError("Missing data")
    if not np.isfinite(d[cols].to_numpy(dtype=float)).all(): raise ValueError("Nonfinite data")
    if not d.timestamp.is_monotonic_increasing or d.timestamp.duplicated().any(): raise ValueError("Unsorted/duplicate timestamps")
    if (d[['open','high','low','close']]<=0).any().any() or (d.volume<0).any(): raise ValueError("Invalid price or volume")
    if (d.high<d[['open','low','close']].max(axis=1)).any() or (d.low>d[['open','high','close']].min(axis=1)).any(): raise ValueError("Invalid OHLC")

def features(d):
    c=d.close; v=d.volume; h=d.high; l=d.low
    out=pd.DataFrame(index=d.index)
    for n in (10,20,50): out[f'ema{n}']=c.ewm(span=n,adjust=False,min_periods=n).mean()
    delta=c.diff(); up=delta.clip(lower=0).ewm(alpha=1/14,adjust=False,min_periods=14).mean(); dn=(-delta.clip(upper=0)).ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    out['rsi']=100*up/(up+dn).replace(0,np.nan)
    out['macd']=c.ewm(span=12,adjust=False,min_periods=12).mean()-c.ewm(span=26,adjust=False,min_periods=26).mean()
    out['macd_signal']=out.macd.ewm(span=9,adjust=False,min_periods=9).mean()
    mean=c.rolling(20).mean(); sd=c.rolling(20).std(ddof=0)
    out['bb_mid']=mean; out['bb_lower']=mean-2*sd; out['bb_upper']=mean+2*sd
    out['atr']=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1).ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    out['donchian_high']=h.rolling(20).max().shift(); out['donchian_low']=l.rolling(10).min().shift()
    out['roc']=c.pct_change(10); out['relative_volume']=v/v.rolling(20).mean().replace(0,np.nan)
    return out

def hold_between(entry,exit):
    held=False; values=[]
    for a,b in zip(entry.fillna(False),exit.fillna(False)):
        if b: held=False
        elif a: held=True
        values.append(held)
    return pd.Series(values,index=entry.index,dtype=bool)

def strategies(d):
    f=features(d); c=d.close
    return {
        'ema_trend': (f.ema10>f.ema50),
        'macd_trend': (f.macd>f.macd_signal),
        'rsi_reversion':hold_between(f.rsi<30,f.rsi>55),
        'bollinger_reversion':hold_between(c<f.bb_lower,c>f.bb_mid),
        'donchian_breakout':hold_between(c>f.donchian_high,c<f.donchian_low),
        'volume_momentum':hold_between((f.roc>0)&(f.relative_volume>1.5),(f.roc<0)),
        'cash':pd.Series(False,index=d.index),
        'buy_hold_25pct':pd.Series(True,index=d.index)
    }

def simulate(d,signal,cfg=Config(),start=0,end=None,session_flat=False):
    validate(d)
    n=len(d); end=n if end is None else end
    if not (0<=start<end<=n) or len(signal)!=n or not signal.index.equals(d.index): raise ValueError("Invalid window or signal")
    if not pd.api.types.is_bool_dtype(signal.dtype):
        raise ValueError("Expected boolean signals")
    cash=cfg.capital; qty=0.; trades=[]; equity=[]; trade=None; peak=cash; halted=False
    fee=cfg.fee_bps/10000; slip=cfg.slippage_bps/10000
    op=d.open.to_numpy(); close=d.close.to_numpy(); sig=signal.fillna(False).to_numpy(dtype=bool)
    # UTC sessions are for crypto samples only; equity adapters require exchange calendar.
    day=pd.to_datetime(d.timestamp,unit='ms',utc=True).dt.date.to_numpy()
    for i in range(start,end):
        # Execute previous closed candle's signal at the current open.
        want=i>start and sig[i-1] and not halted
        if session_flat and (i==start or day[i]!=day[i-1]): want=False
        if qty and (not want):
            proceeds=qty*op[i]*(1-slip)*(1-fee); cash+=proceeds
            trade.update(exit_bar=i,exit_reason='halt' if halted else 'signal',pnl=proceeds-trade['cost']); trades.append(trade); qty=0; trade=None
        if not qty and want and i<end-1:
            notional=cash*cfg.max_exposure/(1+fee); cost=notional*(1+fee)
            qty=notional/(op[i]*(1+slip)); cash-=cost
            trade=dict(entry_bar=i,entry_notional=notional,cost=cost)
        # Close at a known session boundary or end of evaluation (hypothetical fill).
        boundary=session_flat and (i==end-1 or day[i]!=day[i+1])
        if qty and (boundary or i==end-1):
            proceeds=qty*close[i]*(1-slip)*(1-fee); cash+=proceeds
            trade.update(exit_bar=i,exit_reason='session_close' if boundary else 'window_end',pnl=proceeds-trade['cost']); trades.append(trade); qty=0; trade=None
        value=cash+qty*close[i]; equity.append(float(value)); peak=max(peak,value)
        if value/peak-1<=-cfg.max_drawdown: halted=True
    arr=np.array(equity); peaks=np.maximum.accumulate(np.r_[cfg.capital,arr])[1:]
    return dict(end_equity=float(arr[-1]),return_pct=float((arr[-1]/cfg.capital-1)*100),max_drawdown_pct=float((1-arr/peaks).max()*100),trades=trades,equity=equity,halted=halted)
