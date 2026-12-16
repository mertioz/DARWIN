"""Operator recovery only. Writes the inactive checkpoint slot, never the active one."""
import hashlib
from pathlib import Path
import struct
import sys
import zlib
from board import enter_boot,identify,tool,wait_for,pid,require,digest
from link import Link

def main():
    current,seq,crc=map(int,sys.argv[1:4])
    require(0<=current<24,'Slot')
    require(digest('picotool')=='9d5543b0218323751dce3946ae3390efa69ad9fd6600030e6ba265ffb2223a35','Unexpected picotool')
    raw=Path('prepared.dwn').read_bytes()
    require(len(raw)==89688 and hashlib.sha256(raw).hexdigest()==sys.argv[4],'Transfer')
    magic,version,size,check,n,gen,header=struct.unpack_from('<IIIIQQI',raw)
    require(magic==0x44575231 and version==65537 and size==89432 and n>seq,'Header')
    require(header==zlib.crc32(raw[:32]) and check==zlib.crc32(raw[256:]),'CRC')
    require(struct.unpack_from('<I',raw,256+48)[0]==1,'Unpaused state')
    link=Link()
    status=link.request('STATUS')
    link.close()
    require(status['paused'] and status['slot']==current and status['seq']==seq and status['crc']==crc,
            'Checkpoint changed')
    target=(current+1)%24
    addr=0x10100000+target*0x20000
    require(0x10100000<=addr and addr+len(raw)<=0x10400000 and target!=current,'Range')
    enter_boot()
    try:
        identify()
        tool('load','-v','prepared.dwn','-t','bin','-o',hex(addr))
    finally:
        if pid()=='000f':tool('reboot')
    wait_for('0009')
    print('Checkpoint loaded to slot',target,'at generation',gen)

if __name__=='__main__':
    main()
