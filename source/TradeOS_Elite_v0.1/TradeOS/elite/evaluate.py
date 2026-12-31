"""Retrospective research only. No UpDown API or execution."""
import pathlib,json
import numpy as np,pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import brier_score_loss
ROOT=pathlib.Path(__file__).parent
def main():
    d=pd.read_csv(ROOT/'context.csv').sort_values('proxy_start_ms')
    # A round can only contribute once per asset even if several wallets entered.
    d=d.drop_duplicates(['coin','proxy_start_ms'],keep='first').copy()
    d['sign']=d.direction.map({'UP':1,'DOWN':-1})
    for f in ['ret5','ret15','ret60']:d[f+'_aligned']=d[f]*d.sign
    features=['sign','ret5_aligned','ret15_aligned','ret60_aligned','volatility','volume_ratio','range5']
    cut=int(d.proxy_start_ms.quantile(.7)); outputs=[]
    for n in [5,15,60]:
        col=f'proxy_ret_{n}'
        a=d.dropna(subset=features+[col]).copy()
        a=a[a[col]!=0].copy() # ties excluded, actual UpDown rule unverified
        a['y']=(a[col]*a.sign>0).astype(int)
        train=a[a.proxy_start_ms+n*60000<cut];test=a[a.proxy_start_ms>=cut]
        if len(train)<40 or len(test)<15 or train.y.nunique()<2:
            outputs.append({'horizon':n,'status':'insufficient','train':len(train),'test':len(test)});continue
        model=make_pipeline(StandardScaler(),LogisticRegression(C=.2,max_iter=1000))
        model.fit(train[features],train.y)
        prob=model.predict_proba(test[features])[:,1]
        chosen=prob>=.6
        unseen=~test.wallet.isin(train.wallet)
        win=float(test.y.mean()); sel=int(chosen.sum())
        outputs.append({'horizon':n,'status':'exploratory','train':len(train),'test':len(test),'copy_direction_accuracy':win,'always_up_accuracy':float((test[col]>0).mean()),'train_prior':float(train.y.mean()),'model_brier':float(brier_score_loss(test.y,prob)),'prior_brier':float(brier_score_loss(test.y,np.full(len(test),train.y.mean()))),'selected':sel,'selected_accuracy':float(test.y[chosen].mean()) if sel else None,'new_wallet_test_events':int(unseen.sum()),'new_wallet_copy_accuracy':float(test.y[unseen].mean()) if unseen.any() else None})
        out=test[['wallet','coin','proxy_start_ms','direction',col,'y']].copy();out['score']=prob;out['selected']=chosen;out.to_csv(ROOT/f'predictions_{n}m.csv',index=False)
    (ROOT/'evaluation.json').write_text(json.dumps({'cut_ms':cut,'events':len(d),'results':outputs,'warning':'Trader cohort selected using present leaderboard; hindsight/survivorship bias; test is temporal but not independent forward performance; spot prices, not actual UpDown settlement; no payouts or profitability claimed.'},indent=2))
    print(json.dumps(outputs,indent=2))
if __name__=='__main__':main()
