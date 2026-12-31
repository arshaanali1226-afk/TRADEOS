"""Render the results into a local, self-contained, inspectable report."""
from .data import ROOT
import json
import pandas as pd

OUT=ROOT/'results'
def make():
    def records(df):
        return json.loads(df.to_json(orient='records',double_precision=9))
    def csv(name):
        return pd.read_csv(OUT/(name+'.csv'))
    data=json.loads((OUT/'findings.json').read_text())
    data['micro']=json.loads((OUT/'intrabar.json').read_text())
    data['account']=json.loads((OUT/'forward_sample.json').read_text())
    for name in ['years','asset','setup','audit']:
        data[name]=records(csv(name))
    data['trades']=records(csv('portfolio_ledger')[['setup','asset','entry_utc','exit_utc','reason','pnl','scenario','entry','exit','paid']])
    data['curves']={k:[10000]+list(a.iloc[5::6].round(3)) for k,a in csv('equity').items()
                 if k in ['normal','double','both','delayed','equal_weight']}
    template=(ROOT/'report.html').read_text()
    (OUT/'TradeOS_v1.1_Report.html').write_text(template.replace('/*DATA*/null',json.dumps(data,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')))
if __name__=='__main__':make()
