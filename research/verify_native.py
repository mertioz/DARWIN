"""Check every exported milestone against the compiled reference. An incremental
run resumes from a verified checkpoint no later than its last matching generation."""
import json
from pathlib import Path
import subprocess
import sys
import time
from collect import HOME,PUBLISHED,records,schema,source_dir
from replicates import LAB

def verify(full=False):
    source=source_dir()
    full=full or source==PUBLISHED
    target=HOME/'native-validation.json'
    older=json.loads(target.read_text()) if target.exists() and not full else {'through':0,'seconds':0,'segments':[]}
    end=json.loads((source/'status.json').read_text())['cursor']
    oldgen=schema.expected_gen(older['through']) if older['through'] else -1
    if end<=older['through']:
        return older
    n=schema.expected_gen(end)
    options=[]
    if not full and oldgen>=0:
        for path in (HOME/'snapshots').glob('*.dwn'):
            header=schema.snapshot(path.read_bytes())
            if header['gen']<=oldgen:
                options.append((header['gen'],header['seq'],path))
    if options:
        start,seq,checkpoint=max(options)
        args=['resume',str(checkpoint),str(n-start)]
    else:
        start=-1
        seq=0
        args=['run',str(schema.SEED),str(n)]
    print('Verifying',start,'to',n,'from slot sequence',seq,flush=True)
    t0=time.monotonic()
    process=subprocess.Popen([str(LAB),*args],stdout=subprocess.PIPE,creationflags=getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0))
    checked=0
    try:
        for actual in records(source):
            i=actual['serial']
            if i>end:break
            if actual['arms'][0]['gen']<=start:continue
            expected=json.loads(process.stdout.readline())
            if actual!=expected:
                print('Divergent milestone',i)
                for k in range(2):
                    print('Branch',k,[field for field in expected['arms'][k] if actual['arms'][k][field]!=expected['arms'][k][field]])
                raise RuntimeError('Hardware and native results differ')
            checked+=1
        if process.stdout.read() or process.wait(timeout=15)!=0 or i!=end:
            raise RuntimeError('Incomplete native run')
    finally:
        if process.poll() is None:process.terminate();process.wait()
    elapsed=round(time.monotonic()-t0,2)
    result={'through':end,'generation':n,'seconds':round(older['seconds']+elapsed,2),
            'segments':older['segments']+[dict(start_gen=start,checkpoint=seq,end_gen=n,seconds=elapsed,checked=checked)]}
    if source!=PUBLISHED:
        target.write_text(json.dumps(result,indent=2)+'\n',encoding='ascii')
    return result
if __name__=='__main__':
    print(verify('--full' in sys.argv))
