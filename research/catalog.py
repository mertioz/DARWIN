"""Exercise the challenge generator without simulating the passage of time."""
import json
from pathlib import Path
import subprocess
import itertools
from collections import defaultdict,Counter
from collect import ROOT
from replay import DEFAULT,COLS,tables,holdout,depth
from baselines import all_challenges,version_space
from replicates import LAB

def main():
    (ROOT/'results').mkdir(exist_ok=True)
    all_initial=[int(x) for x in all_challenges()]
    h=all_challenges()
    versions=Counter()
    for t in all_initial:
        n,score=version_space(t,holdout(t),h)
        versions[n]+=1
    proc=subprocess.run([str(LAB),'catalog','0','100000'],stdout=subprocess.PIPE,check=True)
    by_depth=defaultdict(list)
    checked=0
    before=Counter()
    for line in proc.stdout.splitlines():
        epoch,d,truth,hidden=line.split(b',')
        e=int(epoch);d=int(d);t=int(truth,16);mask=int(hidden,16)
        assert t.bit_count()==16 and mask.bit_count()==8 and (mask&t).bit_count()==4
        assert depth(e)==d
        by_depth[d].append(t)
        if e<1024:before[t]+=1
        if e<1040 or e%217==0 or e%4096<3:
            assert tables(DEFAULT,e)[6]==t and holdout(t)==mask
            checked+=1
    stats={}
    originals=set(all_initial)
    for d,values in by_depth.items():
        stats[d]=dict(generated=len(values),distinct=len(set(values)),
            distinct_new=len(set(values)-originals),
            unique_first_1000=len(set(values[:1000])),
            all_five_inputs=sum(all((t^(t>>(1<<i)))&~COLS[i] for i in range(5)) for t in values))
    assert not stats[0]['distinct_new']
    info=dict(generated=100000,python_rechecks=checked,first_1024_unique=len(before),
              grammar=len(h),version_counts=dict(versions),stages=stats)
    (ROOT/'results/catalog.json').write_text(json.dumps(info,indent=2)+'\n',encoding='ascii')
    print(info)

if __name__=='__main__':main()
