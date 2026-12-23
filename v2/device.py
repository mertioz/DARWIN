"""Pico maintenance without mounting block devices. Staged beside picotool."""
import os,sys,contextlib,io
from pathlib import Path
from v2board import (require,tool,wait_for,digest,identify,enter_boot,TARGET,ORIGINAL,SIZE,pid)
os.umask(0o077)
require(os.uname().nodename==TARGET['hostname'],'Host mismatch')
require(digest('picotool')=='9d5543b0218323751dce3946ae3390efa69ad9fd6600030e6ba265ffb2223a35','picotool mismatch')
require(Path('bootsel.id').is_file() and ORIGINAL.stat().st_size==SIZE and
        digest(ORIGINAL)==Path('original.sha256').read_text().strip()==sys.argv[2],'Initial backup mismatch')
action=sys.argv[1]
dump=Path('darwin-v1-full.bin')
require(action in ('freeze','v2','v1'),'Bad action')
if action=='freeze':
    require(not dump.exists() and not Path('v1-stage.bin').exists(),'A freeze already exists')
else:
    require(dump.stat().st_size==SIZE and digest(dump)==sys.argv[3],'Frozen image mismatch')
    image='v2.bin' if action=='v2' else 'darwin.bin'
    payload=Path(image).read_bytes()
    require(digest(image)==sys.argv[4] and b'DARWIN Pico 2 W' in payload and
            8192<len(payload)<=512*1024,'Image mismatch')
    if action=='v1': require(dump.read_bytes().startswith(payload),'Not the frozen V1')
enter_boot()
with contextlib.redirect_stdout(io.StringIO()):
    identify()
try:
    if action=='freeze':
        tool('save','-a','-v','v1-stage.bin')
        part=Path('v1-stage.bin')
        require(part.stat().st_size==SIZE,'Incomplete image')
        with part.open('rb') as f: os.fsync(f.fileno())
        part.rename(dump)
        print(digest(dump))
    else:
        tool('load','-v','-u',image)
        print('Program verified',digest(image))
finally:
    if pid()=='000f':
        tool('reboot')
        wait_for('0009')
