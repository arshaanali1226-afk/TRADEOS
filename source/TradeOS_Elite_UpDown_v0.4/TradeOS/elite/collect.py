"""Read-only public data collection; no account credentials or order calls."""
import json, urllib.request, datetime, pathlib, concurrent.futures
def req(url,body=None,timeout=35):
    r=urllib.request.Request(url,data=json.dumps(body).encode() if body else None,headers={"Content-Type":"application/json","User-Agent":"TradeOS-Research/1.0"})
    with urllib.request.urlopen(r,timeout=timeout) as f: return f.read()
ROOT=pathlib.Path(__file__).parent
DATA=ROOT/'data'
DATA.mkdir(exist_ok=True)
URL='https://api.hyperliquid.xyz/info'
BOARD='https://stats-data.hyperliquid.xyz/Mainnet/leaderboard'
def select(rows):
    out=[]
    for r in rows:
        try:
            p=dict(r['windowPerformances'])
            a=float(r['accountValue'])
            if not (a>=10000 and all(float(p[w]['pnl'])>0 for w in ('week','month','allTime')) and float(p['allTime']['pnl'])>=10000 and 0.05<=float(p['allTime']['roi'])<=5 and float(p['month']['vlm'])/a<=100): continue
            out.append(r)
        except (ValueError,KeyError,ZeroDivisionError): continue
    out.sort(key=lambda r:float(dict(r['windowPerformances'])['allTime']['pnl']),reverse=True)
    return out[:12],len(out)
def fetch(r):
    addr=r['ethAddress']
    try:
        resp=req(URL,{'type':'userFillsByTime','user':addr,'startTime':0,'aggregateByTime':False},timeout=35)
        rows=json.loads(resp)
        if not isinstance(rows,list): raise ValueError(str(rows)[:100])
        # Backward query for the most recent fills too, since time API can return oldest first.
        resp2=req(URL,{'type':'userFills','user':addr,'aggregateByTime':False},timeout=35)
        recent=json.loads(resp2)
        if not isinstance(recent,list): raise ValueError(str(recent)[:100])
        for tag,data in [('earliest',rows),('recent',recent)]:
            (DATA/f'{addr}_{tag}.json').write_text(json.dumps(data))
        return {'wallet':addr,'earliest_count':len(rows),'recent_count':len(recent),'status':'ok'}
    except Exception as e: return {'wallet':addr,'status':str(e)}
def main():
    p=DATA/'leaderboard.json'
    if not p.exists():
        p.write_bytes(req(BOARD,timeout=60))
    board=json.loads(p.read_text())['leaderboardRows']
    selected,n=select(board)
    (DATA/'selected.json').write_text(json.dumps(selected,indent=2))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as exe:
        outcomes=list(exe.map(fetch,selected))
    manifest={'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'leaderboard_url':BOARD,'fills_url':URL,'board_count':len(board),'eligible_count':n,'selection':'positive week/month/lifetime PnL, account >= $10k, lifetime profit >= $10k, lifetime ROI 5–500%, month volume/account <=100, then top 12 by lifetime PnL','outcomes':outcomes}
    (DATA/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2))
if __name__=='__main__': main()
