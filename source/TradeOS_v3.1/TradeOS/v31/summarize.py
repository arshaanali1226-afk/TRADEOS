from .ranges import *
r=pd.read_csv(OUT/'results.csv')
h=r[r.panel=='hourly']
p=r[r.panel!='hourly']
def summarize(p,keys):
    return p.groupby(keys).agg(assets=('asset','size'),positive=('ret_pct',lambda x:(x>0).sum()),median=('ret_pct','median'),mean=('ret_pct','mean'),trades=('n','sum'),median_dd=('dd_pct','median')).reset_index()
s=summarize(p,['period','rule','case'])
z=summarize(p,['period','panel','rule','case'])
s.to_csv(OUT/'breadth.csv',index=False)
z.to_csv(OUT/'panels.csv',index=False)
if __name__=='__main__':
    print(h.query('period=="test" and case=="base"')[['rule','n','win_pct','ret_pct','pf','dd_pct']].round(2))
    print(h.query('case=="base"').pivot(index='rule',columns='period',values='ret_pct').round(2))
    print(s.query('case=="base"').round(2).to_string(index=False))
    print(s.query('period=="later"').pivot(index='rule',columns='case',values='median').round(2))
