"""Durable single-writer historical paper replay. No broker credentials."""
from pathlib import Path
import hashlib,json
import duckdb,pandas as pd
from .engine import validate,strategies,Config
from .providers import calculate_core

def ingest(path,root,asof='2026-12-29T00:00:00Z'):
    path=Path(path)
    root=Path(root)
    root.mkdir(exist_ok=True,parents=True)
    d=pd.read_csv(path)
    cutoff=pd.Timestamp(asof)
    if cutoff.tz is None: raise ValueError('Timezone required')
    d=d[d.close_time<cutoff.timestamp()*1000].reset_index(drop=True)
    validate(d)
    step={'1d':86400000,'15m':900000}[path.stem.split('_')[-1]]
    if not (d.timestamp.diff().dropna()==step).all() or not (d.close_time==d.timestamp+step-1).all():
        raise ValueError('Missing or malformed crypto bar')
    return d

def digest(d):
    return hashlib.sha256(d.to_csv(index=False).encode()).hexdigest()

def replay(d,key,root):
    validate(d)
    root=Path(root)
    cfg=Config()
    fee,slip=cfg.fee_bps/10000,cfg.slippage_bps/10000
    signals=strategies(d)
    indicators=d.copy()
    for provider in ['talib','pandas_ta_classic']:
        for name,x in calculate_core(d,provider).items():
            indicators[provider+'_'+name]=x
    with duckdb.connect(str(root/'lab.db')) as db:
        db.execute('BEGIN')
        db.execute('CREATE TABLE IF NOT EXISTS books(id VARCHAR PRIMARY KEY, payload VARCHAR)')
        db.execute('CREATE TABLE IF NOT EXISTS fills(id VARCHAR, ts BIGINT, side VARCHAR, price DOUBLE, qty DOUBLE, fee DOUBLE, PRIMARY KEY(id,ts,side))')
        for name,s in list(signals.items())[:6]:
            ident=key+'/'+name
            row=db.execute('SELECT payload FROM books WHERE id=?',[ident]).fetchone()
            b=json.loads(row[0]) if row else dict(id=ident,n=0,cash=cfg.capital,qty=0,peak=cfg.capital,dd=0,halt=False,count=0,curve=[])
            n=b['n']
            if n and (len(d)<n or digest(d.iloc[:n])!=b['hash']): raise ValueError('History changed. Use a fresh state directory.')
            def fill(side,price):
                buy=side=='BUY'
                px=price*(1+slip if buy else 1-slip)
                q=b['cash']*cfg.max_exposure/(px*(1+fee)) if buy else b['qty']
                cost=q*px
                b['cash']+=-cost*(1+fee) if buy else cost*(1-fee)
                b['qty']=q if buy else 0
                b['count']+=1
                db.execute('INSERT INTO fills VALUES (?,?,?,?,?,?)',[ident,ts,side,px,q,cost*fee])
            for i in range(n,len(d)):
                ts=int(d.timestamp.iat[i])
                flat=key.endswith('_15m')
                want=i>0 and bool(s.iat[i-1]) and not b['halt'] and not(flat and ts%86400000==0)
                if want!=bool(b['qty']): fill('BUY' if want else 'SELL',float(d.open.iat[i]))
                if flat and b['qty'] and (int(d.close_time.iat[i])+1)%86400000==0: fill('SELL',float(d.close.iat[i]))
                value=b['cash']+b['qty']*float(d.close.iat[i])
                b['peak']=max(b['peak'],value)
                b['dd']=max(b['dd'],1-value/b['peak'])
                b['halt'] |= b['dd']>=cfg.max_drawdown
                b['curve'].append(round(value,4))
            b.update(n=len(d),hash=digest(d),last=int(d.close_time.iat[-1]))
            db.execute('INSERT OR REPLACE INTO books VALUES (?,?)',[ident,json.dumps(b)])
        db.execute('COMMIT')
    indicators.to_parquet(root/(key+'.parquet'),index=False)

def snapshot(root):
    with duckdb.connect(str(Path(root)/'lab.db'),read_only=True) as db:
        return dict(books=[json.loads(r[0]) for r in db.execute('SELECT payload FROM books ORDER BY id').fetchall()],
                    fills=db.execute('SELECT * FROM fills ORDER BY ts DESC,id,side').fetchall())

def build():
    root=Path('state')
    for path in sorted(Path('data').glob('*.csv')):
        replay(ingest(path,root),path.stem,root)
    result=snapshot(root)
    temp=root/'snapshot.tmp'
    temp.write_text(json.dumps(result,allow_nan=False))
    temp.replace(root/'snapshot.json')
    print(len(result['books']),'books',len(result['fills']),'fills')
if __name__=='__main__': build()
