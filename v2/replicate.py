"""Run using the same fixed-width C engine as the Pico, no hardware access."""
from pathlib import Path
import concurrent.futures, gzip, hashlib, json, os, subprocess
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/v2/replicates'
BIN=ROOT/'build/v2'/('lab.exe' if os.name=='nt' else 'lab')
def seed(i):
    return int.from_bytes(hashlib.sha256(f'DARWIN/V2/replication/{i}'.encode()).digest()[:4],'little')
def one(case):
    i,flag=case
    path=OUT/f'{flag}-{i:02}.ndjson.gz'
    cycles=32 if flag=='long' else 8
    run=subprocess.run([BIN,'run',str(seed(i)),str(cycles*32768),str(0 if flag=='long' else flag)],capture_output=True,check=True)
    records=[json.loads(line) for line in run.stdout.splitlines()]
    assert len(records)==1+5*cycles and records[-1]['arms'][0]['gen']==cycles*32768
    if flag=='long':
        with gzip.open(OUT/f'0-{i:02}.ndjson.gz') as f:
            assert [json.loads(row) for row in f]==records[:41]
    path.write_bytes(gzip.compress(run.stdout.replace(b'\r\n',b'\n'),compresslevel=5,mtime=0))
    print(path.name,run.stderr.decode().strip(),flush=True)
def shifts(i):
    exe=BIN.with_name('stress'+BIN.suffix)
    data=subprocess.run([exe,str(seed(i))],capture_output=True,check=True).stdout
    assert len(data.splitlines())==130
    (OUT/f'stress-{i:02}.csv').write_bytes(data.replace(b'\r\n',b'\n'))
if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        import sys
        if '--extra' in sys.argv:
            list(pool.map(one,[(i,k) for k,n in [(1,24),('long',8)] for i in range(n)]))
        elif '--stress-only' not in sys.argv:
            list(pool.map(one,[(i,k) for k,n in [(0,24),(2,8),(4,8),(8,8)] for i in range(n)]))
        if '--extra' not in sys.argv:
            list(pool.map(shifts,range(24)))
