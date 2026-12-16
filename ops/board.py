"""Maintenance of the assigned RP2350 without mounting any block device."""
import fcntl
import hashlib
import os
from pathlib import Path
import select
import struct
import subprocess
import sys
import time
import tty
from target import load_target

TARGET=load_target(Path(__file__).with_name('target.json'))
USB=Path('/sys/bus/usb/devices')/TARGET['usb']
SERIAL=TARGET['serial']
SIZE=4*1024*1024
ORIGINAL=Path('original.bin')

def require(ok, message):
    if not ok:
        raise SystemExit(message)

def field(key):
    try:
        return (USB/key).read_text().strip()
    except OSError:
        return ''

def pid():
    return field('idProduct') if field('idVendor')=='2e8a' else ''

def digest(path):
    with open(path,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def select_device():
    require(os.uname().nodename==TARGET['hostname'],'Wrong host')
    require(pid()=='000f' and 'RP2350' in field('product'), 'Expected RP2350 in BOOTSEL on the configured USB port')
    bus,addr=field('busnum'),field('devnum')
    require(bus==TARGET['usb'].split('-')[0] and addr.isdigit(),'Unexpected bus or address')
    return ['--bus',bus,'--address',addr,'--vid','0x2e8a','--pid','0x000f']

def tool(*args):
    command=['./picotool',*args,*select_device()]
    return subprocess.run(command,stdout=subprocess.PIPE,timeout=70,check=True).stdout.decode(errors='replace')

def wait_for(product):
    for _ in range(100):
        if pid()==product:
            time.sleep(.65)
            return
        time.sleep(.1)
    raise RuntimeError('USB timeout for '+product)

def read_serial(fd,wait=.3):
    time.sleep(wait)
    buf=b''
    while len(buf)<4096 and select.select([fd],[],[],.08)[0]:
        buf+=os.read(fd,256)
    return buf

def enter_boot():
    if pid()=='000f':
        select_device()
        return
    mp=pid()=='0005' and field('serial')==SERIAL
    lab=pid()=='0009' and field('product')=='DARWIN Pico 2 W' and field('serial').lower()==SERIAL
    require(mp or lab,'Unexpected serial device')
    devs=list(USB.glob('*/tty/ttyACM*'))
    require(len(devs)==1,'Expected a unique Pico tty')
    fd=os.open('/dev/'+devs[0].name, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        tty.setraw(fd)
        if mp:
            os.write(fd,b'\x03\x03\r')
            require(b'>>>' in read_serial(fd,.6),'MicroPython REPL unavailable')
            os.write(fd,b'import os,machine; print(os.uname().machine)\r')
            require(b'Raspberry Pi Pico 2 W with RP2350' in read_serial(fd),'Wrong board')
            os.write(fd,b'machine.bootloader()\r')
        else:
            os.write(fd,b'\nBOOTSEL DARWIN\n')
        time.sleep(.3)
    finally:
        os.close(fd)
    wait_for('000f')
    select_device()

def identify():
    info=tool('info','-d')
    require('RP2350' in info and ('4MB' in info or '4096K' in info) and
            '0x'+SERIAL in info.lower(),'Not the assigned 4 MiB RP2350: '+info)
    ident=Path('bootsel.id')
    uid=field('serial')
    require(uid and (not ident.exists() or ident.read_text()==uid),'Unexpected ROM serial')
    if not ident.exists():
        require(not ORIGINAL.exists(),'Lost ROM identity')
        ident.write_text(uid)
    print(info)

def backup():
    if ORIGINAL.exists():
        require(ORIGINAL.stat().st_size==SIZE and Path('original.sha256').read_text().strip()==digest(ORIGINAL),
                'Existing backup mismatch')
        print('Keeping previous backup',digest(ORIGINAL))
        return
    require(pid()=='0005' and field('serial')==SERIAL,'Initial backup requires the original MicroPython device')
    enter_boot()
    try:
        identify()
        tool('save','-a','-v','original-tmp.bin')
        part=Path('original-tmp.bin')
        require(part.stat().st_size==SIZE,'Incomplete image')
        with part.open('rb') as f:
            os.fsync(f.fileno())
        sha=digest(part)
        Path('original.sha256').write_text(sha+'\n')
        part.rename(ORIGINAL)
        with open('original.sha256','rb') as f:
            os.fsync(f.fileno())
        print('Original verified by picotool',sha,part.name)
    finally:
        tool('reboot')
        wait_for('0005')

def flash(image,sha,original):
    require(ORIGINAL.stat().st_size==SIZE and digest(ORIGINAL)==original==Path('original.sha256').read_text().strip(),
            'Original backup required')
    require(digest(image)==sha,'Firmware digest mismatch')
    require(Path('bootsel.id').is_file(), 'Missing BOOTSEL identity')
    if image=='darwin.bin':
        require(8192<os.stat(image).st_size<=512*1024,'Image out of range')
        require(b'DARWIN Pico 2 W' in Path(image).read_bytes(),'Wrong product')
    enter_boot()
    identify()
    tool('load','-v','-u',image)
    print('Flashed and verified',image,sha)
    tool('reboot')
    wait_for('0009' if image=='darwin.bin' else '0005')
    print(field('product'))

def trial(sha):
    require(digest('trial.uf2')==sha,'Trial digest mismatch')
    raw=Path('trial.uf2').read_bytes()
    require(0<len(raw)<1024*1024 and len(raw)%512==0,'Unexpected trial format')
    for offset in range(0,len(raw),512):
        require(struct.unpack_from('<8I',raw,offset)==(
            0x0a324655,0x9e5d5157,0x2000,0x20000000+offset//2,256,
            offset//512,len(raw)//512,0xe48bff59),'Only contiguous SRAM writes are allowed')
    enter_boot()
    identify()
    try:
        tool('load','-v','-x','trial.uf2')
        wait_for('0009')
        print('Trial:',field('product'))
    except Exception:
        if pid()=='000f':
            tool('reboot')
        raise

def main():
    os.umask(0o077)
    require(os.uname().nodename==TARGET['hostname'],'Wrong host')
    require(digest('picotool')=='9d5543b0218323751dce3946ae3390efa69ad9fd6600030e6ba265ffb2223a35','Unexpected picotool')
    cmd=sys.argv[1]
    if cmd=='backup':
        backup()
    elif cmd=='trial':
        trial(sys.argv[2])
    elif cmd=='info':
        print(pid(),field('product'))
        if pid()=='000f':
            print(tool('info','-d'))
    elif cmd=='flash':
        flash('darwin.bin',sys.argv[2],sys.argv[3])
    elif cmd=='restore-original' and len(sys.argv)==3:
        flash('original.bin',sys.argv[2],sys.argv[2])
    elif cmd=='reboot' and pid()=='000f':
        print(tool('reboot'))
    else:
        raise SystemExit('Invalid command or state')

if __name__=='__main__':
    main()
