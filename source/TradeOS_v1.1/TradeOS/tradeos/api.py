import os
ROOT=os.environ.get('TRADEOS_STATE','state')
from fastapi import FastAPI
from fastapi.responses import HTMLResponse,FileResponse
from pathlib import Path
app=FastAPI(title='TradeOS • Replay')
@app.get('/api/snapshot')
def data():
    return FileResponse(Path(ROOT)/'snapshot.json')
@app.get('/',response_class=HTMLResponse)
def dashboard():
    return Path('tradeos/index.html').read_text().replace('/*DATA*/null',Path(Path(ROOT)/'snapshot.json').read_text().replace('<',r'\u003c'))
if __name__=='__main__':
    Path('reports/TradeOS_Replay.html').write_text(dashboard())

@app.get('/portfolio',response_class=HTMLResponse)
def portfolio():
    from .report import render
    return render()

@app.get('/api/monitor')
def monitor():
    path=Path('monitor/status.json')
    return FileResponse(path) if path.exists() else {'status':'offline'}

@app.get('/algo',response_class=HTMLResponse)
def algo():
    from .orders import render
    return render()

@app.get('/api/accounts/{mode}/{interval}')
def account(mode:str,interval:str):
    from fastapi import HTTPException
    if mode not in ('screened','demo') or interval not in ('1d','15m'):
        raise HTTPException(404)
    path=Path('monitor/accounts')/f'{mode}-{interval}.json'
    if not path.exists(): return {'status':'offline'}
    return FileResponse(path)

@app.get('/strategies',response_class=HTMLResponse)
def strategy_report():
    from .comparison import render
    return render()

@app.get('/rotation',response_class=HTMLResponse)
def rotation():
    from .regime_report import render
    return render()

@app.get('/filter',response_class=HTMLResponse)
def filter_dashboard():
    from .ml_report import render
    return render()

@app.get('/v1',response_class=HTMLResponse)
def research_release():
    return Path('v1/results/TradeOS_v1_Report.html').read_text()

@app.get('/api/v1')
def release_data():
    return FileResponse('v1/results/run.json')

@app.get('/v1.1',response_class=HTMLResponse)
def transfer_report():
    return Path('v11/results/TradeOS_v1.1_Report.html').read_text()

@app.get('/api/v1.1')
def transfer_data():
    return FileResponse('v11/results/findings.json')
