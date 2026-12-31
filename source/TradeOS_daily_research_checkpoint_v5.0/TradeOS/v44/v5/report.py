from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor as C
import pandas as pd
import numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent
for f,ext in [('r',''),('b','-Bold')]:fm.registerFont(TTFont(f,'/usr/share/fonts/truetype/dejavu/DejaVuSans'+ext+'.ttf'))
W,H=390,720
c=Canvas(str(P/'TradeOS_5_Mobile.pdf'),pagesize=(W,H))
c.setTitle('TradeOS 5.0 | Can the account pay ₹1,000 a day?')
ink='#152638';sea='#026D60';red='#B7362B';gray='#496072';pale='#E1EAEF'
def rect(x,y,w,h,color):
 c.setFillColor(C(color));c.rect(x,H-y-h,w,h,stroke=0,fill=1)
def line(x,y,x2,y2,color=pale,w=0.7):
 c.setLineWidth(w);c.setStrokeColor(C(color));c.line(x,H-y,x2,H-y2)
def t(x,y,s,size=12,font='r',color=ink,right=False):
 width=fm.stringWidth(s,font,size)
 assert (x-width>=0 if right else x+width<=W),s
 c.setFillColor(C(color));c.setFont(font,size)
 (c.drawRightString if right else c.drawString)(x,H-y,s)
def para(y,s,sz=11.5,leading=17,x=22,width=346,col=ink):
 buf=''
 for word in s.split():
  z=(buf+' '+word).strip()
  if fm.stringWidth(z,'r',sz)>width:
   t(x,y,buf,sz,'r',col);y+=leading;buf=word
  else:buf=z
 if buf:t(x,y,buf,sz,'r',col)
 return y
def begin(num,topic):
 rect(0,0,W,H,'#FFFFFF');rect(0,0,W,5,sea)
 t(22,31,'TradeOS   /   5.0',12,'b',sea);t(368,31,topic,10,'b',gray,True);line(22,44,368,44)
 line(22,679,368,679);t(22,700,'PAPER RESEARCH     /     30 DEC 2026',9,'b',gray);t(368,700,f'{num}   /   3',10,'b',sea,True)
def table(y,rows,step=28):
 for i,row in enumerate(rows):
  top=y+i*step
  if i==0:rect(22,top,346,step,ink)
  elif i%2:rect(22,top,346,step,'#F0F5F7')
  for n,(v,x) in enumerate(zip(row,[30,266,359])):
   t(x,top+step*.67,v,10 if not i else 11,'b' if n or not i else 'r','#FFFFFF' if not i else ink,n>0)
def label(y,s):t(22,y,s,13,'b',sea)
begin(1,'DAILY INCOME TEST')
t(22,82,'Can ₹10,000 pay',24,'b');t(22,113,'₹1,000 every day?',24,'b')
para(142,'The best historical setup from v4.9 fell short. On eight additional assets it hit the simulated margin limit on its second trade.')
table(201,[['4h confirmation, 3×','Original 12','New 8'],['End balance','₹35,411','₹3,080'],['Average daily profit','₹34.95','−₹9.52'],['Median daily profit','₹0','₹0'],['Days at or above ₹1,000','28 / 727','3 / 727'],['Peak drawdown','82.88%','84.96%']])
label(399,'Balance without withdrawals')
d=pd.read_csv(P/'daily.csv.gz').query('hours==4 and exposure==3 and cost==1 and not withdraw')
for n in [0,10000,20000,30000,40000]:
 y=563-n/40000*125
 t(57,y+3,str(n//1000)+'k',9,'r',gray,True);line(64,y,366,y)
for name,col in [('dev',sea),('transfer',red)]:
 a=np.r_[10000,d[d.panel==name].wealth.values]
 coords=[(64+i*302/727,563-v/40000*125) for i,v in enumerate(a)]
 for p,q in zip(coords,coords[1:]):line(*p,*q,col,1.25)
t(64,581,'Jan 2025',9,'r',gray);t(366,581,'Dec 2026',9,'r',gray,True)
t(65,420,'Original 12',10,'b',sea);t(171,420,'New 8',10,'b',red)
para(612,'Each test starts with ₹10,000. Values assume constant INR conversion, include simulated fees and historical funding, and exclude taxes. Daily balances use UTC.',11,16,col=gray)
c.showPage()
begin(2,'PAYOUT TEST')
t(22,83,'How much came out?',22,'b')
para(112,'The simulator withdrew up to ₹1,000 at UTC midnight from realized profits above ₹10,000, only while flat. It never added cash after a loss.')
table(174,[['Withdrawal simulation','Original 12','New 8'],['Full ₹1,000 payouts','10 / 727','6 / 727'],['Total withdrawn','₹13,255','₹6,916'],['Average payout per day','₹18.23','₹9.51'],['Money left in account','₹10,733','₹1,821'],['Account plus withdrawals','₹23,987','₹8,737']],30)
label(388,'Six payouts came from one win')
para(414,'On the new assets, the first short earned ₹6,916. The simulator distributed it over seven days. The next short lost ₹8,179, leaving total wealth below the starting balance.')
rect(22,491,346,111,'#FAEFEB')
t(34,514,'ZRO   /   21 MAR 2025   /   05:13 UTC',10,'b',red)
para(536,'The Binance mark reached 2.979529 USDT, above the modeled threshold of 2.974787. This checks the price move. The 5% maintenance assumption is hypothetical.',10.7,15,34,322)
para(629,'Rounded figures can differ by ₹1. Withdrawals reduce the capital available for subsequent positions.',10.7,15,col=gray)
c.showPage()
begin(3,'FOLLOW-UP TEST')
t(22,83,'Did a simpler exit hold up?',21,'b')
para(113,'I compared seven holding periods, then tested a fixed seven-day exit on eight more assets. Each position used 15% of the account without leverage.')
table(175,[['Seven-day exit','4h entry','12h entry'],['Original 12 assets','+10.58%','+12.40%'],['First 8 new assets','+18.67%','+19.25%'],['Next 8 new assets','−1.87%','−4.08%'],['Next 8, double fees','−2.92%','−5.16%']],30)
label(359,'What changed')
para(385,'The seven-day exit was chosen after reviewing the first two groups. Its losses on the third group weaken the case for using it. None of the third-group strategy runs earned ₹1,000 in a single day.')
label(476,'Decision')
para(502,'Keep the leveraged setup out of deployment. Continue collecting prospective paper results before making any claim about repeatable income.')
line(22,562,368,562)
para(585,'Source   Binance spot, USD-M perpetual and mark-price candles, plus historical funding. All groups share the same calendar period. Market selection, funding, execution and margin assumptions limit the results. No orders were placed.',10.4,15,col=gray)
c.showPage();c.save()
