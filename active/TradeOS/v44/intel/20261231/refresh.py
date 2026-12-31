from pathlib import Path
import json,pandas as pd
D=Path(__file__).resolve().parent
root=D.parents[1]/'data'
end=1798675200000
changes={}
for s in 'AR JTO JUP PYTH RUNE TIA WIF'.split():
 a=json.loads((D/(s+'.json')).read_text())
 x=a['spot_kline_candlestick_data'][0];y=a['futures_usds_kline_candlestick_data'][0]
 assert x[0]==y[0]==end-86400000 and x[6]<end and y[6]<end
 for ext,rows in [('csv',[[x[0],x[4],*y[1:5]]]),('fund',[[i['fundingTime'],i['fundingRate'],i['markPrice']] for i in a['futures_usds_funding_rate_history'] if i['fundingTime']<=end+15480000])]:
  p=root/(s+'.'+ext);last=int(p.read_text().strip().splitlines()[-1].split(',')[0]);add=[]
  for row in rows:
   if row[0]<=last:continue
   assert row[0]-last<=(86400000 if ext=='csv' else 28801000) and float(row[-1])>0
   last=row[0];add.append(','.join(map(str,row)))
  changes[p]=add
for p,lines in changes.items():
 if lines:p.write_text(p.read_text().rstrip()+'\n'+'\n'.join(lines)+'\n')
print(sum(len(x) for x in changes.values()),'appended')
