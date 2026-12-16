"""Accelerated capacity test with the real schema and real compressed payload sizes.
Duplicates are sandbox fixtures only, never measurements of evolutionary progress.
"""
from pathlib import Path
import tempfile
import json
import sys
import time
import hashlib
import zlib
import os

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'host'),str(ROOT/'research')]
from collect import PUBLISHED,records
from storage import Archive,packed,COLS,MAX_PAGES,KEEP_EVENTS,KEEP_METRICS,KEEP_RAW,KEEP_SERIES

def run():
    (ROOT/'build').mkdir(exist_ok=True)
    (ROOT/'results').mkdir(exist_ok=True)
    data=list(packed(item) for _,item in zip(range(150),records(PUBLISHED)))
    assert len(data)==150
    for_base=json.loads((PUBLISHED/'series.json').read_text(encoding='ascii'))[:150]
    N=360000
    with tempfile.TemporaryDirectory(prefix='quota-',dir=ROOT/'build') as root:
        store=Archive(root)
        db=store.db
        peak=0
        # Aged summaries and health samples, then dense recent data. Older
        # raw blobs are represented by their surviving end-of-cycle copies.
        start=time.monotonic()
        def series(i):
            row=for_base[i%len(for_base)]
            return (i,1797400000+i*20,i*6500,i//5,row['phase'],row['challenge'],*[row[k] for k in COLS])
        health=(1797400000,1234567,2477777777,99999999,15,5300,26800,341111,0.2,40.5,48100777216,1)
        for start_at in range(1,N+1,1000):
            with db:
                db.executemany('INSERT INTO series VALUES('+','.join('?'*len(series(1)))+')',
                        (series(i) for i in range(start_at,start_at+1000)))
                if start_at<=KEEP_METRICS:
                    db.executemany('INSERT INTO health VALUES(NULL,?,?,?,?,?,?,?,?,?,?,?,?)',(health for _ in range(1000)))
                if start_at>N-190000:
                    db.executemany('INSERT INTO raw VALUES(?,?,?)',
                        ((i,data[i%150][1],data[i%150][0]) for i in range(start_at,start_at+1000)
                         if i>N-42000 or i%5==1))
            store.latest=start_at+999
            store.maintain()
            peak=max(peak,store.bytes_used())
        counts={t:db.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in
                ('series','raw','finals','health','events')}
        stats=dict(input_summaries=N,counts=counts,peak_bytes=peak,limit=MAX_PAGES*4096,
                   blob_mean=sum(len(x) for x,_ in data)/len(data),integrity=db.execute(
                       'PRAGMA integrity_check').fetchone()[0],duration=round(time.monotonic()-start,3))
        print(stats,flush=True)
        assert counts['raw']<=KEEP_RAW and counts['series']==KEEP_SERIES
        assert counts['health']==KEEP_METRICS and stats['integrity']=='ok'
        assert db.execute('SELECT max(serial) FROM raw').fetchone()[0]==N
        assert peak<MAX_PAGES*4096+32*1024*1024
        store.close()
        (ROOT/'results/retention.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='ascii')

if __name__=='__main__':run()
