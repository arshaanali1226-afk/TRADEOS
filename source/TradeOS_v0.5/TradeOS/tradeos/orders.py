from pathlib import Path
import json
from datetime import datetime,timezone

def render(root='reports/algo'):
    out="""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>TradeOS | Algo ledger</title>
<style>body{font:15px/1.5 system-ui;background:#0b171e;color:#effafa;max-width:900px;margin:auto;padding:18px}b,summary{color:#80dbbe}article{background:#142832;border-radius:14px;padding:18px;margin:16px 0}h1,h2{margin:6px 0}p,small{color:#b5cad0}summary{cursor:pointer;padding:10px 0}div{overflow:auto;max-height:370px}table{width:100%;white-space:nowrap;font-size:13px;font-variant-numeric:tabular-nums}td,th{text-align:right;padding:6px;border-bottom:1px solid #34505c}th{position:sticky;top:0;background:#142832}svg{width:100%}</style>
<b>TradeOS / 0.4</b><h1>Algorithmic paper trading</h1><p>Historical simulation · BTC and ETH · No real orders<br>Each account starts with 10,000 simulated USDT. The screened accounts have no approved rule. The separate EMA demo exercises the order logic.</p>"""
    for path in sorted(Path(root).glob('*.json')):
        a=json.loads(path.read_text())
        curve=[10000]+a['curve']
        lower,upper=min(curve),max(curve)
        points=' '.join(f'{i*700/max(1,len(curve)-1):.2f},{140-130*(v-lower)/(upper-lower or 1):.2f}' for i,v in enumerate(curve))
        fills=a['fills']
        state='Risk halt' if a['halted'] else ('Holding' if any(a['qty']) else 'Flat')
        out+=f"""<article><b>{a['mode'].upper()} · {a['interval']} · {state}</b><h2>{a['equity']:,.2f} USDT &nbsp; {a['equity']/10000-1:+.2%}</h2><small>{a['rule']} · Max drawdown {a['drawdown']:.2%} · Fees {sum(f['fee'] for f in fills):.2f} USDT</small><svg viewBox="0 0 700 150"><polyline stroke="#80dbbe" stroke-width="2" fill="none" points="{points}"/></svg><small>Equity range {lower:,.2f} – {upper:,.2f} USDT</small>"""
        if fills:
            out+=f'<details><summary>Inspect {len(fills)} simulated fills</summary><div><table><tr><th>UTC</th><th>Asset</th><th>Side</th><th>Units</th><th>Price</th><th>Fee</th><th>Reason</th></tr>'
            for f in reversed(fills):
                dt=datetime.fromtimestamp(f['time']/1000,timezone.utc)
                out+=f"""<tr><td>{dt:%Y-%m-%d %H:%M}</td><td>{f['symbol']}</td><td>{f['side']}</td><td>{f['quantity']:.6f}</td><td>{f['price']:.2f}</td><td>{f['fee']:.3f}</td><td>{f['reason']}</td></tr>"""
            out+='</table></div></details>'
        else: out+='<p>0 simulated fills</p>'
        out+='</article>'
    return out+'<p>Simulated fees 0.15% and slippage 0.05% each side. A 5% fall from peak equity triggers a halt at candle close and liquidation at the next open. Results exclude taxes and INR conversion. The demo rule failed screening.</p>'
if __name__=='__main__': Path('reports/TradeOS_Algo.html').write_text(render())
