"""Lightweight verification of the extracted DARWIN V2 bundle, offline."""
from pathlib import Path
import gzip,hashlib,json,sys,statistics,struct,zlib
HERE=Path(__file__).resolve().parent
BASE=HERE if (HERE/'SHA256SUMS').exists() else HERE.parent
sys.path.insert(0,str(BASE/'tools'))
from replay import Genome
def verify():
    if not __debug__: raise RuntimeError('Run without -O')
    files=(BASE/'SHA256SUMS').read_text('utf8').splitlines()
    for line in files:
        expected,name=line.split('  ',1)
        path=(BASE/name).resolve()
        assert path.is_relative_to(BASE) and path.is_file()
        assert hashlib.sha256(path.read_bytes()).hexdigest()==expected,name
    r=BASE/'results/v2'; cut=r/'physical/cut'
    def read(p):return json.loads(p.read_bytes())
    status=read(cut/'status.json')
    with gzip.open(cut/'records.ndjson.gz') as f:raw=list(map(json.loads,f))
    assert len(raw)==status['cursor']==44 and all(x['serial']==j+1 for j,x in enumerate(raw))
    assert status['errors']==status['gaps']==0 and status['status']['version']==131072
    for m in read(cut/'backups.json'):
        state=(cut/m['name']).read_bytes()
        assert len(state)==100456 and hashlib.sha256(state).hexdigest()==m['sha256']
        magic,v,n,crc,seq,gen,header=struct.unpack_from('<IIIIQQI',state)
        assert (magic,v,n)==(0x44575231,131072,100200) and seq==m['seq'] and gen==m['gen']
        assert zlib.crc32(state[256:])==crc==m['crc'] and zlib.crc32(state[:32])==header
    assert (cut/'2-2c8763e6.dwn').read_bytes()[312:]==(cut/'3-aebf9975.dwn').read_bytes()[312:]
    last=read(r/'exit/last.json')['status']
    m=next(v for v in read(r/'exit/backups.json') if v['seq']==5)
    blob=(r/'exit'/m['name']).read_bytes()
    assert last['slot']==0 and last['seq']==5 and last['gen']>m['gen']
    assert zlib.crc32(blob[256:])==last['crc']==m['crc'] and hashlib.sha256(blob).hexdigest()==m['sha256']
    q=raw[10]['arms'][0]['leaders'][1]
    assert q['cell']['id']==7325063
    g=Genome(q['cell']['g']);state=[0]*4
    for x in ('00100','11100','00000'):
        answer,state=g.step(1,[int(b) for b in x],state)
    assert answer==0
    results=read(r/'analysis.json'); scores=[]
    def series(k,i):
        with gzip.open(r/f'replicates/{k}-{i:02}.ndjson.gz') as f:return list(map(json.loads,f))
    for i in range(24):
        seen=set();points=[];original=series(0,i);prior=series(1,i)
        assert len(original)==len(prior)==41
        if i<8:assert original==series('long',i)[:41]
        for j in range(8):
            a,b=original[5*j+2]['arms']; c=prior[5*j+2]['arms'][0]
            assert a['gen']==j*32768+128 and a['table']==b['table']==c['table']
            assert a['evidence']['naive']==c['evidence']['prediction']
            if j>=2 and a['table'] not in seen:
                points.append([z['leaders'][6]['ood'][6]/100 for z in [a,b,c]])
            seen.add(a['table'])
        scores.append([statistics.mean(v) for v in zip(*points)])
    means=[statistics.mean(z) for z in zip(*scores)]
    assert means==[results['transfer']['a'],results['transfer']['b'],results['history']['b']]
    print('OK',len(files),'SHA256,',len(raw),'physical records, 5 images, 24 paired seeds')
    print('Transfer V2, V1, V2 without history',means)
if __name__=='__main__':verify()
