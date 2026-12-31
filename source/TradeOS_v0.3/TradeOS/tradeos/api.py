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
