"""Audit of recorded benchmark positions, not agent recommendations."""
import sqlite3,pathlib,json,decimal
P=pathlib.Path(__file__).parent;D=decimal.Decimal
def main():
 with sqlite3.connect(P/'paper.sqlite') as c:
  rows=c.execute('SELECT ticker,observed_ms,close_ms,side,price,fee_rate,outcome,pnl FROM paper ORDER BY observed_ms').fetchall()
 def summarize(rows):
  settled=[r for r in rows if r[-2] is not None]
  costs=sum((D(r[4])+D(r[5])*D(r[4])*(1-D(r[4])) for r in settled),D(0))
  pnl=sum((D(r[-1]) for r in settled),D(0))
  wins=sum(r[3]==r[-2] for r in settled)
  return {'positions':len(rows),'settled':len(settled),'pending':len(rows)-len(settled),'wins':wins,'win_rate':wins/len(settled) if settled else None,'assumed_cost_usd':str(costs),'paper_pnl_usd':str(pnl),'return_on_replayed_cost':float(pnl/costs) if costs else None}
 rs={'all':summarize(rows),'original_four':summarize(rows[:4]),'by_horizon':{str(h):summarize([r for r in rows if f'-{h}m-' in r[0]]) for h in (5,15,60)},'note':'One-contract benchmark, observed ask assumed fillable. No guarantee of actual execution; no real trade. Market favourite is not Elite trained agent.'}
 (P/'paper_report.json').write_text(json.dumps(rs,indent=2));print(json.dumps(rs,indent=2))
if __name__=='__main__':main()
