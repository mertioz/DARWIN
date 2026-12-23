"""Validation boundary for the fixed, data-only Pico protocol."""
import hashlib
import json
import struct
import zlib
from pathlib import Path

V2=Path(__file__).with_name('cumulative.py').is_file()
VERSION=131072 if V2 else 65537
SEED=0x6d31ac47
BENCH=0x538b155b
SIZE=100200 if V2 else 89432
PERIOD=32768
ARMS=2
CAPACITY=12
PHASES=(1,128,1024,8192,PERIOD)
OPS=({0x88,0xee,0x66,0x55,0x99,0x22,0xd8,0x77,0x11},
     {0xe8,0xd4,0xb2,0x8e,0x88,0xee,0x55,0x77,0x11})

def require(cond):
    if not cond:
        raise ValueError('Invalid DARWIN data')

def integer(value,high=(1<<63)-1):
    require(type(value) is int and 0<=value<=high)
    return value

def vector(data,n,high=10000):
    require(type(data) is list and len(data)==n)
    for x in data:
        integer(x,high)
    return data

def score(data):
    vector(data,8)
    require(data[7]==(sum(data[:7])+3)//7)
    return data

def compact(doc):
    return json.dumps(doc,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode('ascii')

def decode_genome(encoded):
    require(type(encoded) is str and 22<=len(encoded)<=238)
    data=bytes.fromhex(encoded)
    require(len(data)>=11 and len(encoded)==2*len(data))
    family,n,out=data[:3]
    require(family<4 and 1<=n<=28 and len(data)==7+4*n and max(data[2:7])<14+n)
    nodes=[]
    for i in range(n):
        node=data[7+4*i:11+4*i]
        require(max(node[1:])<14+i and (family==3 or node[0] in OPS[family==2]))
        nodes.append(list(node))
    return dict(family=family,n=n,out=out,next=list(data[3:7]),nodes=nodes)

def status(data):
    require(data['type']=='status' and data['version']==VERSION and data['seed']==SEED)
    require(data['period']==PERIOD and data['capacity']==CAPACITY and data['state_bytes']==SIZE)
    require(data['bench_crc']==[0x6873ef12 if V2 else BENCH,BENCH] and data['sys_hz']==150000000)
    if V2:
        require(data.get('firmware')=='2.0.0')
        vector(data['engine_us'],2,(1<<63)-1)
    if V2 or data.get('firmware')=='1.4.0':
        require(data['audit_revision']==2 and data['catalog_crc']==0xfe3434a7)
        integer(data['catalog_us'])
    require(0<data['program_bytes']<=524288 and len(data['arms'])==2)
    for k in ('serial','gen','boots','faults','uptime_ms','boot_ms','active_us','seq','age_ms',
              'crc','watchdog','save_errors','ram_static','bench_us','bench_evals','wall_us','rx_errors','boot_reason'):
        integer(data[k])
    vector(data['busy_us'],2,0xffffffff)
    vector(data['stack_used'],2,4096)
    integer(data['valid_slots'],4 if V2 else 24)
    integer(data['slot'],4 if V2 else 24)
    integer(data['paused'],1)
    if 'audio' in data:
        a=data['audio']
        for key in ('serial','done','errors','ms','cycles','div256','elapsed_us','requested',
                    'tones','interval_us','stops','duty'):
            integer(a[key])
        integer(a['busy'],1)
        require(a['tones']<=a['requested']<=11 and a['ms']<=80 and a['duty']<=50)
    for a in data['arms']:
        score(a['train'])
        for k in ('births','evals','promotions','refreshes','restarts','grafts','inherited','stale'):
            integer(a[k])
        require(a['births']<=a['evals'] and a['promotions']<=a['births'])
    return data

def expected_gen(serial):
    return 0 if serial==1 else (serial-2)//5*PERIOD+PHASES[(serial-2)%5]

def record(data,serial):
    require(data['type']=='record' and integer(data['serial'])==serial and len(data['arms'])==2)
    prev=None
    for side,a in enumerate(data['arms']):
        g=integer(a['gen'])
        require((not serial or expected_gen(serial)==g) and a['epoch']==max(0,g-1)//PERIOD)
        require(integer(a['unique'])<=integer(a['filled'],96)==sum(vector(a['families'],4,96)))
        for k in ('evals','promotions','restarts','stale','grafts','inherited'):
            integer(a[k])
        t=integer(a['table'],0xffffffff)
        h=integer(a['held'],0xffffffff)
        require(t.bit_count()==16 and h.bit_count()==8 and (t&h).bit_count()==4)
        match=(g,t,h,integer(a['audit_seed'],0xffffffff))
        require(prev is None or prev==match)
        prev=match
        require(len(a['leaders'])==8)
        if V2:
            e=a['evidence']
            vector(e['source'],7,(1<<63)-1)
            vector(e['anchor'],6)
            for key in ('checks','writes','links','imports','guided','signatures','visits'):
                integer(e[key])
            integer(e['classes'],48)
            integer(e['mask'],127)
            integer(e['support'],65535)
            for key in ('prediction','naive'):
                integer(e[key],0xffffffff)
            require(e['mask']==sum(1<<j for j,x in enumerate(e['source']) if x))
            require(e['writes']<=e['checks'] and e['signatures']==(a['epoch'] if not side else 0))
        for q in a['leaders']:
            c=q['cell']
            genome=decode_genome(c['g'])
            require(integer(c['used'],genome['n'])+integer(c['reg'],15).bit_count()==integer(c['cost'],32))
            integer(c['birth'],13 if V2 and not side else 9)
            require(integer(c['id'])>0 and integer(c['root'])>0)
            vector(c['trail'],5,(1<<63)-1)
            for identity in [c['id'],c['root'],integer(c['donor']),*c['trail']]:
                require(not identity or ((identity-1)//64)%2==side)
            score(c['train']); score(q['iid']); score(q['ood'])
            integer(q['no_memory'],10000)
    return data

def snapshot(raw):
    require(len(raw)==SIZE+256)
    magic,version,size,crc,sequence,gen,header=struct.unpack_from('<IIIIQQI',raw)
    require(magic==0x44575231 and version==VERSION and size==SIZE)
    require(zlib.crc32(raw[:32])==header and zlib.crc32(raw[256:])==crc and sequence>0)
    v,seed,serial,seq=struct.unpack_from('<IIQQ',raw,256)
    require(v==version and seed==SEED and seq==sequence)
    return dict(seq=sequence,gen=gen,crc=crc,serial=serial,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
