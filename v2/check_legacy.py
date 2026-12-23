"""Check every V1 database payload, saved state and the full physical dump."""
from migrate import OLD,ROOT,ssh,hashlib,subprocess,re,json,schema,digest
import sqlite3,zlib
def run():
    pause=json.loads((OLD/'paused.json').read_text())
    tag=pause['release']
    assert re.fullmatch('r-[0-9a-f]{16}',tag)
    observer=OLD/'observer-release.tar'
    if not observer.exists():
        observer.write_bytes(ssh('cd /opt/darwin && tar -cf - '+tag))
    s=pause['status']
    image=(OLD/'darwin-v1-full.bin').read_bytes()
    assert image.startswith((OLD/'darwin.bin').read_bytes()) and len(image)==4194304
    slots=[]
    for i in range(24):
        off=1048576+131072*i
        slots.append(schema.snapshot(image[off:off+89688]))
    assert max(x['seq'] for x in slots)==s['seq']
    assert slots[s['slot']]['crc']==s['crc']
    db=OLD/'database'
    saved=json.loads((OLD/'backups.json').read_text())
    for b in saved:
        f=db/'snapshots'/b['name']
        assert schema.snapshot(f.read_bytes())['sha256']==b['sha256']
        subprocess.run([OLD/'lab.exe','verify',f],capture_output=True,check=True)
    con=sqlite3.connect((db/'science.sqlite').as_uri()+'?immutable=1',uri=True)
    assert con.execute('pragma integrity_check').fetchall()==[('ok',)]
    counts={}
    for tab in ('raw','finals','highlights','reviews','discoveries'):
        n=0
        for serial,sha,payload in con.execute('select serial,sha,payload from '+tab+' order by serial'):
            n+=1; raw=zlib.decompress(payload)
            assert hashlib.sha256(raw).digest()==sha
            obj=json.loads(raw)
            if tab=='raw':
                assert n==serial
                schema.record(obj,serial)
        counts[tab]=n
    assert counts['raw']==s['serial']
    assert len(list((db/'programmes').glob('*.json')))==counts['discoveries']
    con.close()
    info=dict(slots=len(slots),backups=len(saved),counts=counts,gen=s['gen'],seq=s['seq'],crc=s['crc'],
              firmware=digest(OLD/'darwin.bin'),flash=digest(OLD/'darwin-v1-full.bin'),
              db=digest(OLD/'observatory.tar'),observer=tag)
    (OLD/'verification.json').write_text(json.dumps(info,indent=2)+'\n','ascii')
    (OLD/'SHA256SUMS').write_text(''.join(f'{digest(f)}  {f.relative_to(OLD).as_posix()}\n'
        for f in sorted(OLD.rglob('*')) if f.is_file() and f.name!='SHA256SUMS'),'ascii')
    print(info)
if __name__=='__main__': run()
