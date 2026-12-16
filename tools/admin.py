"""SSH-only command-line client. The bearer key stays off the command line."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shlex
import sys
from urllib.parse import urlencode
from pi import ssh,ROOT

REMOTE=r'''
from pathlib import Path
import sys,urllib.request,urllib.error
route=sys.argv[1]
key=Path('/opt/darwin/access.key').read_text('ascii').strip()
method='POST' if route in {'pause','resume','save'} or route.startswith('sound-') else 'GET'
r=urllib.request.Request('http://127.0.0.1:18635/api/'+route,method=method,headers={'Authorization':'Bearer '+key})
try:
    with urllib.request.urlopen(r,timeout=20) as res: sys.stdout.buffer.write(res.read())
except urllib.error.HTTPError as e:
    sys.stdout.buffer.write(e.read())
'''

def api(op,**params):
    if op not in ('status','pause','resume','save','live','record','records','series','archive','health',
                  'events','backups','snapshot','daily','discoveries','reviews','sound-on','sound-off',
                  'sound-stop','sound-quiet','sound-standard','sound-strong'):
        raise ValueError('Unknown action')
    route=op+('?' + urlencode(params) if params else '')
    out=ssh('nice -n 17 python3 - '+shlex.quote(route),REMOTE.encode(),timeout=30)
    if op=='snapshot' and out[:1]!=b'{':
        return out
    doc=json.loads(out)
    if isinstance(doc,dict) and doc.get('error'):
        raise RuntimeError(doc['error'])
    return doc

def backup(outdir,seq=None):
    opts=api('backups')
    if not opts:
        raise RuntimeError('No verified backups')
    meta=opts[0] if seq is None else next(m for m in opts if m['seq']==seq)
    if not re.fullmatch(r'[0-9]+-[0-9a-f]{8}\.dwn',meta['name']):
        raise ValueError('Snapshot name')
    raw=api('snapshot',name=meta['name'])
    if len(raw)!=meta['bytes'] or hashlib.sha256(raw).hexdigest()!=meta['sha256']:
        raise ValueError('Corrupt snapshot')
    outdir.mkdir(parents=True,exist_ok=True)
    file=outdir/meta['name']
    if file.exists() and file.read_bytes()!=raw:
        raise ValueError('Different backup in local directory')
    file.write_bytes(raw)
    return meta

def main():
    p=argparse.ArgumentParser()
    p.add_argument('op',choices=['status','pause','resume','save','live','record','records','series','archive',
                                 'health','events','backups','backup','daily','discoveries','reviews',
                                 'sound-on','sound-off','sound-stop','sound-quiet','sound-standard','sound-strong'])
    for name in ('limit','serial','phase','before','after','seq'):
        p.add_argument('--'+name,type=int)
    args=vars(p.parse_args())
    op=args.pop('op')
    if op=='backup':
        doc=backup(ROOT/'private/backups',args.get('seq'))
    else:
        doc=api(op,**{k:v for k,v in args.items() if v is not None})
    print(json.dumps(doc,ensure_ascii=True,separators=(',',':')))

if __name__=='__main__':
    main()
