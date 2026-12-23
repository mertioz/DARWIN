"""Exploratory extension. Same seeds; a longer horizon is not a new sample."""
from analyse import runs,avg,store,features,paired,ROOT
from replay import Genome
from exhaustive import verify_temporal
from collections import Counter
import csv
def main():
    matched=0;direct=[];train=[];final=[];tab=[];previous=[]
    for i in range(24):
        base=runs(0,i); none=runs(1,i)
        for e in range(8):
            a=base[5*e+2]['arms'][0]; b=none[5*e+2]['arms'][0]
            assert a['evidence']['naive']==b['evidence']['prediction']
            assert a['table']==b['table'] and a['held']==b['held']
            y=10000-1250*((a['evidence']['naive']^a['table'])&a['held']).bit_count()
            assert y==b['leaders'][6]['ood'][6]
            matched+=1
        direct.append([x[-1]['arms'][0]['leaders'][7]['ood'][7]/100 for x in (base,none)])
        for k,r in enumerate(base[1:6]):
            for side,q in enumerate(r['arms']):
                f=features(q)
                train.append(dict(i=i,side=side,stage=k,**f))
        for side in (0,1):
            q=base[-1]['arms'][side]
            final.append([features(q),side])
        if i>=8: continue
        path=runs('long',i)
        assert base==path[:len(base)]
        seen=set()
        for e,r in enumerate(path[5::5]):
            for side,q in enumerate(r['arms']):
                row=features(q)
                row.update(seed_index=i,side=side,epoch=e,novel=int(q['table'] not in seen))
                tab.append(row)
            seen.add(r['arms'][0]['table'])
    result=dict(matched=matched,prior_general=paired(*zip(*direct)),curves=[],early=[],extended=[],exactloss=[],timing=[])
    for side in (0,1):
        keys=['gen','six','spec','exact','conserved','cost','bits','stale','s1','s4','unique','train','memory']
        result['early'].append([{k:avg(x[k] for x in train if x['stage']==j and x['side']==side) for k in keys} for j in range(5)])
        result['curves'].append([{k:avg(x[k] for x in tab if x['epoch']==j and x['side']==side) for k in keys} for j in range(32)])
        result['extended'].append([{k:avg(x[k] for x in tab if j<=x['epoch']<j+8 and x['side']==side)
                                   for k in keys} for j in [0,8,16,24]])
        first=[];genuine=[];lost=0
        for i in range(8):
            series=[x for x in tab if x['side']==side and x['seed_index']==i]
            first.append(next((j for j,x in enumerate(series) if x['exact']==6),None))
            if first[-1]!=None:lost+=sum(x['exact']!=6 for x in series[first[-1]:])
            genuine.append([x['exact'] for x in series])
        result['exactloss'].append(dict(first=first,lost=lost,paths=genuine))
        result['timing'].append([sum(x['side']==side and x['stage']==j and x['exact']>=4 for x in train) for j in range(5)])
    store('effects.json',result)
    with (ROOT/'results/v2/long.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=tab[0]);writer.writeheader();writer.writerows(tab)
    print(matched,result['prior_general'],result['timing'])
    for side in range(2):
        print('extended',side,result['exactloss'][side]['first'],result['exactloss'][side]['lost'])
if __name__=='__main__':main()
