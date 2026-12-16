"""Strict SSH transport. Uses no stored password and needs no SFTP subsystem."""
from pathlib import Path
import hashlib
import re
import shlex
import subprocess
import sys
from target import load_target

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = ROOT/'private/target.json'
NATIVE = ROOT/'build/host'/('lab.exe' if sys.platform=='win32' else 'lab')

def ssh_command():
    alias=load_target(SETTINGS)['ssh']
    return ['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
            '-o', 'ConnectTimeout=10', '-o', 'ServerAliveInterval=20',alias]

def ssh(cmd, data=b'', timeout=120):
    return subprocess.run([*ssh_command(),cmd],input=data,stdout=subprocess.PIPE,
                          check=True,timeout=timeout).stdout

def send(filename, dest, mode='600'):
    blob = Path(filename).read_bytes()
    target = shlex.quote(dest)
    sha = hashlib.sha256(blob).hexdigest()
    if not re.fullmatch(r'(?:darwin-install/|/opt/darwin/)[a-zA-Z0-9_.-]+',dest) or '..' in dest:
        raise ValueError('DARWIN path required')
    if mode not in ('600','640','700'):
        raise ValueError('Unexpected mode')
    ssh(f'umask 077; set -e; cat > {target}.new; '
        f'test "$(sha256sum {target}.new | cut -d" " -f1)" = {sha}; '
        f'chmod {mode} {target}.new; mv -T {target}.new {target}',blob)
    return sha

def fetch(filename, dest, size=None):
    if not filename.startswith('darwin-install/') or '..' in filename:
        raise ValueError('DARWIN path required')
    remote = shlex.quote(filename)
    sha = ssh('sha256sum '+remote).split()[0].decode()
    data = ssh('cat '+remote)
    if (size and len(data)!=size) or hashlib.sha256(data).hexdigest()!=sha:
        raise IOError('Download verification failed')
    dest = Path(dest)
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists() and dest.read_bytes()!=data:
        raise FileExistsError(dest)
    dest.write_bytes(data)
    if hashlib.sha256(dest.read_bytes()).hexdigest()!=sha:
        raise IOError('Disk verification failed')
    return sha

def board(*args):
    return ssh('cd darwin-install && nice -n 15 python3 board.py ' + shlex.join(args)).decode()

def authorize():
    device=load_target(SETTINGS)
    ssh('umask 077; mkdir -p darwin-install')
    sha=send(ROOT/'ops/prepare-pi.sh','darwin-install/prepare-pi.sh')
    # Execute only a byte-identical copy of the script that was reviewed locally.
    params=shlex.join([device['hostname'],device['usb'],device['serial']])
    cmd=(f"cd darwin-install && echo '{sha}  prepare-pi.sh' | sha256sum -c - && "
         f"sudo /bin/bash ./prepare-pi.sh {params}")
    base=ssh_command()
    subprocess.run([*base[:-1],'-t',base[-1],cmd],check=True)

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv)>1 else 'help'
    if cmd=='authorize':
        authorize()
    elif cmd=='stage':
        ssh('umask 077; mkdir -p darwin-install')
        # Refuse to reassign a maintenance directory carrying a different backup.
        remote=ssh('if test -f darwin-install/target.json; then cat darwin-install/target.json; fi')
        if remote:
            import json
            previous=json.loads(remote)
            current=load_target(SETTINGS)
            if any(previous.get(k)!=current[k] for k in ('serial','hostname','usb')):
                raise RuntimeError('Another target is already staged')
        send(SETTINGS,'darwin-install/target.json')
        send(ROOT/'tools/target.py','darwin-install/target.py')
        send(ROOT/'.tools/pi-tool/picotool/picotool','darwin-install/picotool','700')
        send(ROOT/'ops/board.py','darwin-install/board.py')
        send(ROOT/'host/link.py','darwin-install/link.py')
    elif cmd=='trial':
        digest=send(ROOT/'build/trial/darwin.uf2','darwin-install/trial.uf2')
        print(board('trial',digest))
    elif cmd=='usb':
        print(ssh('cd darwin-install && python3 link.py '+shlex.join(sys.argv[2:])).decode(),end='')
    elif cmd=='backup':
        print(board('backup'))
        checksum=fetch('darwin-install/original.bin',ROOT/'private/original.bin',4*1024*1024)
        (ROOT/'private/original.sha256').write_text(checksum+'  original.bin\n',encoding='ascii')
        print('Original verified locally:',checksum)
    elif cmd=='flash':
        original=hashlib.sha256((ROOT/'private/original.bin').read_bytes()).hexdigest()
        if original != (ROOT/'private/original.sha256').read_text().split()[0]:
            raise RuntimeError('Invalid original image')
        binary=ROOT/'build/pico/darwin.bin'
        digest=send(binary,'darwin-install/darwin.bin')
        print(board('flash',digest,original))
    elif cmd=='board':
        print(board(*sys.argv[2:]))
    else:
        raise SystemExit('authorize | stage | backup | trial | flash | board info | usb STATUS')
