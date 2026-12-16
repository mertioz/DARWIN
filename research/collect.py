"""Fetch a bounded, point-in-time scientific export through the existing SSH key.
No writes to the Pi. Output contains measurements and program data, never keys.
"""
import argparse
from datetime import datetime,timezone
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'host')]
from client import Client
import schema

HOME=ROOT/'results'/'physical'
PUBLISHED=ROOT/'data'/'physical'

def source_dir():
    """Local measurements override the example, unless explicitly requested."""
    return PUBLISHED if '--published' in sys.argv or not (HOME/'status.json').is_file() else HOME

def write(name,value):
    raw=schema.compact(value)+b'\n'
    path=HOME/name
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_bytes(raw)
    tmp.replace(path)

def batches(folder=HOME):
    return sorted((folder/'milestones').glob('*.ndjson.gz'))

def records(folder=None):
    for path in batches(folder or source_dir()):
        with gzip.open(path,'rt',encoding='ascii') as f:
            for line in f:
                yield json.loads(line)

def collect(deep=False):
    HOME.mkdir(exist_ok=True,parents=True)
    (HOME/'milestones').mkdir(exist_ok=True)
    with Client() as cli:
        info=cli.call('status')
        if not info['online']:
            raise RuntimeError('Observer not connected')
        s=schema.status(info['status'])
        print('Physical',datetime.fromtimestamp(info['now'],timezone.utc).isoformat(),
              'gen',s['gen'],'evals',sum(a['evals'] for a in s['arms']),
              'serial',s['serial'],'seq',s['seq'],'alerts',info['sound']['count'],flush=True)
        if s['serial']<info['cursor']:
            raise RuntimeError('Unexpected cursor')
        write('readings/'+str(info['now'])+'.json',info)
        # Keep the local history separate from the on-board retention policy.
        pages=batches()
        after=int(pages[-1].stem.split('.')[0].split('-')[-1]) if pages else 0
        cutoff=info['cursor']
        while after<cutoff:
            docs=cli.call('records',after=after,limit=min(16,cutoff-after))
            if not docs:
                raise RuntimeError(f'Missing milestone after {after}')
            blob=bytearray()
            first=after+1
            for doc in docs:
                if doc['serial']!=after+1:
                    raise RuntimeError(f"Nonconsecutive archive: {after} to {doc['serial']}")
                schema.record(doc,after+1)
                blob+=schema.compact(doc)+b'\n'
                after+=1
            path=HOME/f'milestones/{first:08}-{after:08}.ndjson.gz'
            compressed=gzip.compress(bytes(blob),compresslevel=5,mtime=0)
            if gzip.decompress(compressed)!=blob:
                raise RuntimeError('Compression failed')
            tmp=path.with_suffix('.tmp')
            tmp.write_bytes(compressed)
            tmp.replace(path)
            if after<cutoff: time.sleep(.28)
        # Summary fetch includes timestamps at the observer, not synthetic timestamps.
        history=[]
        while len(history)<cutoff:
            chunk=cli.call('series',after=len(history),limit=min(512,cutoff-len(history)))
            if not chunk or chunk[0]['serial']!=len(history)+1:
                raise RuntimeError('Summary gap')
            history.extend(chunk)
            time.sleep(.08)
        write('series.json',history)
        for key in ('events','health','backups','discoveries','daily','archive'):
            query={'limit':300} if key=='events' else {'limit':512} if key=='health' else {}
            write(key+'.json',cli.call(key,**query))
        reviews=[]
        while True:
            q={'limit':512}
            if reviews:q['before']=reviews[-1]['serial']
            chunk=cli.call('reviews',**q)
            if reviews and chunk and chunk[0]['serial']>=reviews[-1]['serial']:
                break
            reviews+=chunk
            if len(chunk)<512:break
        write('reviews.json',reviews)
        print('Captured',after,'milestones,',len(reviews),'end-of-cycle checks',flush=True)
        meta=cli.call('backups')
        for item in (meta if deep else meta[:1]):
            if not item['name']==f"{item['seq']}-{item['crc']:08x}.dwn":
                raise ValueError('Snapshot name')
            path=HOME/'snapshots'/item['name']
            path.parent.mkdir(exist_ok=True)
            data=path.read_bytes() if path.exists() else cli.call('snapshot',name=item['name'],raw=True)
            if schema.snapshot(data)['sha256']!=item['sha256']:
                raise ValueError('Snapshot digest')
            if not path.exists():
                path.write_bytes(data)
                time.sleep(.14)
        write('status.json',info)

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--all-backups',action='store_true')
    ns=args.parse_args()
    collect(ns.all_backups)
