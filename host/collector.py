"""Cooperative sampler. The Pico never waits for a connected observer."""
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import sqlite3
import time
import schema
from discoveries import Discoveries
from correction import apply_verified_v2
from storage import Archive,FREE_FLOOR,stamp
from link import Link

PERIOD_SECONDS=8
ERRORS=(OSError,ValueError,TypeError,KeyError,IndexError,OverflowError,sqlite3.Error,RecursionError)

def read_number(filename,default=0):
    try:
        return int(Path(filename).read_text().strip())
    except (OSError,ValueError):
        return default

def kb(filename):
    data={}
    for line in Path(filename).read_text().splitlines():
        if line.endswith(' kB'):
            key,raw=line.split(':',1)
            data[key]=int(raw.split()[0])
    return data

class Observer:
    def __init__(self,home,base):
        self.base=Path(base)
        self.archive=Archive(home)
        # A local, read-only record of the actual wired commissioning check.
        approved=False
        marker=self.base/'gp18.json'
        if marker.is_file() and marker.stat().st_size<2048:
            proof=json.loads(marker.read_text('ascii'))
            approved=(proof.get('pin')==18 and proof.get('tones')==11 and
                      proof.get('errors')==0 and proof.get('user_protection') is True and
                      proof.get('heard_short') is True and proof.get('firmware') in ('1.3.0','1.3.1','1.4.0'))
        self.discoveries=Discoveries(self.archive,approved)
        self.link=Link()
        self.status={}
        self.host={}
        self.rate=None
        self.last_seen=0
        self.last_cpu=time.process_time()
        self.last_clock=time.monotonic()
        self.started=stamp()
        self.last_write=0
        self.next_health=0
        self.next_poll=0
        self.cursor=self.archive.latest
        self.online=False
        self.reason='starting'
        self.archive_fault=None
        self.error_count=0
        self.last_frame=None
        self.last_time=0
        self.last_review=0
        self.gaps=0
        if schema.V2:
            self.note('start_v2',str(self.cursor))
        else:
            self.import_initial()
            apply_verified_v2(self.archive,self.base/'audit-v2.ndjson.gz')
        for r in self.archive.rows('SELECT serial FROM discoveries ORDER BY serial LIMIT 512'):
            try:
                self.discoveries.preserve(r['serial'])
            except ERRORS:
                self.note('export_error',str(r['serial']))

    def import_initial(self):
        staging=self.base/'initial.ndjson'
        if staging.is_file() and staging.stat().st_size<=8*1024**2 and self.cursor<512:
            with staging.open('r',encoding='utf-8') as src:
                for line in src:
                    row=json.loads(line)
                    if row['record']['serial']>self.cursor:
                        self.archive.insert(row['record'],int(datetime.fromisoformat(row['utc']).timestamp()))
            self.cursor=self.archive.latest
        path=self.base/'commission.snapshot'
        if path.is_file() and path.stat().st_size==schema.SIZE+256 and not self.archive.snap_index:
            self.archive.save_snapshot(path.read_bytes())
        if self.archive.can_write():
            self.archive.event('start',str(self.cursor))

    def close(self):
        self.link.close()
        self.archive.close()

    def resources(self):
        proc=kb('/proc/self/status')
        mem=kb('/proc/meminfo')
        now=time.monotonic()
        cpu=time.process_time()
        elapsed=now-self.last_clock
        pct=100*(cpu-self.last_cpu)/elapsed if elapsed>=1 else self.host.get('cpu',0)
        if elapsed>=1:
            self.last_clock=now
            self.last_cpu=cpu
        self.host=dict(rss=proc['VmRSS'],peak=proc['VmHWM'],as_kib=proc['VmSize'],
                       available=mem['MemAvailable'],total=mem['MemTotal'],
                       temp=read_number('/sys/class/thermal/thermal_zone0/temp')/1000,
                       load=round(os.getloadavg()[0],2),cpu=round(pct,3),free=shutil.disk_usage(self.archive.home).free,
                       bytes=self.archive.bytes_used(),started=self.started)
        return self.host

    def note(self,kind,note=''):
        try:
            if self.host.get('free',FREE_FLOOR+1)>FREE_FLOOR:
                self.archive.event(kind,note)
        except ERRORS:
            self.archive_fault='journal'

    def snapshot(self):
        s=self.status
        if not s.get('seq') or self.archive.key(s) in self.archive.snap_index:
            return
        data=bytearray()
        while len(data)<schema.SIZE+256:
            q=self.link.request('CHUNK '+str(len(data)))
            schema.require(q['type']=='chunk' and q['offset']==len(data) and q['seq']==s['seq'])
            chunk=bytes.fromhex(q['data'])
            schema.require(1<=len(chunk)<=4096)
            data+=chunk
        meta=schema.snapshot(data)
        schema.require(meta['seq']==s['seq'] and meta['crc']==s['crc'])
        self.archive.save_snapshot(data)
        self.note('backup',str(meta['seq']))

    def capture(self):
        newest=self.status['serial']
        if newest<self.cursor:
            self.note('rewind',f'{self.cursor} -> {newest}')
            self.cursor=max(0,newest-1)
        if newest-self.cursor>schema.CAPACITY:
            first=newest-schema.CAPACITY
            self.gaps+=first-self.cursor
            self.note('gap',f'{self.cursor+1}..{first}')
            self.cursor=first
        for serial in range(self.cursor+1,newest+1):
            doc=schema.record(self.link.request(f'RECORD {serial}'),serial)
            self.archive.insert(doc)
            self.cursor=serial
            if serial>1 and serial%5==1:
                self.review(serial)
        if self.archive.summary()['last_raw'] is None and newest:
            self.archive.insert(schema.record(self.link.request(f'RECORD {newest}'),newest))
        self.snapshot()
        final=1+(newest-1)//5*5
        if final>1 and final!=self.last_review and self.archive.audit(final):
            self.review(final)

    def review(self,serial):
        if self.status.get('firmware') not in ('1.3.0','1.3.1','1.4.0','2.0.0'):
            return
        try:
            self.discoveries.review(serial,self.link.request)
            self.last_review=serial
            if self.discoveries.last:
                self.next_poll=time.monotonic()+1
        except ERRORS as exc:
            self.error_count+=1
            self.note('review_error',str(serial)+' / '+type(exc).__name__)

    def maintenance(self):
        try:
            return time.time()-(self.base/'maintenance').stat().st_mtime<180
        except FileNotFoundError:
            return False

    def read_status(self):
        old=self.status
        s=schema.status(self.link.request('STATUS'))
        if old and (s['boots']!=old['boots'] or s['boot_ms']<old['boot_ms']):
            self.note('reboot',f"{s['boots']} / {s['gen']}")
        self.rate=None
        elapsed=s['boot_ms']-old.get('boot_ms',0)
        if old and s['boots']==old['boots'] and elapsed>0:
            delta=sum(x['evals']-y['evals'] for x,y in zip(s['arms'],old['arms']))
            if delta>=0:
                self.rate=round(delta*1000/elapsed)
        self.status=s
        self.last_seen=stamp()
        if 'audio' in s:
            self.discoveries.observe(s['audio'])
            if s['audio']['busy']:
                self.next_poll=time.monotonic()+1
        if not self.online:
            self.note('connected',str(s['gen']))
        self.online=True
        self.reason=None

    def offline(self,reason):
        self.link.close()
        if self.online or self.reason!=reason:
            self.note('offline',reason)
        self.online=False
        self.reason=reason
        self.rate=None

    def tick(self):
        now=time.monotonic()
        if now<self.next_poll:
            return
        self.next_poll=now+PERIOD_SECONDS
        host=self.resources()
        if self.maintenance():
            self.offline('maintenance')
        elif host['available']<65536 or host['temp']>=76 or host['load']>3.5:
            self.offline('load')
            self.next_poll=now+30
        else:
            try:
                self.read_status()
            except ERRORS as exc:
                self.error_count+=1
                self.offline(type(exc).__name__)
            if self.online:
                if host['free']<=FREE_FLOOR:
                    self.archive_fault='free_space'
                else:
                    try:
                        self.capture()
                        self.archive_fault=None
                    except ERRORS as exc:
                        reason=type(exc).__name__
                        if self.archive_fault!=reason:
                            self.note('archive_error',reason)
                        self.archive_fault=reason
                        self.error_count+=1
        if now>=self.next_health and host['free']>FREE_FLOOR:
            self.next_health=now+300
            try:
                self.archive.store_health(self.status,host,self.rate,self.online)
            except ERRORS:
                self.archive_fault='health'

    def control(self,action):
        if action in ('sound-on','sound-off','sound-stop','sound-strong','sound-standard','sound-quiet'):
            if action=='sound-on' and (not self.online or self.status.get('firmware') not in ('1.3.0','1.3.1','1.4.0','2.0.0')
                                        or self.status.get('audio',{}).get('errors',1)):
                return {'error':'hardware'}
            result=self.discoveries.set(action[6:])
            if action in ('sound-off','sound-stop') and self.online and not self.maintenance():
                self.link.request('MUTE')
                self.next_poll=0
                self.tick()
            return result
        allowed={'pause':'PAUSE','resume':'RESUME','save':'SAVE'}
        if action not in allowed:
            return {'error':'invalid'}
        if not self.online or self.maintenance():
            return {'error':'offline'}
        if self.status.get('audio',{}).get('busy') or self.discoveries.last:
            return {'error':'alert'}
        if self.last_write and time.monotonic()-self.last_write<30:
            return {'error':'cooldown'}
        q=self.link.request(allowed[action],timeout=10)
        if q.get('ok'):
            if q.get('changed'):
                self.last_write=time.monotonic()
            self.note(action)
            self.next_poll=0
            self.tick()
        return q

    def live(self):
        if not self.online:
            return None
        if self.last_frame is None or time.monotonic()-self.last_time>10:
            self.last_frame=schema.record(self.link.request('LIVE'),0)
            self.last_time=time.monotonic()
        return self.last_frame

    def info(self):
        return dict(now=stamp(),last_seen=self.last_seen,online=self.online,reason=self.reason,rate=self.rate,
                    sound=self.discoveries.settings(),
                    status=self.status,host=self.host,archive=self.archive.summary(),cursor=self.cursor,
                    errors=self.error_count,gaps=self.gaps,archive_fault=self.archive_fault,
                    cooldown=max(0,31-int(time.monotonic()-self.last_write)) if self.last_write else 0)
