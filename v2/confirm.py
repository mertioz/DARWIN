"""Audit a frozen capture without a network or any access credentials."""
from pathlib import Path
import copy,csv,hashlib,gzip,json,os,statistics,subprocess,sys
from analyse import ROOT,R,features,store,avg
from replay import DEFAULT,Genome,suites,replay
from exhaustive import verify_temporal,verify_static
from replicate import BIN
def get(path):
    return json.loads(path.read_bytes())
def pc(*args):
    run=subprocess.run([BIN,*map(str,args)],capture_output=True,check=True)
    return list(map(json.loads,run.stdout.splitlines()))
def normalized(arm):
    a=copy.deepcopy(arm)
    a.pop('evidence')
    for v in a['leaders']:
        c=v['cell']
        for k in ('id','root','donor'):
            if c[k]: c[k]-=64
        c['trail']=[j-64 if j else 0 for j in c['trail']]
    return a
def read(p):
    with gzip.open(p) as fh:
        return [json.loads(s) for s in fh]
def audit(path,deep):
    raw=read(path/'records.ndjson.gz')
    status=get(path/'status.json')
    s=status['status']
    assert status['cursor']==len(raw)==s['serial']
    assert all(x['serial']==i+1 for i,x in enumerate(raw))
    last=raw[-1]['arms'][0]['gen']
    assert last<=s['gen']
    earlier=read(next((ROOT/'data/physical/milestones').glob('*.gz')))
    assert len(raw)<=len(earlier)
    for x,y in zip(raw,earlier):
        assert normalized(x['arms'][1])==y['arms'][0],x['serial']
    assert pc('run',DEFAULT,last)==raw
    before=get(path.parent/'paused.json')['status']
    restart=get(path.parent/'boot.json')
    assert all(before[k]==restart[k] for k in ('gen','seq','crc','paused','serial','arms','bench_crc','active_us'))
    assert restart['boots']==before['boots']+1
    a,b=[next(path.parent.glob(str(i)+'-*.dwn')) for i in [2,3]]
    assert a.read_bytes()[312:]==b.read_bytes()[312:]
    assert pc('resume',a,last-before['gen'])==raw[before['serial']:]
    for meta in get(path/'backups.json'):
        p=path/meta['name']
        assert hashlib.sha256(p.read_bytes()).hexdigest()==meta['sha256']
        pc('verify',p)
    for export in get(path/'discoveries.json'): replay(export)
    if deep:
        for record in raw:
            train,iid,ood=suites(DEFAULT,record['arms'][0]['gen'])
            for arm in record['arms']:
                for k,v in enumerate(arm['leaders']):
                    model=Genome(v['cell']['g'])
                    assert model.score(train)==v['cell']['train']
                    assert model.score(iid)==v['iid']
                    assert model.score(ood)==v['ood']
                    assert model.score(ood,False)[k]==v['no_memory']
    totals=[x+y for x,y in zip(s['engine_us'],before['engine_us'])]
    cycles=[];known=set();examples=[]
    for epoch,doc in enumerate(raw[5::5]):
        early=raw[2+5*epoch]['arms']
        a,b=doc['arms']
        assert a['gen']==(epoch+1)*32768 and early[0]['gen']==epoch*32768+128
        line=dict(epoch=epoch,novel=a['table'] not in known,challenge=a['table'])
        known.add(a['table'])
        for arm,prefix in enumerate('ab'):
            part=doc['arms'][arm]; x=features(part)
            line.update({prefix+'_'+k:v for k,v in x.items()})
            line[prefix+'_early']=early[arm]['leaders'][6]['ood'][6]/100
            line[prefix+'_early_id']=early[arm]['leaders'][6]['cell']['id']
            for task in range(1,5):
                c=part['leaders'][task]['cell']
                result=verify_temporal(Genome(c['g']),task,4)
                examples.append(dict(epoch=epoch,arm=arm,task=task,id=c['id'],genome=c['g'],**result))
        cycles.append(line)
    with (path/'cycles.csv').open('w',newline='',encoding='ascii') as f:
        out=csv.DictWriter(f,fieldnames=cycles[0]);out.writeheader();out.writerows(cycles)
    summary=dict(deep=deep,n=len(raw),replayed=len(raw)*16,after_restart=len(raw)-before['serial'],matched_v1=len(raw),
                 cycles=cycles,clocks=totals,discovery=len(get(path/'discoveries.json')),observed=last,
                 mean=[avg(x[p+'_gen'] for x in cycles) for p in 'ab'],examples=examples)
    store(path.relative_to(R)/'evidence.json',summary)
    print(len(raw),'records matched C, V1 and restart, deep audit',deep,'cycles',len(cycles),summary['mean'],totals)
if __name__=='__main__':audit(R/'physical'/('cut' if '--cut' in sys.argv else 'interim'),'--deep' in sys.argv)
