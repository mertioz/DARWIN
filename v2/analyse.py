"""Descriptive, paired by independent seed. No pooling episodes as replicates."""
from pathlib import Path
import collections,csv,gzip,json,sys,statistics,random
from replicate import seed,OUT,ROOT
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'research')]
from replay import Genome,tables,holdout
from exhaustive import verify_temporal,verify_static
from functools import lru_cache

R=OUT.parent
avg=statistics.mean
def store(name,x):
    (R/name).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n','utf8')
def runs(flag,i):
    with gzip.open(OUT/f'{flag}-{i:02}.ndjson.gz') as f:
        return [json.loads(row) for row in f]
def paired(x,y):
    d=[i-j for i,j in zip(x,y)]
    rng=random.Random(20261217)
    m=sorted(sum(rng.choices(d,k=len(d)))/len(d) for _ in range(10000))
    return dict(n=len(d),a=avg(x),b=avg(y),diff=avg(d),median=statistics.median(d),
                ci=[m[249],m[9749]],wins=sum(t>0 for t in d),losses=sum(t<0 for t in d))
@lru_cache(maxsize=16384)
def exact(code,t):
    g=Genome(code)
    if t in (0,5):return verify_static(g,t,tables(1,0)[t])['pass_all']
    return verify_temporal(g,t,4)['pass_all']
def features(a):
    leaders=a['leaders']; g=leaders[-1]; c=g['cell']
    spec=[v['ood'][j]/100 for j,v in enumerate(leaders[:7])]
    base=[v/100 for v in g['ood']]
    match=100-12.5*((a['evidence']['naive']^a['table'])&a['held']).bit_count()
    return dict(gen=base[-1],six=avg(base[:6]),spec=avg(spec[:6]),transfer=spec[6],
                naive=match,memory=base[-1]-g['no_memory']/100,train=g['cell']['train'][7]/100,
                exact=sum(exact(leaders[j]['cell']['g'],j) for j in range(6)),
                conserved=sum(exact(c['g'],j) for j in range(6)),
                cost=c['cost'],bits=c['reg'].bit_count(),links=a['evidence']['links'],
                linked=int(c['birth']==12),complete=int(a['evidence']['mask']==127),
                unique=a['unique'],stale=a['stale'],evals=a['evals'],
                **{f's{j}':v for j,v in enumerate(spec)},**{f'g{j}':v for j,v in enumerate(base[:7])})
def losses(xs,field):
    # First crossing followed by any subthreshold result. Count once per skill.
    learnt=lost=retained=opportunities=0
    for j in range(6):
        ok=[x[field+str(j)]>=(70 if j==3 else 99) for x in xs]
        if any(ok): learnt+=1
        if any(ok[:-1]):
            opportunities+=1
            if not all(ok[ok.index(True):]):lost+=1
            if ok[-1]:retained+=1
    return dict(learnt=learnt,lost=lost,opportunities=opportunities,retained=retained)
def run():
    data={};allrows=[];cases=[]
    for flag,n in [(0,24),(2,8),(4,8),(8,8)]:
        for i in range(n):
            docs=runs(flag,i)
            assert all(d['serial']==j+1 for j,d in enumerate(docs))
            points=[[],[]]; unseen=set()
            for e in range(8):
                row=docs[5*e+2]; end=docs[5*e+5]
                a,b=row['arms']
                assert a['gen']==e*32768+128 and a['table']==b['table']==tables(seed(i),e)[6]
                assert a['held']==holdout(a['table'])
                assert a['evidence']['prediction']&~a['held']==a['table']&~a['held']
                assert a['leaders'][6]['ood'][6]==1250*(8-((a['evidence']['prediction']^a['table'])&a['held']).bit_count())
                if not flag and e>=2 and a['table'] not in unseen:
                    cases.append((i,e,a['leaders'][6]['ood'][6]/100,b['leaders'][6]['ood'][6]/100,
                                  100-12.5*((a['evidence']['naive']^a['table'])&a['held']).bit_count()))
                unseen.add(a['table'])
                for side,arm in enumerate(end['arms']):
                    if side and flag:
                        assert arm==runs_cache[i][5*e+5]['arms'][side]
                        continue
                    x=features(arm)
                    assert e==arm['epoch'] and arm['gen']==(e+1)*32768
                    x['early']=row['arms'][side]['leaders'][6]['ood'][6]/100
                    points[side].append(x)
                    allrows.append(dict(flag=flag,i=i,seed=seed(i),arm=side,epoch=e,**x))
            data[flag,i]=points
            if flag==0:runs_cache[i]=docs
    with (R/'cycles.csv').open('w',newline='',encoding='ascii') as f:
        w=csv.DictWriter(f,fieldnames=allrows[0]);w.writeheader();w.writerows(allrows)
    with (R/'transfer.csv').open('w',newline='',encoding='ascii') as f:
        w=csv.writer(f);w.writerow(['replicate','epoch','v2','v1','without_prior']);w.writerows(cases)
    values=[[avg(z[k] for z in cases if z[0]==i) for i in range(24)] for k in (2,3,4)]
    out=dict(transfer=paired(values[0],values[1]),history=paired(values[0],values[2]),n=len(cases),
             correct=[sum(t[k]==100 for t in cases) for k in (2,3,4)],cycles=[],losses=[],ablation={})
    for side in range(2):
        series=[data[0,i][side] for i in range(24)]
        out['cycles'].append([{k:avg(row[e][k] for row in series) for k in series[0][0]} for e in range(8)])
        out['losses'].append({t:dict(sum((collections.Counter(losses(x,t)) for x in series),collections.Counter())) for t in 'sg'})
    def dist(flag,side,k,t=7,n=24):
        return [data[flag,i][side][t][k] for i in range(n)]
    keys=['gen','six','spec','memory','exact','conserved','cost','bits','stale','unique','s1','s3','s4']
    out['final']={k:paired(dist(0,0,k),dist(0,1,k)) for k in keys}
    out['progress']={k:paired(dist(0,0,k),dist(0,0,k,0)) for k in ('gen','spec','six','exact','conserved')}
    for flag in (2,4,8):
        out['ablation'][flag]={k:paired(dist(0,0,k,7,8),dist(flag,0,k,7,8)) for k in ('gen','spec','exact','s1','s4')}
    for k in range(6):
        out.setdefault('certified',[]).append([sum(exact(runs_cache[i][-1]['arms'][side]['leaders'][k]['cell']['g'],k)
                                                       for i in range(24)) for side in range(2)])
    out['linked']=sum(r['linked'] for r in allrows if not r['flag'] and not r['arm'])
    out['complete']=sum(r['complete'] for r in allrows if not r['flag'] and not r['arm'])
    out['losses_by_task']=[]
    for side in range(2):
        result=[]
        for t in range(6):
            states=[[exact(x['arms'][side]['leaders'][t]['cell']['g'],t) for x in runs_cache[i][5::5]] for i in range(24)]
            result.append([sum(any(z[:-1]) for z in states),sum(any(z) and not all(z[z.index(True):]) for z in states)])
        out['losses_by_task'].append(result)
    store('analysis.json',out)
    print(out['transfer'],out['history'],out['final']['gen'],out['losses'])
def stress():
    rows=[];d=[]
    for i in range(24):
        with (OUT/f'stress-{i:02}.csv').open() as f:
            for z in csv.reader(f):
                x=list(map(int,z[1:]))
                assert x[0]==seed(i)
                (d if z[0]=='D' else rows).append(x)
    assert len(rows)==3072 and len(d)==48
    obj={'duet':[],'shift':[]}
    for side in range(2):
        s=[x for x in d if x[1]==side]
        ok=[x for x in s if x[2]]
        obj['duet'].append(dict(n=len(ok),all=len(s),scores=[avg(x[j] for x in ok)/100 if ok else None for j in range(6,13)],
                                adapt=[avg(x[j] for x in s)/100 for j in [11,12]],scored=sum(x[5] for x in ok),
                                cost=avg(x[3]+x[4] for x in ok) if ok else None))
    for k in range(4):
        values=[[avg(z[j] for z in rows if z[0]==seed(i) and z[1]==k)/100 for i in range(24)] for j in [5,6,7]]
        obj['shift'].append(dict(baseline=paired(values[1],values[2]),history=paired(values[1],values[0])))
    store('stress.json',obj)
    print(obj['duet'])
runs_cache={}
if __name__=='__main__':
    run()
    stress()
