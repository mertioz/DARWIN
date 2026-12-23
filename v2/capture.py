"""Authenticated read-only capture. A fixed endpoint is selected before download."""
from migrate import NEW,Client,require,ROOT,hashlib,ssh,json
import gzip,sys
def collect(out):
    out.mkdir(exist_ok=True,parents=True)
    with Client() as c:
        begin=c.call('status')
        assert begin['online'] and begin['status']['version']==131072 and not begin['archive_fault']
        cursor=begin['cursor']
        assert cursor==begin['status']['serial'] and begin['archive']['first_raw']==1
        data=[]; after=0
        while after<cursor:
            rows=c.call('records',after=after,limit=min(16,cursor-after))
            require(rows and all(z['serial']==after+j+1 for j,z in enumerate(rows)),'Gap')
            data+=rows;after=data[-1]['serial']
        for k in ('events','health','daily','discoveries','reviews','backups','series','archive'):
            x=c.call(k)
            (out/(k+'.json')).write_text(json.dumps(x,indent=2)+'\n','ascii')
            if k=='backups':
                for b in x:
                    raw=c.call('snapshot',name=b['name'],raw=True)
                    require(hashlib.sha256(raw).hexdigest()==b['sha256'],'Invalid snapshot digest')
                    (out/b['name']).write_bytes(raw)
        closure=c.call('status')
    (out/'records.ndjson.gz').write_bytes(gzip.compress(b''.join(json.dumps(z,separators=(',',':')).encode()+b'\n' for z in data),mtime=0))
    for k,item in [('status',begin),('after-copy',closure)]:
        (out/(k+'.json')).write_text(json.dumps(item,indent=2)+'\n','ascii')
    metrics=ssh("LC_ALL=C; date -Is; systemctl is-active darwin-lab; systemctl is-enabled darwin-lab; systemctl show darwin-lab -p MemoryCurrent -p MemoryMax -p CPUQuotaPerSecUSec -p CPUUsageNSec -p TasksCurrent -p NRestarts; du -sb /opt/darwin darwin-install; systemctl --failed --no-legend | wc -l; cat /proc/device-tree/model").decode().replace(chr(0),'')
    (out/'pi.txt').write_text(metrics,'utf8')
    print(begin['now'],begin['status']['gen'],cursor,begin['errors'],begin['gaps'],begin['status']['engine_us'],flush=True)
if __name__=='__main__': collect(NEW/('cut' if '--cut' in sys.argv else 'interim'))
