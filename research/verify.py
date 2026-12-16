"""Independent implementation check, without executing any exported code."""
from pathlib import Path
import gzip
import json
import sys
import time
from collect import ROOT,HOME,PUBLISHED,records,source_dir
from replay import suites,Genome,step_seed,tables,holdout,DEFAULT,proof_suites

def check_arm(arm,decks):
    training,iid,ood=decks
    if arm['audit_seed']!=step_seed(DEFAULT^0x39d80bdd,arm['gen']):
        raise ValueError('Audit seed')
    t=tables(DEFAULT,arm['epoch'])[6]
    if t!=arm['table'] or holdout(t)!=arm['held']:
        raise ValueError('Problem')
    for i,leader in enumerate(arm['leaders']):
        m=Genome(leader['cell']['g'])
        same=[m.score(training)==leader['cell']['train'],
              m.score(iid)==leader['iid'],m.score(ood)==leader['ood'],
              m.score(ood,False)[i]==leader['no_memory']]
        if not all(same):raise ValueError((arm['gen'],i,same))
    return len(arm['leaders'])

def verify(stream,after=0,limit=None):
    n=count=0
    start=time.monotonic()
    for doc in stream:
        if doc['serial']<=after:continue
        if limit is not None and doc['serial']>limit:break
        decks=suites(DEFAULT,doc['arms'][0]['gen'])
        for arm in doc['arms']:
            count+=check_arm(arm,decks)
        n+=1
        if n%25==0:print('Verified',n,count,round(time.monotonic()-start,2),flush=True)
    return dict(records=n,leaders=count,seconds=round(time.monotonic()-start,2),
                through=after+n,seed=DEFAULT)

def main():
    if source_dir()==PUBLISHED:
        result=verify(records(PUBLISHED))
        if result['through']!=json.loads((PUBLISHED/'status.json').read_bytes())['cursor']:
            raise RuntimeError('Published dataset incomplete')
        print('Independent replay complete',result)
        return
    if '--corrected' in sys.argv:
        folder=ROOT/'results/audit-v2'
        def lines():
            with (folder/'native.ndjson').open('rb') as f:
                for line in f: yield json.loads(line)
        result=verify(lines())
        base=folder/'independent.json'
    else:
        folder=HOME
        base=folder/'independent.json'
        prev=json.loads(base.read_text()) if base.exists() else {'through':0,'records':0,'leaders':0,'seconds':0}
        result=verify(records(),prev['through'])
        for k in ('records','leaders','seconds'):result[k]+=prev[k]
    print('Independent replay complete',result)
    base.write_text(json.dumps(result,indent=2)+'\n',encoding='ascii')

if __name__=='__main__':main()
