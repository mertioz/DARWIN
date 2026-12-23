"""Local migration of a running DARWIN 1.4.0. Does not replace V1 slots or DB."""
import hashlib,io,json,os,sqlite3,sys,subprocess,tarfile,time,shlex,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'host')]
from pi import ssh,send,fetch
from client import Client
from deploy import deploy
from upgrade import wait_status
from target import load_target
import schema
OLD=ROOT/'private/v1-frozen'
NEW=ROOT/'results/v2/physical'
BIN=ROOT/'build/pico-v2/darwin.bin'
def require(ok,why):
    if not ok: raise RuntimeError(why)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,data):
    if p.exists(): raise FileExistsError(p)
    p.write_text(json.dumps(data,indent=2)+'\n',encoding='ascii')
def original():
    raw=ROOT/'private/original.bin'
    sha=digest(raw)
    require(sha==(ROOT/'private/original.sha256').read_text().split()[0],'Original mismatch')
    return sha
def device(action,*args):
    print(ssh('cd darwin-install && nice -n 16 python3 switch.py '+
              shlex.join([action,original(),*args]),timeout=155).decode(),flush=True)
def stage():
    target=ROOT/'private/target.json'
    conf=load_target(target)
    require(ssh('hostname').decode().strip()==conf['hostname'],'Host mismatch')
    require(ssh('cd darwin-install && sha256sum darwin.bin').decode().split()[0]==digest(OLD/'darwin.bin'),'V1 mismatch')
    for src,name in [(ROOT/'ops/board.py','v2board.py'),(ROOT/'tools/target.py','target.py'),
                     (target,'target.json'),(ROOT/'v2/device.py','switch.py'),(BIN,'v2.bin')]:
        send(src,'darwin-install/'+name)
def maintenance(c):
    ssh('touch /opt/darwin/maintenance')
    wait_status(c,lambda s:s['reason']=='maintenance')
def release():
    ssh('if test -f /opt/darwin/maintenance; then unlink /opt/darwin/maintenance; fi')
def usb(*cmd):
    return [json.loads(x) for x in ssh('cd darwin-install && python3 link.py '+shlex.join(cmd)).splitlines()]
def checkpoint(c,folder,status):
    s=status['status']
    m=next(b for b in c.call('backups') if b['seq']==s['seq'] and b['crc']==s['crc'])
    raw=c.call('snapshot',name=m['name'],raw=True)
    require(hashlib.sha256(raw).hexdigest()==m['sha256'] and m['gen']==s['gen'],'Snapshot mismatch')
    file=folder/m['name']
    if file.exists(): require(file.read_bytes()==raw,'Snapshot conflict')
    file.write_bytes(raw)
    exe=OLD/'lab.exe' if s['version']==65537 else ROOT/'build/v2/lab.exe'
    subprocess.run([exe,'verify',file],check=True)
    return raw
def freeze():
    stage()
    with Client() as c:
        initial=wait_status(c,lambda x:x['online'] and not x['cooldown'] and not x['archive_fault'] and not x['status']['audio']['busy'])
        require(initial['status']['firmware']=='1.4.0' and not (OLD/'before.json').exists(),'Need active V1')
        save(OLD/'before.json',initial)
        if not initial['status']['paused']: require(c.call('pause',post=True).get('ok'),'Pause failed')
        paused=wait_status(c,lambda s:s['online'] and s['status']['paused'] and s['cursor']==s['status']['serial'] and not s['archive_fault'])
        save(OLD/'paused.json',paused)
        state=paused['status']
        raw=checkpoint(c,OLD,paused)
        print('Frozen V1 at',state['gen'],state['seq'],state['crc'],flush=True)
        for key in ('discoveries','archive','events','backups','daily'):
            save(OLD/(key+'.json'),c.call(key))
        maintenance(c)
        try:
            device('freeze')
            snap=OLD/'darwin-v1-full.bin'
            fetch('darwin-install/darwin-v1-full.bin',snap,4194304)
            flash=snap.read_bytes()
            require(flash.startswith((OLD/'darwin.bin').read_bytes()),'Firmware readback differs')
            off=1048576+state['slot']*131072
            require(flash[off:off+len(raw)]==raw,'Latest slot mismatch')
            print('Reserved region values',len(set(flash[524288:1048576])),flush=True)
            after=usb('STATUS')[0]
            require(all(after[k]==state[k] for k in ('gen','seq','crc','paused','arms','serial')),'V1 restore test')
            save(OLD/'boot.json',after)
            print('V1 recovered, full dump SHA256',digest(snap),flush=True)
        finally: release()
def install():
    snap=OLD/'darwin-v1-full.bin'
    state=json.loads((OLD/'paused.json').read_text())['status']
    stage()
    with Client() as c:
        current=wait_status(c,lambda s:s['online'] and not s['archive_fault'])['status']
        require(current['paused'] and current['firmware']=='1.4.0' and current['crc']==state['crc'],'Wrong device state')
        off=1048576+state['slot']*131072
        raw=snap.read_bytes()
        require(raw.startswith((OLD/'darwin.bin').read_bytes()) and
                raw[off:off+schema.SIZE+256]==(OLD/f"{state['seq']}-{state['crc']:08x}.dwn").read_bytes(),'Bad dump')
        require(not any(raw[i:i+8]==bytes.fromhex('3152574400000200') for i in range(524288,1048576,131072)),'V2 already present')
        require(raw[524288:1048576]==(ROOT/'private/original.bin').read_bytes()[524288:1048576],'Unexpected data in V2 slots')
        NEW.mkdir(exist_ok=True,parents=True)
        maintenance(c)
        try:
            device('v2',digest(snap),digest(BIN))
            first=usb('STATUS','WAIT=2','STATUS')
            save(NEW/'first.json',first)
            a,b=first
            require(b['firmware']=='2.0.0' and b['program_bytes']==BIN.stat().st_size and
                    b['led'] and not b['faults'] and not b['paused'] and b['seq']==1 and b['gen']>a['gen'],'V2 startup failed')
            print('V2 is advancing',a['gen'],b['gen'],b['bench_crc'],flush=True)
            deploy(v2=True,seal=True)
        finally: release()
def connected():
    deadline=time.time()+85
    while time.time()<deadline:
        try:
            with Client() as c:
                s=c.call('status')
                if s['online'] and s['status'].get('firmware')=='2.0.0' and not s['archive_fault']:
                    return s
        except (OSError,RuntimeError): pass
        time.sleep(2)
    raise RuntimeError('No confirmed V2 archive')
def legacy():
    print('V2 service',connected()['release'],flush=True)
    with Client() as c:
        dest=OLD/'observatory.tar'
        with dest.open('xb') as f:
            while True:
                x=c.call('legacy',offset=f.tell(),raw=True)
                if not x: break
                f.write(x)
                require(f.tell()<=96*1024**2,'Size limit')
        dbpath=OLD/'database'
        with tarfile.open(dest) as t:
            require(all(p.isfile() for p in t),'Unexpected member')
            t.extractall(dbpath,filter='data')
        con=sqlite3.connect((dbpath/'science.sqlite').as_uri()+'?mode=ro',uri=True)
        require(con.execute('pragma integrity_check').fetchall()==[('ok',)],'V1 DB')
        totals={k:con.execute('select count(*) from '+k).fetchone()[0] for k in
                ('series','raw','reviews','discoveries','events','health','highlights','diary')}
        con.close()
        require(totals['raw']==totals['series']==json.loads((OLD/'paused.json').read_text())['cursor'],'Missing observations')
        for b in json.loads((OLD/'backups.json').read_text()):
            require(digest(dbpath/'snapshots'/b['name'])==b['sha256'],'V1 snapshot altered')
        save(OLD/'database-check.json',totals)
        print('V1 integrity OK',totals,flush=True)
    deploy(v2=True)
    print('Final service',connected()['release'],flush=True)
def revert():
    # Keep both reserved regions. Only the executable changes.
    frozen=json.loads((OLD/'paused.json').read_text())
    tag=frozen['release']
    require(re.fullmatch(r'r-[0-9a-f]{16}',tag),'Bad V1 release')
    with Client() as c:
        wait_status(c,lambda x:x['online'] and x['status']['version']==131072 and not x['cooldown'] and not x['status']['audio']['busy'])
        require(c.call('pause',post=True).get('ok'),'V2 pause failed')
        paused=wait_status(c,lambda s:s['online'] and s['status']['paused'] and not s['archive_fault'])
        checkpoint(c,NEW,paused)
        maintenance(c)
        try:
            device('v1',digest(OLD/'darwin-v1-full.bin'),digest(OLD/'darwin.bin'))
            board=usb('STATUS')[0]
            require(all(board[k]==frozen['status'][k] for k in ('gen','seq','crc','paused','serial','arms')),'V1 changed')
            ssh(f'cd /opt/darwin && test -f {tag}/server.py && ln -sfn {tag} .incoming && mv -Tf .incoming current')
        finally: release()
    print('V1 restored in pause')
if __name__=='__main__':
    {'freeze':freeze,'install':install,'legacy':legacy,'restore-v1-paused':revert}[sys.argv[1]]()
