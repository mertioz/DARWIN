"""Post-selection review and acknowledgement. Cannot write to the search state."""
import hashlib
import os
import sqlite3
import zlib
import schema
from storage import stamp,packed,unpacked

def fingerprint(encoded):
    """Hash the active logic, excluding padding, unused ports and dormant gates."""
    g=schema.decode_genome(encoded)
    wires=[hashlib.sha256(bytes([i])).digest() for i in range(14)]
    if not g['family']:
        wires[10:14]=[wires[8]]*4
    regs=[1<<j if g['family'] else 0 for j in range(4)]
    used=[0]*10+regs
    for op,a,b,c in g['nodes']:
        args=[k for k,i in enumerate((a,b,c)) if (op^(op>>(1<<k)))&(85,51,15)[k]]
        signal=bytes([op])
        mask=0
        for k in args:
            i=(a,b,c)[k]
            signal+=wires[i]
            mask|=used[i]
        used.append(mask)
        wires.append(hashlib.sha256(signal).digest())
    mask=used[g['out']]
    for _ in range(4):
        for j,source in enumerate(g['next']):
            if mask & (1<<j):
                mask|=used[source]
    payload=wires[g['out']]+bytes([mask])
    for j,source in enumerate(g['next']):
        if mask & (1<<j):
            payload+=wires[source]
    return hashlib.sha256(payload).hexdigest()

def validate(doc,side,p):
    c=doc['arms'][side]['leaders'][7]['cell']
    schema.require(p['type']=='proof' and p['serial']==doc['serial'] and p['arm']==side and p['id']==c['id'])
    crc=zlib.crc32(bytes.fromhex(c['g']).ljust(119,b'\0'))
    schema.require(p['crc']==crc)
    schema.vector(p['behavior'],2,0xffffffff)
    schema.vector(p['tasks'],6)
    schema.vector(p['rounds'],4)
    schema.integer(p['us'],10000000)
    value=schema.integer(p['mean'],10000)
    schema.require(abs(sum(p['tasks'])-value*6)<=6 and abs(sum(p['rounds'])-value*4)<=4)

def eligible(p):
    return p['mean']>=7500 and min(p['tasks'])>=5000 and min(p['rounds'])>=7200

class Discoveries:
    def __init__(self,archive,commissioned):
        self.archive=archive
        self.db=archive.db
        self.vault=archive.home/'programmes'
        self.vault.mkdir(mode=0o700,exist_ok=True)
        self.commissioned=commissioned
        self.db.executescript('''
          CREATE TABLE IF NOT EXISTS sound_config(id INTEGER PRIMARY KEY CHECK(id=1),enabled INTEGER,ms INTEGER);
          CREATE TABLE IF NOT EXISTS reviews(
              serial INTEGER PRIMARY KEY,utc INTEGER,side INTEGER,score INTEGER,cost INTEGER,
              outcome TEXT,sha BLOB,payload BLOB);
          CREATE TABLE IF NOT EXISTS discoveries(
              serial INTEGER PRIMARY KEY,utc INTEGER,side INTEGER,score INTEGER,cost INTEGER,
              graph TEXT UNIQUE,behavior TEXT UNIQUE,reason TEXT,sha BLOB,payload BLOB,
              signal TEXT,ms INTEGER);
        ''')
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO sound_config VALUES(1,?,80)',(int(commissioned),))
            # At most once. An interrupted dispatch remains explicitly uncertain.
            self.db.execute("UPDATE discoveries SET signal='uncertain' WHERE signal IN ('pending','playing')")
        self.last=0

    def preserve(self,serial):
        """A second copy independent of the SQL page layout. This is data
        only. Verify it from disk before sending an ARCHIVED command."""
        row=self.db.execute('SELECT * FROM discoveries WHERE serial=?',(serial,)).fetchone()
        if not row:
            raise ValueError('Missing discovery')
        item=dict(row)
        sha=item.pop('sha')
        item.pop('signal')
        item.update(unpacked(item.pop('payload'),sha))
        item['sha256']=sha.hex()
        name=self.vault/(str(serial)+'-'+sha.hex()[:16]+'.json')
        blob=schema.compact(item)+b'\n'
        if not name.exists():
            if len(list(self.vault.iterdir()))>=512:
                raise OSError('Discovery capacity')
            tmp=self.vault/'writing.tmp'
            with tmp.open('wb') as f:
                f.write(blob)
                f.flush()
                os.fsync(f.fileno())
            tmp.replace(name)
            if os.name=='posix':
                fd=os.open(self.vault,os.O_RDONLY|os.O_DIRECTORY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
        schema.require(name.stat().st_size==len(blob) and name.read_bytes()==blob)
        return name

    def settings(self):
        row=self.db.execute('SELECT enabled,ms FROM sound_config WHERE id=1').fetchone()
        return dict(commissioned=bool(self.commissioned),enabled=bool(row[0] and self.commissioned),ms=row[1],
                    count=self.db.execute('SELECT count(*) FROM discoveries').fetchone()[0],
                    latest=self.db.execute('SELECT max(serial) FROM discoveries').fetchone()[0])

    def set(self,action):
        values={'strong':80,'quiet':40,'standard':60}
        if action=='on' and not self.commissioned:
            return {'error':'hardware'}
        with self.db:
            if action in ('on','off'):
                self.db.execute('UPDATE sound_config SET enabled=? WHERE id=1',(int(action=='on'),))
            elif action in values:
                self.db.execute('UPDATE sound_config SET ms=? WHERE id=1',(values[action],))
            elif action!='stop':
                return {'error':'invalid'}
        self.archive.event('sound_setting',action)
        return {'ok':True,**self.settings()}

    def finish(self,serial,signal):
        with self.db:
            self.db.execute('UPDATE discoveries SET signal=? WHERE serial=?',(signal,serial))
        self.archive.event('sound_'+signal,str(serial))

    def observe(self,audio):
        if not self.last or not audio or audio['busy']:
            return
        if audio['serial']==self.last and not audio['errors'] and audio['tones']==audio['requested']:
            sig='complete'
        elif audio['serial']==self.last and not audio['errors'] and audio['stops']:
            sig='stopped'
        else:
            sig='uncertain'
        self.finish(self.last,sig)
        self.last=0


    def list(self,limit=64,before=(1<<63)-1):
        docs=[]
        for row in self.db.execute('SELECT * FROM discoveries WHERE serial<? ORDER BY serial DESC LIMIT ?',(before,limit)):
            item=dict(row)
            sha=item.pop('sha')
            item.update(unpacked(item.pop('payload'),sha))
            item['sha256']=sha.hex()
            docs.append(item)
        return docs

    def review(self,serial,request):
        """Re-read a committed final record, independently test both champions
        on the board, then read the committed export via a second connection.
        No settings, intermediate mutations, restarts or database copies sound.
        """
        if serial<=1 or (serial-1)%5 or self.db.execute(
                'SELECT 1 FROM reviews WHERE serial=?',(serial,)).fetchone():
            return None
        doc=self.archive.audit(serial)
        schema.require(doc and doc['arms'][0]['gen']%schema.PERIOD==0)
        proofs=[request(f'PROOF {serial} {i}') for i in range(2)]
        for i,p in enumerate(proofs):
            validate(doc,i,p)
        # One proposed export at most per cycle. The review never feeds back
        # into parent selection. Both arms are kept in the evidence payload.
        leader=lambda side:doc['arms'][side]['leaders'][7]
        cost=lambda side:leader(side)['cell']['cost']
        idx=max(range(2),key=lambda j:(eligible(proofs[j]),proofs[j]['mean'],-cost(j)))
        p=proofs[idx]
        q=leader(idx)
        graph=fingerprint(q['cell']['g'])
        behavior=''.join(f'{v:08x}' for v in p['behavior'])
        last=self.db.execute('SELECT score,cost FROM discoveries ORDER BY serial DESC LIMIT 1').fetchone()
        if last is None:
            last=self.db.execute("SELECT score,cost FROM reviews WHERE outcome='reference' ORDER BY serial LIMIT 1").fetchone()
        if not eligible(p):
            reason='threshold'
        elif not last:
            reason='reference'
        elif self.db.execute('SELECT 1 FROM discoveries WHERE graph=? OR behavior=?',(graph,behavior)).fetchone():
            reason='duplicate'
        elif p['mean']>=last[0]+100:
            reason='gain'
        elif p['mean']>=last[0] and cost(idx)+3<=last[1]:
            reason='simpler'
        else:
            reason='plateau'
        export=reason in ('gain','simpler')
        info=self.settings()
        utc=stamp()
        m=doc['arms'][idx]
        payload={'format':'darwin.discovery.v1','seed':schema.SEED,'version':schema.VERSION,
                 'generation':m['gen'],'epoch':m['epoch'],'table':m['table'],'held':m['held'],
                 'audit_seed':m['audit_seed'],'leader':q,'proofs':proofs,
                 'reference':list(last) if last else None}
        raw,sha=packed(payload)
        proof_blob,proof_sha=packed(proofs)
        with self.db:
            self.db.execute('INSERT INTO reviews VALUES(?,?,?,?,?,?,?,?)',
                            (serial,utc,idx,p['mean'],cost(idx),reason,proof_sha,proof_blob))
            # The first eligible reference is retained for comparison.
            self.db.execute("DELETE FROM reviews WHERE serial<? AND outcome!='reference'",(serial-50000,))
            if export:
                self.db.execute('INSERT INTO discoveries VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                    (serial,utc,idx,p['mean'],cost(idx),graph,behavior,reason,sha,raw,
                     'pending' if info['enabled'] else 'muted',info['ms']))
        if not export:
            return reason
        # A separate read-only connection can see the export only after COMMIT.
        verify=sqlite3.connect(self.archive.path.as_uri()+'?mode=ro',uri=True,timeout=.8)
        try:
            row=verify.execute('SELECT payload,sha FROM discoveries WHERE serial=?',(serial,)).fetchone()
            schema.require(row is not None and row[1]==sha and unpacked(*row)==payload)
        finally:
            verify.close()
        self.preserve(serial)
        self.archive.event('discovery',str(serial))
        if not info['enabled']:
            return reason
        try:
            ack=request(f"ARCHIVED {serial} {idx} {p['crc']} {info['ms']}")
        except (OSError,ValueError,TypeError):
            self.finish(serial,'uncertain')
            return reason
        if ack.get('ok') is True:
            self.last=serial
            self.finish(serial,'playing')
        else:
            self.finish(serial,'rejected')
        return reason
