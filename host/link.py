"""Exclusive, bounded, request/response transport. Only the Pico device."""
import fcntl
import json
import os
from pathlib import Path
import select
import termios
import time
import tty

PORT=Path('/dev/darwin-pico')

class Link:
    def __init__(self):
        self.fd=None

    def open(self):
        if self.fd is not None:
            return
        if not PORT.resolve().name.startswith('ttyACM'):
            raise OSError('Pico absent')
        fd=os.open(PORT,os.O_NOCTTY|os.O_RDWR|os.O_NONBLOCK|os.O_CLOEXEC)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            tty.setraw(fd)
            termios.tcflush(fd,termios.TCIOFLUSH)
            time.sleep(.08)
            os.write(fd,b'\n')
        except BaseException:
            os.close(fd)
            raise
        self.fd=fd

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd=None

    def request(self,command,timeout=5.0):
        self.open()
        try:
            buf=(command+'\n').encode('ascii')
            if os.write(self.fd,buf)!=len(buf):
                raise OSError('USB partial write')
            deadline=time.monotonic()+timeout
            line=bytearray()
            while len(line)<=16384:
                left=deadline-time.monotonic()
                if left<=0 or not select.select([self.fd],[],[],left)[0]:
                    raise TimeoutError('Pico timeout')
                b=os.read(self.fd,4096)
                if not b:
                    raise OSError('Pico disconnected')
                line.extend(b)
                if b'\n' in b:
                    if len(line)>16384 or line[-1]!=10:
                        raise ValueError('USB framing')
                    result=json.loads(line)
                    if not isinstance(result,dict):
                        raise ValueError('USB protocol')
                    return result
            raise ValueError('USB frame too long')
        except BaseException:
            self.close()
            raise

if __name__=='__main__':
    import sys
    link=Link()
    try:
        for command in sys.argv[1:]:
            if command.startswith('WAIT='):
                time.sleep(float(command[5:]))
            else:
                print(json.dumps(link.request(command),separators=(',',':')),flush=True)
    finally:
        link.close()
