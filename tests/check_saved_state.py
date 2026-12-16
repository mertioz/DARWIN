"""Match a remotely acknowledged snapshot to the local bytes and C parser."""
from pathlib import Path
import json
import sys
import hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from client import Client
from restore import inspect

def check(label):
    folder=ROOT/'results'/'checkpoint-tests'/label
    folder.mkdir(exist_ok=True,parents=True)
    with Client() as c:
        state=c.call('status')
        s=state['status']
        assert state['online'] and not state['archive_fault'] and not s['paused']
        latest=next(i for i in c.call('backups') if i['seq']==s['seq'] and i['crc']==s['crc'])
        data=c.call('snapshot',name=latest['name'],raw=True)
        assert hashlib.sha256(data).hexdigest()==latest['sha256']
        file=folder/latest['name']
        file.write_bytes(data)
        assert inspect(file)['seq']==s['seq']
        (folder/'status.json').write_text(json.dumps(state,indent=2)+'\n',encoding='ascii')
        print('Saved image',latest['seq'],latest['gen'],'current gen',s['gen'],'age_ms',s['age_ms'])

if __name__=='__main__':check(sys.argv[1] if len(sys.argv)>1 else 'latest')
