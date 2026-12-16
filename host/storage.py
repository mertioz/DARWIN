"""Bounded local journal. One writer, no external database or data source."""
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import time
import zlib
import schema

MAX_PAGES=98304                  # 384 MiB at 4096 bytes/page
TRIM_PAGES=77824                 # 304 MiB
KEEP_RAW=30000
KEEP_FINAL=36000                  # End-of-cycle programs remain after dense history rolls over
KEEP_SERIES=320000
KEEP_METRICS=120000
KEEP_EVENTS=4000
FREE_FLOOR=8*1024**3
KEYS='train iid ood novel novel_train ablated unique filled cost specialists stale grafts restarts'.split()
COLS=[prefix+'_'+key for prefix in ('a','b') for key in KEYS]
SNAPSHOT=re.compile(r'^[0-9]{1,19}-[0-9a-f]{8}\.dwn$')

def stamp():
    return int(time.time())

def metrics(arm):
    q=arm['leaders'][-1]
    novel=arm['leaders'][6]
    spec=(sum(arm['leaders'][j]['ood'][j] for j in range(7))+3)//7
    return (q['cell']['train'][7],q['iid'][7],q['ood'][7],novel['ood'][6],
            novel['cell']['train'][6],q['no_memory'],arm['unique'],arm['filled'],
            q['cell']['cost'],spec,arm['stale'],arm['grafts'],arm['restarts'])

def packed(doc):
    payload=schema.compact(doc)
    schema.require(len(payload)<=16384)
    return zlib.compress(payload,3),hashlib.sha256(payload).digest()

def unpacked(blob,sha):
    obj=zlib.decompressobj()
    raw=obj.decompress(blob,16385)
    if not obj.eof or len(raw)>16384 or hashlib.sha256(raw).digest()!=sha:
        raise ValueError('Corrupt archive entry')
    return json.loads(raw)

class Archive:
    def __init__(self,home):
        self.home=Path(home)
        self.home.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.folder=self.home/'snapshots'
        self.folder.mkdir(mode=0o700,exist_ok=True)
        self.path=self.home/'science.sqlite'
        db=self.db=sqlite3.connect(self.path,timeout=.8)
        db.row_factory=sqlite3.Row
        for pragma in ('page_size=4096','auto_vacuum=INCREMENTAL','cache_size=-1536',
                       'trusted_schema=OFF','temp_store=MEMORY','mmap_size=0',
                       'journal_mode=WAL','synchronous=FULL','wal_autocheckpoint=96',
                       'journal_size_limit=1048576',f'max_page_count={MAX_PAGES}'):
            db.execute('pragma '+pragma)
        if db.execute('pragma page_size').fetchone()[0]!=4096:
            raise RuntimeError('Unexpected page size')
        db.executescript('''
          CREATE TABLE IF NOT EXISTS raw(serial INTEGER PRIMARY KEY, sha BLOB NOT NULL, payload BLOB NOT NULL);
          CREATE TABLE IF NOT EXISTS finals(serial INTEGER PRIMARY KEY, sha BLOB NOT NULL, payload BLOB NOT NULL);
          CREATE TABLE IF NOT EXISTS series(
            serial INTEGER PRIMARY KEY, utc INTEGER, gen INTEGER, epoch INTEGER, phase INTEGER, challenge INTEGER,
            '''+', '.join(c+' INTEGER' for c in COLS)+''');
          CREATE INDEX IF NOT EXISTS by_phase ON series(phase,serial);
          CREATE TABLE IF NOT EXISTS highlights(
             side INTEGER, focus INTEGER, family INTEGER, quality INTEGER, cost INTEGER,
             serial INTEGER, gen INTEGER, utc INTEGER, sha BLOB, payload BLOB, PRIMARY KEY(side,focus,family));
          CREATE TABLE IF NOT EXISTS diary(
             day INTEGER PRIMARY KEY, n INTEGER, a_sum INTEGER, b_sum INTEGER, a_novel INTEGER, b_novel INTEGER,
             last_gen INTEGER);
          CREATE TABLE IF NOT EXISTS health(
             id INTEGER PRIMARY KEY, utc INTEGER, gen INTEGER, evals INTEGER, uptime INTEGER, seq INTEGER,
             rate INTEGER, rss INTEGER, avail INTEGER, cpu REAL, temp REAL, free INTEGER, connected INTEGER);
          CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,utc INTEGER,kind TEXT,note TEXT);
        ''')
        self.latest=self.max_serial()
        self.snap_index={}
        self.bad_snapshots=0
        self.refresh_snapshots()
        self.maintain()
        self._summary=None

    def close(self):
        self.db.close()

    def max_serial(self):
        return self.db.execute('SELECT COALESCE(max(serial),0) FROM series').fetchone()[0]

    def rows(self,sql,params=()):
        return [dict(row) for row in self.db.execute(sql,params)]

    def event(self,kind,note=''):
        with self.db:
            self.db.execute('INSERT INTO events(utc,kind,note) VALUES(?,?,?)',(stamp(),kind[:36],str(note)[:144]))
            self.db.execute('DELETE FROM events WHERE id <= (SELECT max(id) FROM events)-?',(KEEP_EVENTS,))

    def store_health(self,status,host,rate,online):
        with self.db:
            self.db.execute('INSERT INTO health VALUES(NULL,?,?,?,?,?,?,?,?,?,?,?,?)',(
                stamp(),status.get('gen'),sum(a['evals'] for a in status.get('arms',[])),
                status.get('uptime_ms'),status.get('seq'),rate,host['rss'],host['available'],host['cpu'],
                host['temp'],host['free'],int(online)))
            self.db.execute('DELETE FROM health WHERE id <= (SELECT max(id) FROM health)-?',(KEEP_METRICS,))

    def can_write(self):
        return shutil.disk_usage(self.home).free>FREE_FLOOR

    def maintain(self):
        db=self.db
        with db:
            db.execute('INSERT OR IGNORE INTO finals SELECT * FROM raw WHERE serial<=? AND serial>1 AND serial%5=1',
                       (self.latest-KEEP_RAW,))
            db.execute('DELETE FROM raw WHERE serial<=?',(self.latest-KEEP_RAW,))
            db.execute('DELETE FROM finals WHERE serial<=?',(self.latest-5*KEEP_FINAL,))
            db.execute('DELETE FROM series WHERE serial<=?',(self.latest-KEEP_SERIES,))
            db.execute('DELETE FROM diary WHERE day<?',(stamp()//86400-3652,))
            pages=db.execute('PRAGMA page_count').fetchone()[0]
            free=db.execute('PRAGMA freelist_count').fetchone()[0]
            if pages-free>TRIM_PAGES:
                if db.execute('SELECT 1 FROM finals LIMIT 1').fetchone():
                    db.execute('DELETE FROM finals WHERE serial IN (SELECT serial FROM finals ORDER BY serial LIMIT 512)')
                else:
                    db.execute('DELETE FROM raw WHERE serial IN (SELECT serial FROM raw ORDER BY serial LIMIT 512)')
                self.event('trim','512')
        db.execute('PRAGMA incremental_vacuum(32)')
        db.execute('PRAGMA wal_checkpoint(PASSIVE)')
        self.prune_snapshots()
        self._summary=None

    def insert(self,doc,utc=None):
        serial=schema.integer(doc['serial'])
        schema.require(serial>0)
        schema.record(doc,serial)
        a,b=doc['arms']
        utc=stamp() if utc is None else int(utc)
        phase=a['gen']-a['epoch']*schema.PERIOD
        blob,digest=packed(doc)
        row=self.db.execute('SELECT sha FROM raw WHERE serial=?',(serial,)).fetchone()
        if row:
            if row[0]!=digest:
                raise ValueError('Replayed milestone differs')
            return False
        if serial<=self.latest and self.db.execute('SELECT 1 FROM series WHERE serial=?',(serial,)).fetchone():
            return False
        args=(serial,utc,a['gen'],a['epoch'],phase,a['table'],*metrics(a),*metrics(b))
        with self.db:
            self.db.execute('INSERT INTO raw VALUES(?,?,?)',(serial,digest,blob))
            self.db.execute('INSERT INTO series VALUES('+','.join('?'*len(args))+')',args)
            if phase==schema.PERIOD:
                self.db.execute('''INSERT INTO diary VALUES(?,1,?,?,?,?,?)
                    ON CONFLICT(day) DO UPDATE SET n=n+1,a_sum=a_sum+excluded.a_sum,
                    b_sum=b_sum+excluded.b_sum,a_novel=a_novel+excluded.a_novel,
                    b_novel=b_novel+excluded.b_novel,last_gen=max(last_gen,excluded.last_gen)''',
                    (utc//86400,args[8],args[8+len(KEYS)],args[9],args[9+len(KEYS)],a['gen']))
            for side,arm in enumerate((a,b)):
                for focus,q in enumerate(arm['leaders']):
                    c=q['cell']
                    family=int(c['g'][:2],16)
                    train=c['train']
                    quality=8*train[focus]+(train[7] if focus!=7 else min(train[:7]))
                    best=self.db.execute('SELECT quality,cost FROM highlights WHERE side=? AND focus=? AND family=?',
                                         (side,focus,family)).fetchone()
                    if best and (quality,-c['cost'])<=(best[0],-best[1]):
                        continue
                    data,sha=packed({'leader':q,'table':arm['table'],'held':arm['held'],
                                     'audit_seed':arm['audit_seed'],'epoch':arm['epoch']})
                    self.db.execute('INSERT OR REPLACE INTO highlights VALUES(?,?,?,?,?,?,?,?,?,?)',
                                    (side,focus,family,quality,c['cost'],serial,a['gen'],utc,sha,data))
        self.latest=max(serial,self.latest)
        self._summary=None
        if serial%128==0:
            self.maintain()
        return True

    def audit(self,serial=None):
        if serial is None:
            serial=self.latest
        row=self.db.execute('SELECT payload,sha FROM raw WHERE serial=?',(serial,)).fetchone()
        if not row and serial%5==1:
            row=self.db.execute('SELECT payload,sha FROM finals WHERE serial=?',(serial,)).fetchone()
        return unpacked(*row) if row else None

    def highlights(self):
        out=[]
        for row in self.db.execute('SELECT * FROM highlights ORDER BY side,focus,family'):
            d=dict(row)
            d.update(unpacked(d.pop('payload'),d.pop('sha')))
            out.append(d)
        return out

    def series(self,limit=120,phase=None,after=None,before=None):
        parts,args=[],[]
        for col,val in (('phase=?',phase),('serial>?',after),('serial<?',before)):
            if val is not None:
                parts.append(col)
                args.append(val)
        clause=' WHERE '+' AND '.join(parts) if parts else ''
        direction='ASC' if after is not None else 'DESC'
        result=self.rows('SELECT * FROM series'+clause+' ORDER BY serial '+direction+' LIMIT ?',(*args,limit))
        return result if after is not None else result[::-1]

    def summary(self):
        if self._summary is None:
            raw=self.db.execute('SELECT (SELECT min(serial) FROM raw),(SELECT max(serial) FROM raw)').fetchone()
            series=self.db.execute('SELECT (SELECT min(serial) FROM series),(SELECT max(serial) FROM series)').fetchone()
            old=self.db.execute('SELECT min(serial) FROM finals').fetchone()[0]
            self._summary=dict(first_raw=raw[0],last_raw=raw[1],first_summary=series[0],
                               first_final=old,last_summary=series[1],bad_snapshots=self.bad_snapshots)
        return dict(self._summary,snapshots=len(self.snap_index))

    def refresh_snapshots(self):
        self.snap_index={}
        self.bad_snapshots=0
        for path in self.folder.iterdir():
            if not SNAPSHOT.fullmatch(path.name) or path.is_symlink():
                continue
            try:
                schema.require(path.stat().st_size==schema.SIZE+256)
                meta=schema.snapshot(path.read_bytes())
                schema.require(self.key(meta)==path.name)
                self.snap_index[path.name]=dict(meta,utc=int(path.stat().st_mtime),name=path.name)
            except (OSError,ValueError):
                self.bad_snapshots+=1
        self.prune_snapshots()

    @staticmethod
    def key(meta):
        return f"{meta['seq']}-{meta['crc']:08x}.dwn"

    def snapshots(self):
        return sorted(self.snap_index.values(),key=lambda m:(m['utc'],m['seq']),reverse=True)

    def prune_snapshots(self):
        days=set()
        months=set()
        for i,meta in enumerate(self.snapshots()):
            dt=datetime.fromtimestamp(meta['utc'],timezone.utc)
            keep=i<96 or (dt.date() not in days and len(days)<45) or (
                (dt.year,dt.month) not in months and len(months)<18)
            days.add(dt.date()); months.add((dt.year,dt.month))
            if not keep:
                (self.folder/meta['name']).unlink(missing_ok=True)
                self.snap_index.pop(meta['name'])

    def save_snapshot(self,raw):
        meta=schema.snapshot(raw)
        name=self.key(meta)
        if name in self.snap_index:
            return self.snap_index[name]
        if len(list(self.folder.iterdir()))>=192:
            raise OSError('Snapshot capacity reached')
        path=self.folder/name
        tmp=self.folder/'pending.tmp'
        with tmp.open('wb') as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        schema.require(schema.snapshot(tmp.read_bytes())==meta)
        tmp.replace(path)
        if os.name=='posix':
            fd=os.open(self.folder,os.O_RDONLY|os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        self.snap_index[name]=dict(meta,utc=stamp(),name=name)
        self.prune_snapshots()
        return self.snap_index[name]

    def read_snapshot(self,name):
        if name not in self.snap_index:
            return None
        raw=(self.folder/name).read_bytes()
        meta=schema.snapshot(raw)
        schema.require(meta['sha256']==self.snap_index[name]['sha256'])
        return raw

    def bytes_used(self):
        return sum(p.stat().st_size for root in (self.home,self.folder,self.home/'programmes')
                   if root.is_dir() for p in root.iterdir() if p.is_file() and not p.is_symlink())
