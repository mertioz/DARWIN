"""Post hoc component ablations. Not a new firmware or an intervention on the Pi."""
from pathlib import Path
import csv
import gzip
import json
import os
import subprocess
import time
import hashlib
from replicates import ROOT,N,seed,scores

VARIANTS={'reference':0,'no_grafts':1,'no_restart':2,'one_elite':4,'simple':7}

def build():
    source=(ROOT/'core/evolution.c').read_text('utf-8')
    edits=[
        ('#include "darwin.h"','#include "darwin.h"\nextern unsigned research_switches;'),
        ('if (!better(c,s->cell+k,focus))', 'if (research_switches & 4u) k=focus*WIDTH;\n    if (!better(c,s->cell+k,focus))'),
        ('bool stuck=idle>=1536;', 'bool stuck=!(research_switches & 2u) && idle>=1536;'),
        ('vary(&who,donor,&s->rng,burst);','vary(&who,(research_switches & 1u) ? NULL : donor,&s->rng,burst);')]
    for a,b in edits:
        assert source.count(a)==1
        source=source.replace(a,b)
    out=ROOT/'build/ablations'
    out.mkdir(exist_ok=True,parents=True)
    (out/'evolution.c').write_text(source,encoding='utf-8',newline='\n')
    compiler=(ROOT/'.tools/llvm/llvm-mingw-20261215-ucrt-x86_64/bin/clang.exe'
              if os.name=='nt' else os.getenv('CC','cc'))
    exe=out/('ablate.exe' if os.name=='nt' else 'ablate')
    subprocess.run([str(compiler),'-Icore','-O3','-Wall','-Wextra','-Werror','-std=c11',
                    'core/state.c','core/vm.c','core/tasks.c','core/report.c','build/ablations/evolution.c',
                    'research/ablation_main.c','-o',str(exe)],cwd=ROOT,check=True)
    return exe,hashlib.sha256(source.encode()).hexdigest()

def run():
    t0=time.monotonic()
    exe,digest=build()
    out=ROOT/'results/ablations'
    out.mkdir(exist_ok=True)
    rows=[]
    for i in range(N):
        pair=json.loads(gzip.decompress((ROOT/f'results/replicates/trial_{i:02}.json.gz').read_bytes()))
        home=out/f'ablation_{i:02}.json.gz'
        if not home.exists():
            trial={}
            for name,flags in VARIANTS.items():
                res=subprocess.run([str(exe),str(seed(i)),str(flags)],stdout=subprocess.PIPE,timeout=90,check=True,
                    creationflags=getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0))
                trial[name]=json.loads(res.stdout)['arms'][0]
            assert trial['reference']==pair['evolution'][-6]['arms'][0]
            assert not trial['no_grafts']['grafts'] and not trial['no_restart']['restarts']
            assert trial['one_elite']['filled']==8
            home.write_bytes(gzip.compress(json.dumps(trial,separators=(',',':')).encode(),mtime=0))
        data=json.loads(gzip.decompress(home.read_bytes()))
        assert data['reference']==pair['evolution'][5]['arms'][0]
        for name,value in data.items():
            rows.append(dict(replicate=i,seed=seed(i),variant=name,**scores(value)))
        if (i+1)%8==0:print('Ablations',i+1,'of',N,round(time.monotonic()-t0,1),flush=True)
    with (ROOT/'results/ablations.csv').open('w',newline='',encoding='ascii') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
    (ROOT/'results/ablations.json').write_text(json.dumps({'n':N,'variants':VARIANTS,
            'variant_source_sha256':digest,'seconds':round(time.monotonic()-t0,2)},indent=2)+'\n',encoding='ascii')

if __name__=='__main__':run()
