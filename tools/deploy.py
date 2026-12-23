"""Deploy only DARWIN's observer. Activated atomically without sudo."""
from pathlib import Path
import hashlib
import io
import re
import secrets
import sys
import tarfile
import time
from pi import ROOT,send,ssh

def package(v2=False,seal=False):
    buf=io.BytesIO()
    host=ROOT/'host'
    paths=sorted(p for p in host.rglob('*') if p.is_file() and p.suffix in
                 ('.py','.js','.css','.svg','.html','.woff2') and '__pycache__' not in p.parts)
    with tarfile.open(fileobj=buf,mode='w') as archive:
        if v2:
            for name in (['cumulative.py','seal.py'] if seal else ['cumulative.py']):
                data=(ROOT/'v2'/name).read_bytes() if name=='seal.py' else b'# Isolated V2 release\n'
                member=tarfile.TarInfo(name)
                member.size=len(data)
                member.mode=0o640
                archive.addfile(member,io.BytesIO(data))
        for path in paths:
            relative=path.relative_to(host).as_posix()
            if not re.fullmatch(r'[a-z0-9._/-]+',relative) or '..' in relative:
                raise ValueError(relative)
            blob=path.read_bytes()
            h=tarfile.TarInfo(relative)
            h.mode=0o640
            h.size=len(blob)
            archive.addfile(h,io.BytesIO(blob))
    raw=buf.getvalue()
    if len(raw)>1024**2:
        raise IOError('Release too large')
    return raw,hashlib.sha256(raw).hexdigest()

def keyfile():
    local=ROOT/'private/access.key'
    remote=ssh('if test -f /opt/darwin/access.key; then cat /opt/darwin/access.key; fi').strip()
    if not remote:
        local.parent.mkdir(exist_ok=True)
        local.write_bytes(secrets.token_urlsafe(32).encode('ascii'))
        send(local,'/opt/darwin/access.key','640')
    else:
        if not re.fullmatch(rb'[A-Za-z0-9_-]{43}',remote):
            raise RuntimeError('Unexpected key format')
        local.parent.mkdir(exist_ok=True)
        local.write_bytes(remote)

def deploy(initial=False,v2=False,seal=False):
    keyfile()
    pkg,sha=package(v2,seal)
    tag='r-'+sha[:16]
    print('Release',tag,sha)
    stage=f'''set -eu
cd /opt/darwin
umask 027
if ! test -d '{tag}'; then
  test "$(find . -maxdepth 1 -type d -name 'r-*' | wc -l)" -lt 32
  cat > payload.tar
  test "$(sha256sum payload.tar | cut -d' ' -f1)" = '{sha}'
  stage=.stage-{sha[:16]}-$$
  mkdir "$stage"
  mkdir "$stage/web"
  tar --no-same-owner -xf payload.tar -C "$stage"
  test -s "$stage/server.py"
  test "$(stat -c '%G' "$stage/server.py")" = darwin-lab
  mv -T "$stage" '{tag}'
  unlink payload.tar
else
  cat >/dev/null
fi
stat -c '%a %G %n' access.key {tag} {tag}/server.py
'''
    print(ssh(stage,pkg).decode())
    if initial:
        ssh('test ! -L /opt/darwin/current && touch darwin-install/release-usb')
        for _ in range(12):
            if ssh("if pgrep -u \"$(id -u)\" -fx 'python3 bridge.py' >/dev/null; then echo running; fi").strip()!=b'running':
                break
            time.sleep(.5)
        ssh('''set -eu
umask 027
cd /opt/darwin
test -s "$HOME/darwin-install/first.ndjson"
test ! -f initial.ndjson
cat "$HOME/darwin-install/first.ndjson" > initial.ndjson
cat "$HOME/darwin-install/commission.snapshot" > commission.snapshot
chmod 640 initial.ndjson commission.snapshot
''')
    print(ssh(f'''set -eu
cd /opt/darwin
ln -sfn '{tag}' .incoming
mv -Tf .incoming current
readlink current
''').decode())

if __name__=='__main__':
    deploy('--initial' in sys.argv,'--v2' in sys.argv)
