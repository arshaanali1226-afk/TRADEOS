"""Synthetic fixtures never enter the paper database or exported performance."""
from paper_score import pd,np,score,DAY,symbols
from study import path
start=pd.Timestamp('2026-12-31')
ix=pd.date_range(start,periods=22)
fore=pd.DataFrame([['2026-12-31','2026-12-30 11:00','2026-12-29',symbols[0],.075]],columns=['entry','recorded','cutoff','choice','capped'])
ds={k:pd.DataFrame({'open':np.linspace(100,70,22)},index=ix) for k in symbols}
fs={k:pd.DataFrame({'rate':.0001,'mark':90},index=pd.date_range(ix[0],ix[-1],freq='8h')) for k in symbols}
def run(now,f=fore):return score(f,ds,fs,now)
a,b=run(start-DAY);assert b.empty and a.iloc[0].status=='pending'
a,b=run(start+3*DAY);assert len(b)==9 and a.iloc[0].status=='partial'
x,y=run(start+7*DAY);assert len(y)==21 and x.iloc[0].status=='settled'
assert x.iloc[1].status=='missing forecast'
assert y.equals(run(start+7*DAY)[1])
assert np.allclose(y.query('model=="original"').daily_net[:3],b.query('model=="original"').daily_net)
ret,_=path(ds[symbols[0]],fs[symbols[0]],start,1)
assert np.isclose(y.query('model=="original"').daily_net.sum(),1500*ret[-1])
for invalid in [pd.concat([fore,fore]),fore.assign(recorded='2026-12-31'),fore.assign(cutoff='2026-12-31'),fore.assign(capped=1)]:
 try:run(start,invalid)
 except ValueError:pass
 else:raise AssertionError('Invalid input accepted')
cash=fore.assign(choice='cash',capped=0.)
assert run(start+7*DAY,cash)[1].query('model!="basket"').daily_net.abs().sum()==0
del_idx=fs[symbols[0]].index[5]
fs[symbols[0]]=fs[symbols[0]].drop(del_idx)
try:run(start+7*DAY)
except ValueError:pass
else:raise AssertionError('Funding gap accepted')
print('Passed pending, partial, settled, missing, replay, endpoint parity, invalid input, cash and funding gap checks')
