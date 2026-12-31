"""Research-only expected-value calculation. Fail closed without independent calibration."""
from decimal import Decimal as D
from paper import FEE_RATE
def break_even(ask,rate=FEE_RATE):
 p=D(str(ask));rate=D(str(rate))
 if not 0<p<1 or rate<0:raise ValueError('invalid inputs')
 return p+rate*p*(1-p)
def assess(prob_up,up_ask,down_ask,*,validated=False,buffer='0.03',rate=FEE_RATE):
 """Hypothetical edge only; validated defaults false, no order function."""
 if not validated:return {'decision':'skip','reason':'no independent UpDown calibration'}
 prob=D(str(prob_up))
 if not 0<=prob<=1:raise ValueError('invalid probability')
 edges={'up':prob-break_even(up_ask,rate),'down':1-prob-break_even(down_ask,rate)}
 # Buffer covers unmodeled costs/uncertainty only heuristically; never live routing.
 side=max(edges,key=edges.get)
 return {'decision':side if edges[side]>D(buffer) else 'skip','edge':{k:str(v) for k,v in edges.items()},'reason':'hypothetical edge above buffer' if edges[side]>D(buffer) else 'insufficient edge'}
