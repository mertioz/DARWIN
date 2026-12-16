"""Independent native runs. Paired budgets, deterministic seed schedule, one process at a time."""
from pathlib import Path
import csv
import gzip
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'build/host'/('lab.exe' if os.name=='nt' else 'lab')
N=64
PHASES=(1,128,1024,8192,32768)
def seed(i):
    return int.from_bytes(hashlib.sha256(f'DARWIN/1/replicate/{i}'.encode('ascii')).digest()[:4],'little')

def run(kind,seed,n):
    proc=subprocess.run([str(LAB),kind,str(seed),str(n)],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        timeout=120,creationflags=getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0))
    return [json.loads(row) for row in proc.stdout.splitlines()]

def scores(a):
    general=a['leaders'][7]
    spec=[a['leaders'][i]['ood'][i] for i in range(7)]
    return dict(gen=a['gen'],table=a['table'],held=a['held'],evals=a['evals'],
        unique=a['unique'],filled=a['filled'],grafts=a['grafts'],stale=a['stale'],
        **{f'task{t}':v for t,v in enumerate(spec)},mean_specialists=(sum(spec)+3)//7,
        train=general['cell']['train'][7],iid=general['iid'][7],ood=general['ood'][7],
        cost=general['cell']['cost'],no_memory=general['no_memory'])

def main():
    home=ROOT/'results'/'replicates'
    home.mkdir(exist_ok=True,parents=True)
    t0=time.monotonic()
    rows=[]
    for i in range(N):
        path=home/f'trial_{i:02}.json.gz'
        if not path.exists():
            a=run('run',seed(i),65536)
            b=run('random',seed(i),32768)
            assert len(a)==11 and len(b)==6
            assert all(x['arms'][1]==y['arms'][1] for x,y in zip(a,b))
            assert all(x['arms'][0]['leaders'][7]['ood']==x['arms'][1]['leaders'][7]['ood'] for x in a[:6])
            assert all(x['arms'][0]['table']==x['arms'][1]['table'] for x in a)
            data={'replicate':i,'seed':seed(i),'evolution':a,'random':b}
            blob=json.dumps(data,separators=(',',':')).encode('ascii')
            path.write_bytes(gzip.compress(blob,compresslevel=5,mtime=0))
        data=json.loads(gzip.decompress(path.read_bytes()))
        assert data['seed']==seed(i)
        for label,key,offset,side in (('uniform','random',1,0),('evolution','evolution',1,1),
                                      ('warm','evolution',6,0),('cold','evolution',6,1)):
            for phase,d in zip(PHASES,data[key][offset:offset+5]):
                profile=scores(d['arms'][side])
                assert (profile['gen']-1)%32768+1==phase
                rows.append(dict(replicate=i,seed=seed(i),arm=label,phase=phase,**profile))
        if (i+1)%8==0:
            print(i+1,N,round(time.monotonic()-t0,2),'seconds',flush=True)
    with (ROOT/'results/replicates.csv').open('w',newline='',encoding='ascii') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

if __name__=='__main__':
    main()
