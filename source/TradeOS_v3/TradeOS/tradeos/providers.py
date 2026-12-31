"""Optional third-party indicator libraries. No dependency is installed by this module."""
from importlib import import_module
def catalog(provider):
    if provider=='talib':
        return list(import_module('talib').get_functions())
    if provider=='pandas_ta_classic':
        d=import_module('pandas').DataFrame({'close':[1.,2.]})
        import_module('pandas_ta_classic')
        # Use library's documented accessor; avoid dynamic evaluation of untrusted input.
        return d.ta.indicators(as_list=True)
    raise ValueError("Unknown provider")

def calculate_core(d,provider):
    if provider=='talib':
        t=import_module('talib')
        c=d.close.to_numpy()
        return {'rsi14':t.RSI(c,timeperiod=14),'ema20':t.EMA(c,timeperiod=20),'atr14':t.ATR(d.high.to_numpy(),d.low.to_numpy(),c,timeperiod=14)}
    if provider=='pandas_ta_classic':
        t=import_module('pandas_ta_classic')
        return {'rsi14':t.rsi(d.close,length=14),'ema20':t.ema(d.close,length=20),'atr14':t.atr(d.high,d.low,d.close,length=14)}
    raise ValueError("Unknown provider")
