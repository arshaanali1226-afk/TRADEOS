import json,pandas as pd,numpy as np
from pathlib import Path
D=Path(__file__).resolve().parent
capture='2026-12-31T04:19:15Z'
rows=[]
def row(market,tags,kind,when,pub,value,url,flags='',tone='unscored'):
 rows.append(dict(market=market,instruments=tags,event_type=kind,event_utc=when,publication_utc=pub,first_available_utc=capture,captured_utc=capture,value=value,source_url=url,sentiment=tone,surprise=None,missing_flags='surprise_unavailable|first_available_is_local_capture'+('|publication_unknown' if not pub else '')+('|'+flags if flags else '')))
row('crypto','AR,JTO,JUP,PYTH,RUNE,TIA,WIF','schedule_us_cpi','2027-01-13T13:30:00Z',None,'December CPI scheduled','https://www.bls.gov/schedule/2027/01_sched_list.htm','calendar_last_modified_2026-11-09|outcome_pending')
row('crypto','AR,JTO,JUP,PYTH,RUNE,TIA,WIF','archive_us_cpi','2026-01-13T13:30:00Z','2026-01-13T13:30:00Z','December 2025 headline +0.3% m/m SA','https://www.bls.gov/news.release/archives/cpi_01132026.htm','historical_only')
row('crypto','JTO','governance_proposal',None,None,'JIP-40 revenue delegation proposal, Nov 23 2026','https://forum.jito.network/t/jip-40-building-a-sustainable-token-centric-network/1153','timezone_unverified|no_vote_result')
row('India','NIFTY50','india_cpi','2026-12-14T10:30:00Z','2026-12-14T10:30:00Z','November 2026 provisional 6.17% YoY','https://www.pib.gov.in/PressReleasePage.aspx?PRID=2349348&lang=1&reg=6')
row('India','NIFTY50','market_news',None,'2026-12-30T02:47:11Z','30 Dec Nifty -0.78%, financials weak','https://www.reuters.com/world/india/indian-shares-seen-opening-higher-easing-crude-2026-12-30/','updated_copy_time_unknown|retrospective_only','negative')
row('India','NIFTY50,INDIAVIX','implied_volatility',None,None,'Dec 30 India VIX 13.43','https://www.chinimandi.com/sensex-falls-630-points-nifty-near-25075/','date_only|secondary_source')
row('India','NIFTY50','positioning_commentary',None,'2026-12-30T07:32:44Z','Derivatives commentary suggests rangebound January','https://www.reuters.com/world/india/indian-stocks-set-muted-start-new-year-earnings-take-focus-2026-12-30/','no_raw_positioning|updated_copy_time_unknown','neutral')
for s in 'AR JTO JUP PYTH RUNE TIA WIF'.split():
 m=json.loads((D/(s+'.json')).read_text())
 df=pd.read_csv(D.parents[1]/'data'/(s+'.csv'),header=None)
 p=df[df[0]<=1798588800000][1].tail(8)
 row('crypto',s,'7d_daily_log_return_sd','2026-12-31T00:00:00Z',None,np.log(p).diff().std(),'https://api.binance.com/api/v3/klines?symbol='+s+'USDT&interval=1d&endTime=1798675199999&limit=8','derived_daily_unannualized')
 f=m['futures_usds_funding_rate_history'][-1]
 row('crypto',s,'funding',pd.Timestamp(f['fundingTime'],unit='ms',tz='UTC').isoformat(),None,f['fundingRate'],'https://fapi.binance.com/fapi/v1/fundingRate?symbol='+s+'USDT&endTime=1798690680000&limit=1','not_directional_positioning')
 if s=='JTO':
  t=m['futures_usds_open_interest_statistics'][-1]
  row('crypto',s,'open_interest',pd.Timestamp(t['timestamp'],unit='ms',tz='UTC').isoformat(),None,t['sumOpenInterest'],'https://fapi.binance.com/futures/data/openInterestHist?symbol=JTOUSDT&period=1h&endTime=1798690680000&limit=1','side_unknown')
pd.DataFrame(rows).to_csv(D/'events.csv',index=False)
print(len(rows))
