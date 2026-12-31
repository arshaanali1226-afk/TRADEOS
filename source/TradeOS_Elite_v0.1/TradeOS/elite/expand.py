from collect import *
import math
board=json.loads((DATA/'leaderboard.json').read_text())['leaderboardRows']
first=json.loads((DATA/'selected.json').read_text())
used={r['ethAddress'] for r in first}
pool=[]
for r in board:
    try:
        p=dict(r['windowPerformances']);a=float(r['accountValue']);v=float(p['month']['vlm'])
        if r['ethAddress'] in used or not (10000<=a<=500000 and all(float(p[w]['pnl'])>0 for w in ('week','month','allTime')) and float(p['allTime']['pnl'])>=3000 and .05<=float(p['allTime']['roi'])<=3 and 0.4<=v/a<=8):continue
        pool.append(r)
    except (KeyError,ValueError,ZeroDivisionError):continue
pool.sort(key=lambda r:float(dict(r['windowPerformances'])['allTime']['roi']),reverse=True)
# Spread across the qualifying ranked population, not only extreme ROI.
n=min(30,len(pool)); selected=[pool[round(i*(len(pool)-1)/(n-1))] for i in range(n)] if n>1 else pool
(DATA/'selected_low_turnover.json').write_text(json.dumps(selected,indent=2))
def one(r):
    addr=r['ethAddress']
    try:
        rows=json.loads(req(URL,{'type':'userFillsByTime','user':addr,'startTime':0,'aggregateByTime':False},timeout=35))
        if not isinstance(rows,list):raise ValueError(str(rows)[:100])
        (DATA/f'{addr}_earliest.json').write_text(json.dumps(rows))
        return {'wallet':addr,'earliest_count':len(rows),'status':'ok'}
    except Exception as e:return {'wallet':addr,'status':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex: outcomes=list(ex.map(one,selected))
(DATA/'manifest_low_turnover.json').write_text(json.dumps({'eligible':len(pool),'selection':'positive week/month/allTime; account $10k–500k, lifetime pnl >=$3k, ROI 5–300%, monthly turnover/account 0.4–8; 30 evenly spaced by ROI rank','outcomes':outcomes},indent=2))
print('eligible',len(pool),'selected',n,'fills',sum(x.get('earliest_count',0) for x in outcomes),'success',sum(x['status']=='ok' for x in outcomes))
