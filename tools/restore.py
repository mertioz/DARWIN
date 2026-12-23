"""Inspect a .dwn backup, or restore one inactive slot under operator control.
With no --apply argument this only reads local files. Never writes code.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct
import subprocess
import sys
import time
import zlib
from pi import ROOT,NATIVE,send,ssh
from client import Client
from upgrade import wait_status
sys.path.insert(0,str(ROOT/'host'))
import schema

def inspect(path):
    if path.stat().st_size!=schema.SIZE+256:
        raise ValueError('Wrong file length')
    meta=schema.snapshot(path.read_bytes())
    if path.read_bytes()[256+52:256+56] not in (b'\0\0\0\0',b'\2\0\0\0'):
        raise ValueError('Unknown audit revision')
    program=NATIVE
    if not program.exists():
        program=ROOT/'output/bin/lab.exe'
    subprocess.run([str(program),'verify',str(path)],check=True)
    return meta

def prepare(data,sequence,boots):
    info=schema.snapshot(data)
    if not 0<sequence<(1<<63)-1 or not 1<=boots<0xffffffff:raise ValueError('Bad counters')
    raw=bytearray(data)
    # Laboratory layout is locked by version 65537. Preserve genealogy,
    # populations, clocks and PRNG states. Restore in the paused state.
    struct.pack_into('<Q',raw,256+16,sequence)
    struct.pack_into('<I',raw,256+40,boots)
    struct.pack_into('<I',raw,256+48,1)
    struct.pack_into('<I',raw,12,zlib.crc32(raw[256:]))
    struct.pack_into('<Q',raw,16,sequence)
    struct.pack_into('<I',raw,32,zlib.crc32(raw[:32]))
    meta=schema.snapshot(raw)
    if info['gen']!=meta['gen'] or meta['seq']!=sequence:
        raise ValueError('Incorrect prepared state')
    return bytes(raw)

def execute(file,expected):
    info=inspect(file)
    if info['sha256']!=expected:
        raise ValueError('Wrong SHA-256, stopped')
    with Client() as c:
        pre=c.call('status')
        if not pre['online'] or pre['status'].get('audit_revision')!=2 or pre['status'].get('version')!=65537:
            raise RuntimeError('An online board with audit revision 2 is required')
        if not pre['status']['paused']:
            if not c.call('pause',post=True).get('ok'):
                raise RuntimeError('Could not pause')
        ctx=wait_status(c,lambda x:x['online'] and x['status']['paused'] and not x['archive_fault'])
        s=ctx['status']
        backup=next(m for m in c.call('backups') if m['seq']==s['seq'] and m['crc']==s['crc'])
        current=c.call('snapshot',name=backup['name'],raw=True)
        if schema.snapshot(current)['sha256']!=backup['sha256'] or backup['gen']!=s['gen']:
            raise ValueError('Current backup failed')
        work=ROOT/'private'/'restores'/str(time.time_ns())
        work.mkdir(parents=True)
        (work/'original.dwn').write_bytes(current)
        inspect(work/'original.dwn')
        # Never roll a newer counter back below any sequence already seen by the host.
        seq=1+max([s['seq'],info['seq'],*(b['seq'] for b in c.call('backups'))])
        stage=work/'prepared.dwn'
        stage.write_bytes(prepare(file.read_bytes(),seq,s['boots']))
        planned=inspect(stage)
        send(ROOT/'ops/install_snapshot.py','darwin-install/install_snapshot.py')
        send(stage,'darwin-install/prepared.dwn')
        ssh('touch /opt/darwin/maintenance')
        try:
            wait_status(c,lambda r:r['reason']=='maintenance')
            args=[s['slot'],s['seq'],s['crc'],planned['sha256']]
            result=ssh('cd darwin-install && nice -n 16 python3 install_snapshot.py '+' '.join(map(str,args)))
            print(result.decode())
        finally:
            ssh('test ! -e /opt/darwin/maintenance || unlink /opt/darwin/maintenance')
        restored=wait_status(c,lambda r:r['online'] and r['status']['seq']==seq)
        q=restored['status']
        if not q['paused'] or q['gen']!=info['gen'] or q['crc']!=planned['crc']:
            raise RuntimeError('Unexpected recovery. Keep paused.')
        print('Restore verified. Paused at',info['gen'],'Local safety copy:',work/'original.dwn')

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('file',type=Path)
    args.add_argument('--apply',metavar='EXPECTED_SHA256')
    ns=args.parse_args()
    if ns.apply: execute(ns.file,ns.apply)
    else: print(json.dumps(inspect(ns.file),indent=2))
