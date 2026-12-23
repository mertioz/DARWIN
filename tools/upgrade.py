"""Stop at a verified checkpoint, update just the program, resume original run."""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from client import Client
from pi import ROOT,NATIVE,board,send,ssh

def wait_status(client,test,seconds=65):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        s=client.call('status')
        if test(s): return s
        time.sleep(1.5)
    raise RuntimeError('No matching observer status')

def run(tag,retry=False):
    binary=ROOT/'build/pico/darwin.bin'
    sha=hashlib.sha256(binary.read_bytes()).hexdigest()
    original=hashlib.sha256((ROOT/'private/original.bin').read_bytes()).hexdigest()
    if original!=(ROOT/'private/original.sha256').read_text().split()[0]:
        raise IOError('Bad MicroPython backup')
    folder=ROOT/'results'/tag
    folder.mkdir(exist_ok=True,parents=True)
    if (folder/'before.json').exists() and not retry:
        raise FileExistsError('Use a new run label')
    def write(name,obj):
        (folder/name).write_text(json.dumps(obj,indent=2)+'\n',encoding='ascii')
    with Client() as client:
        before=wait_status(client,lambda s:s['online'] and not s['cooldown'] and not s['status'].get('audio',{}).get('busy'))
        if before['status']['version']!=65537:
            raise RuntimeError('This upgrade tool only handles V1. See v2/README.md.')
        if retry:
            previous=json.loads((folder/'paused.json').read_text('ascii'))['status']
            if not before['status']['paused'] or previous['crc']!=before['status']['crc']:
                raise RuntimeError('The preserved state changed')
            before=json.loads((folder/'before.json').read_text('ascii'))
        else:
            write('before.json',before)
        resume=not before['status']['paused']
        if resume and not retry and not client.call('pause',post=True).get('ok'):
            raise RuntimeError('Cannot pause the board')
        paused=wait_status(client,lambda s:s['online'] and s['status']['paused'] and not s['archive_fault'])
        write('paused.json',paused)
        state=paused['status']
        backup=next(m for m in client.call('backups') if m['seq']==state['seq'] and m['crc']==state['crc'])
        raw=client.call('snapshot',name=backup['name'],raw=True)
        if hashlib.sha256(raw).hexdigest()!=backup['sha256'] or backup['gen']!=state['gen']:
            raise IOError('Backup mismatch')
        local=folder/backup['name']
        local.write_bytes(raw)
        subprocess.run([str(NATIVE),'verify',str(local)],check=True)
        if send(binary,'darwin-install/darwin.bin')!=sha:
            raise IOError('Binary changed')
        ssh('touch /opt/darwin/maintenance')
        try:
            wait_status(client,lambda s:s['reason']=='maintenance')
            print(board('flash',sha,original).split('Flashed')[-1],flush=True)
            after=json.loads(ssh('cd darwin-install && python3 link.py STATUS'))
            write('first.json',after)
            if not all(after[k]==state[k] for k in ('gen','seq','crc','serial','paused','arms','bench_crc')):
                raise RuntimeError('Search state changed, stopped')
            if after['boots']!=state['boots']+1 or after['led']!=1 or after['program_bytes']!=binary.stat().st_size:
                raise RuntimeError('Firmware identity or LED check failed')
            print('Recovered',after['gen'],after['firmware'],flush=True)
        finally:
            ssh('test ! -e /opt/darwin/maintenance || unlink /opt/darwin/maintenance')
        back=wait_status(client,lambda s:s['online'] and s['status']['boots']==after['boots'] and not s['cooldown'])
        if resume:
            if not client.call('resume',post=True).get('ok'):
                raise RuntimeError('Cannot resume the board')
            back=wait_status(client,lambda s:s['online'] and s['status']['gen']>state['gen'] and not s['archive_fault'])
        write('after.json',back)
        print('State verified',back['status']['gen'],back['status']['paused'])

if __name__=='__main__':
    tag=sys.argv[1]
    if not tag.replace('-','').isalnum(): raise SystemExit('Use a simple label')
    run(tag,'--retry-verified-pause' in sys.argv)
