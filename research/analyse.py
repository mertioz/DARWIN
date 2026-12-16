"""Frozen analysis for the paired on-device science series and PC controls."""
from pathlib import Path
import csv
import json
import math
from collections import Counter,defaultdict
from datetime import datetime,timezone
import statistics
import numpy as np
from collect import ROOT,HOME,PUBLISHED,source_dir,records
from replay import DEFAULT,tables,holdout
import schema

DATA=ROOT/'results'
INPUTS=ROOT/'data/controls' if source_dir()==PUBLISHED else DATA
STEPS=(1,128,1024,8192,32768)
def load(file):
    return json.loads(Path(file).read_bytes())
def csv_rows(file):
    with open(file,encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def describe(a):
    x=np.array(a,dtype='float64')
    return {'n':len(x),'mean':float(x.mean()),'median':float(np.median(x)),
            'p05':float(np.quantile(x,.05)),'p95':float(np.quantile(x,.95)),
            'min':float(x.min()),'max':float(x.max())}

def bootstrap(diff,block=10,draws=10000):
    """Circular fixed-length blocks, paired point differences, no lane resampling."""
    rng=np.random.default_rng(20261216)
    a=np.asarray(diff,dtype=np.float64)
    n=len(a)
    out=np.empty(draws)
    batch=256
    for i in range(0,draws,batch):
        k=min(batch,draws-i)
        start=rng.integers(0,n,size=(k,math.ceil(n/block)))
        idx=((start[:,:,None]+np.arange(block))%n).reshape(k,-1)[:,:n]
        out[i:i+k]=np.mean(a[idx],axis=1)
    return list(map(float,np.quantile(out,[.025,.975])))

def paired(x,y,block=10):
    a,b=np.array(x,dtype=float),np.array(y,dtype=float)
    assert a.shape==b.shape and a.ndim==1 and len(a)
    d=a-b
    return dict(n=len(d),a=float(a.mean()),b=float(b.mean()),mean=float(d.mean()),median=float(np.median(d)),
                win=int(sum(d>0)),loss=int(sum(d<0)),tie=int(sum(d==0)),ci=bootstrap(d,block))

def comp(rows,metric):
    field=lambda k:[r[k+'_'+metric]/100 for r in rows]
    return paired(field('a'),field('b'))

def plateaux(rows,arm):
    stale=[row[arm+'_stale'] for row in rows]
    return dict(above1536=sum(t>=1536 for t in stale),**describe(stale))

def series_data():
    series=load(source_dir()/'series.json')
    s=load(source_dir()/'status.json')
    assert len(series)==s['cursor']
    grouped=defaultdict(dict)
    for i,row in enumerate(series):
        assert i+1==row['serial'] and schema.expected_gen(i+1)==row['gen']
        assert row['challenge']==tables(DEFAULT,row['epoch'])[6]
        grouped[row['epoch']][row['phase']]=row
    completed=[e for e in sorted(grouped) if e<1024 and all(j in grouped[e] for j in STEPS)]
    seen=set()
    unique=[]
    details=[]
    for e in completed:
        data=grouped[e]
        code=data[32768]['challenge']
        first=code not in seen
        if e>=2 and first:unique.append(e)
        seen.add(code)
        details.append(dict(cycle=e,first=int(first),eligible=int(first and e>=2),table=f'{code:08x}',
                            **{f'{side}_{phase}':data[phase][side+'_novel']/100 for side in ('a','b') for phase in STEPS},
                            **{f'{side}_general':data[32768][side+'_ood']/100 for side in ('a','b')}))
    csv_path=DATA/('published-cycles.csv' if source_dir()==PUBLISHED else 'cycles.csv')
    with csv_path.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=details[0].keys());writer.writeheader();writer.writerows(details)
    assert unique
    # All secondary timepoints below use the same cohort as the primary endpoint.
    stats={}
    for step in STEPS:
        rows=[grouped[e][step] for e in unique]
        stats[str(step)]={key:comp(rows,key) for key in ('novel','ood','specialists')}
    final=[grouped[e][32768] for e in unique]
    final_all=[grouped[e][32768] for e in completed if e>=2]
    arms={}
    for a in ('a','b'):
        arms[a]={}
        for key in ('train','iid','ood','novel','novel_train','ablated','specialists','unique','filled','cost'):
            scale=1 if key in ('unique','filled','cost') else 100
            arms[a][key]=describe([r[a+'_'+key]/scale for r in final])
        arms[a]['stagnation']=plateaux(final,a)
        arms[a]['ablation']=paired([r[a+'_ood']/100 for r in final],[r[a+'_ablated']/100 for r in final])
    final_data=[]
    all_hash=set()
    evidence=[]
    for doc in records():
        nr=doc['serial']
        if nr>len(series): break
        schema.record(doc,nr)
        row=series[nr-1]
        ar=doc['arms']
        assert ar[0]['gen']==row['gen'] and ar[0]['epoch']==row['epoch']
        for k,letter in enumerate(('a','b')):
            for leader in ar[k]['leaders']:
                for t in (0,5,6):
                    assert leader['iid'][t]==leader['cell']['train'][t] and leader['ood'][t]%1250==0
            assert row[letter+'_ood']==ar[k]['leaders'][7]['ood'][7]
            assert row[letter+'_novel']==ar[k]['leaders'][6]['ood'][6]
        if row['phase']!=32768 or row['epoch'] not in unique:
            continue
        final_data.append(ar)
        q=ar[0]['leaders'][7]
        all_hash.add(q['cell']['g'])
        evidence.append((row['epoch'],q['cell']['id'],q['cell']['g']))
    assert len(final_data)==len(unique)
    tasks={}
    for j in range(7):
        tasks[str(j)]={}
        for i,k in enumerate(('a','b')):
            leaders=[a[i]['leaders'] for a in final_data]
            tasks[str(j)][k]=dict(
                general=statistics.mean(l[7]['ood'][j] for l in leaders)/100,
                specialist=statistics.mean(l[j]['ood'][j] for l in leaders)/100,
                no_memory=statistics.mean(l[j]['no_memory'] for l in leaders)/100,
                general_iid=statistics.mean(l[7]['iid'][j] for l in leaders)/100)
    primary=stats['128']['novel']
    diff=[(grouped[e][128]['a_novel']-grouped[e][128]['b_novel'])/100 for e in unique]
    sensitivities={k:bootstrap(diff,k) for k in (3,5,20,40)}
    halves=[comp([grouped[e][128] for e in part],'novel') for part in (unique[:len(unique)//2],unique[len(unique)//2:]) if part]
    overall=dict(repeated_included=comp([grouped[e][128] for e in completed if e>=2],'novel'),
                 end_all=comp(final_all,'ood'),sensitivity=sensitivities,halves=halves)
    return dict(complete=len(completed),distinct=len(seen),first_after_pilot=len(unique),
                repeated=len(completed)-len(seen),last=completed[-1],epochs=stats,primary=primary,
                cohorts=overall,arms=arms,tasks=tasks,
                general_genomes=len(all_hash),controls_before_first=int(min(unique)))

def pc_data():
    reps=csv_rows(INPUTS/'replicates.csv')
    n=len(set(r['seed'] for r in reps))
    assert n==64
    runs={}
    for phase in (128,32768):
        result={}
        for name,left,right in [('heritage','warm','cold'),('evolution','evolution','uniform')]:
            def values(side,key):
                rows=sorted([r for r in reps if r['arm']==side and int(r['phase'])==phase],key=lambda r:int(r['replicate']))
                assert len(rows)==n and len(set(r['seed'] for r in rows))==n
                return [int(r[key])/100 for r in rows]
            result[name]={k:paired(values(left,k),values(right,k),block=1) for k in
                           ('task6','mean_specialists','train','iid','ood','no_memory')}
        runs[str(phase)]=result
    baseline=csv_rows(INPUTS/'conventional.csv')
    controls={}
    for method in sorted(set(r['method'] for r in baseline)):
        by={split:[r for r in baseline if r['method']==method and r['split']==split] for split in ('iid','ood')}
        assert all(len(rows)==64 and len(set(v['seed'] for v in rows))==64 for rows in by.values())
        src=[r for r in reps if r['arm']=='evolution' and int(r['phase'])==32768]
        assert [x['seed'] for x in src]==[y['seed'] for y in by['ood']]
        controls[method]=dict(iid=statistics.mean(int(r['mean']) for r in by['iid'])/100,
                              ood=statistics.mean(int(r['mean']) for r in by['ood'])/100,
                              tasks=[statistics.mean(int(r[f'task{t}']) for r in by['ood'])/100 for t in range(7)],
                              paired=paired([int(r['ood'])/100 for r in src],[int(r['mean'])/100 for r in by['ood']],block=1))
    first=[r for r in baseline if r['method']=='cart32' and r['split']=='ood']
    return dict(n=n,comparisons=runs,baselines=controls,inputs=describe([int(r['n_train']) for r in first]),
                grammar=describe([int(r['grammar_bp'])/100 for r in first]),
                consistent=describe([int(r['consistent']) for r in first]),versions=load(INPUTS/'conventional.json'))

def mechanisms():
    if not (INPUTS/'ablations.csv').exists():
        return {}
    rows=csv_rows(INPUTS/'ablations.csv')
    ref=[r for r in rows if r['variant']=='reference']
    if len(ref)!=64 or len(rows)!=320:
        return {}
    answer={}
    for label in ('reference','no_grafts','no_restart','one_elite','simple'):
        selected=[r for r in rows if r['variant']==label]
        assert [x['seed'] for x in ref]==[x['seed'] for x in selected]
        out={}
        for field in ('ood','mean_specialists','task6','cost','unique','evals'):
            scale=100 if field in ('ood','mean_specialists','task6') else 1
            out[field]=paired([int(x[field])/scale for x in ref],[int(x[field])/scale for x in selected],block=1)
        answer[label]=out
    return answer


def time_series():
    status=load(HOME/'status.json')
    s=status['status']
    health=load(HOME/'health.json')
    frames=load(HOME/'events.json')
    # Prefer the last confirmed restart, not the age of an open SSH session.
    since=status['last_seen']-s['boot_ms']/1000
    points=[p for p in health if p['utc']>since+30 and p['connected'] and p['rate'] is not None and
            p['rate']>0 and p['utc']<=status['last_seen']]
    if not points:points=[p for p in health if p['connected'] and p['rate'] and p['rate']>1000]
    samples={}
    for col in ('rate','rss','avail','cpu','temp'):
        samples[col]=describe([p[col] for p in points])
    total_evals=sum(q['evals'] for q in s['arms'])
    total_births=sum(q['births'] for q in s['arms'])
    if len(points)>1:
        elapsed=points[-1]['utc']-points[0]['utc']
        rate=(points[-1]['evals']-points[0]['evals'])/elapsed
        gens=(points[-1]['gen']-points[0]['gen'])/elapsed
    else:
        elapsed=0;rate=status.get('rate') or 0;gens=0
    before=load(DATA/'recovery-test'/'after.json')['status']
    if s['boots']==before['boots'] and s['boot_ms']>before['boot_ms']:
        elapsed=(s['boot_ms']-before['boot_ms'])/1000
        rate=(total_evals-sum(a['evals'] for a in before['arms']))/elapsed
        gens=(s['gen']-before['gen'])/elapsed
    commission=[json.loads(line) for line in (DATA/'commission.ndjson').read_text().splitlines()]
    v0=commission[0]['data']
    v1=load(DATA/'led-resumed.json')['status']
    v2=load(DATA/'gp18'/'first.json')
    v3=load(DATA/'chime-series'/'first.json')
    by_version=[]
    rev2=load(DATA/'firmware-131'/'first.json')
    for fw,lab in zip(('1.0.0','1.1.0','1.2.0','1.3.0','1.3.1','1.4.0'),[v0,v1,v2,v3,rev2,s]):
        by_version.append(dict(fw=fw,flash=lab['program_bytes'],ram=lab['ram_static'],
                               rate=lab['bench_evals']*1e6/lab['bench_us'],us=lab['bench_us']))
    impact={}
    for label in ('before','after','full','long'):
        src=DATA/f'impact-{label}.ndjson'
        if not src.is_file():continue
        try:
            rows=[json.loads(line) for line in src.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
        except ValueError:
            continue
        if not rows:continue
        dt=rows[-1]['mono']-rows[0]['mono']
        if dt<=0:continue
        info=dict(n=len(rows),start=rows[0]['utc'],end=rows[-1]['utc'],duration=dt,
                  cpu=100*(rows[-1]['lab_cpu_us']-rows[0]['lab_cpu_us'])/(dt*1e6),
                  rss=describe([sum(p[2] for p in r['lab'] if p is not None) for r in rows]),
                  avail=describe([r['MemAvailable'] for r in rows]),
                  temp=describe([r['temp']/1000 for r in rows]),
                  chat_pid=sorted(set(r['chat'][0] for r in rows if r['chat'])),
                  tunnel_pid=sorted(set(r['tunnel'][0] for r in rows if r['tunnel'])))
        for k,expected in [('chat_http',404),('tunnel_http',200)]:
            times=[r[k][1] for r in rows if r[k][0]==expected]
            info[k]=describe(times) if times else None
        impact[label]=info
    discoveries=load(HOME/'discoveries.json')
    checks=load(HOME/'reviews.json')
    return dict(status=status,boot_epoch=since,health=health,first_reading=points[0],last_reading=points[-1],
                evals=total_evals,births=total_births,seconds=elapsed,rate=rate,gens=gens,
                samples=samples,firmware=by_version,impact=impact,
                actions=dict(Counter(r['kind'] for r in frames)),
                discoveries=discoveries,review_counts=dict(Counter(r['outcome'] for r in checks)),
                snapshots=load(HOME/'backups.json'))

def main():
    DATA.mkdir(exist_ok=True)
    report={'series':series_data(),'controls':pc_data(),'components':mechanisms()}
    name='published-analysis.json'
    if source_dir()!=PUBLISHED and (DATA/'recovery-test/after.json').exists():
        report['deployment']=time_series()
        name='analysis.json'
    (DATA/name).write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
    for key in ('novel','ood'):
        print('128',key,report['series']['epochs']['128'][key])
        print('end',key,report['series']['epochs']['32768'][key])
    print('Cycles',report['series']['complete'],'eligible',report['series']['first_after_pilot'])
    if 'deployment' in report:
        print('Rates',report['deployment']['rate'],report['deployment']['gens'])
if __name__=='__main__':main()
