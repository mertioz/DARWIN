"""Accelerated *PC only* integrity exercise with a different seed. No hardware I/O.
Outputs exactly one compact row per cycle. No elapsed time is imputed to the Pico."""
import time
import json
import csv
import subprocess
import datetime
from pathlib import Path
from collect import ROOT,schema
from replicates import LAB
from replay import tables,depth,holdout

SEED=0xc6154713
CYCLES=4100
def run():
    work=ROOT/'results'/'long-native'
    work.mkdir(parents=True,exist_ok=True)
    t0=time.monotonic()
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    end=CYCLES*32768
    args=[str(LAB),'run',str(SEED),str(end)]
    flags=getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0)
    with (work/'run.log').open('wb') as stderr,(work/'cycles.csv').open('w',newline='',encoding='ascii') as f:
        p=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=stderr,creationflags=flags)
        writer=csv.writer(f)
        writer.writerow(['epoch','depth_budget','truth','early_a','early_b','end_a','end_b',
                         'mean_a','mean_b','evals_a','evals_b','grafts_a','grafts_b'])
        count=0
        early=None
        last=[0,0]
        try:
            for frame in p.stdout:
                count+=1
                item=schema.record(json.loads(frame),count)
                a,b=item['arms']
                generation=a['gen']
                epoch=a['epoch']
                phase=generation-epoch*32768
                if phase in (1,32768):
                    challenge=tables(SEED,epoch)[6]
                    assert challenge==a['table'] and holdout(challenge)==a['held']
                for j,arm in enumerate((a,b)):
                    assert arm['evals']>last[j]
                    last[j]=arm['evals']
                    for leader in arm['leaders']:
                        for task in (0,5,6):
                            assert leader['ood'][task]%1250==0
                            assert leader['cell']['train'][task]==leader['iid'][task]
                if phase==128:
                    early=[r['leaders'][6]['ood'][6] for r in (a,b)]
                if phase==32768:
                    assert early
                    writer.writerow([epoch,depth(epoch),f"{challenge:08x}",*early,
                                    *[r['leaders'][6]['ood'][6] for r in (a,b)],
                                    *[r['leaders'][7]['ood'][7] for r in (a,b)],*last,a['grafts'],b['grafts']])
                    early=None
                    if (epoch+1)%100==0 or epoch+1==CYCLES:
                        f.flush()
                        print('PC stress',epoch+1,CYCLES,round(time.monotonic()-t0),'s',flush=True)
            assert p.wait(timeout=30)==0 and count==1+5*CYCLES and generation==end
        finally:
            if p.poll() is None:p.terminate();p.wait()
    summary=dict(physical=False,cycles=CYCLES,seed=SEED,gen=end,evaluations=sum(last),
                 births=2*(end*8+CYCLES*32),records=count,started=now,
                 elapsed_seconds=round(time.monotonic()-t0,2),
                 version='1.4.0',checks='all records, all table masks, all static scores, all identities')
    (work/'verified.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='ascii')
    print(summary)
if __name__=='__main__':run()
