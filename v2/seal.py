"""One-off, authenticated V1 export AFTER the V1 writer has stopped.
Only staged during migration. The anonymous temporary file closes on exit.
"""
from pathlib import Path
import tempfile,tarfile,os
cache=None
def piece(home,offset):
    global cache
    if cache is None:
        if offset: raise ValueError('Start at zero')
        root=home.parent
        tmp=tempfile.TemporaryFile(dir=home)
        with tarfile.open(fileobj=tmp,mode='w') as archive:
            for d in (root,root/'snapshots',root/'programmes'):
                if not d.is_dir() or d.is_symlink(): raise ValueError('Unexpected directory')
                for p in sorted(d.iterdir()):
                    if not p.is_file() or p.is_symlink(): continue
                    if p.stat().st_size>64*1024**2: raise ValueError('Unexpected file')
                    archive.add(p,arcname=p.relative_to(root).as_posix(),recursive=False)
        if tmp.tell()>96*1024**2: raise ValueError('Unexpected bundle')
        cache=tmp
    cache.seek(offset)
    return cache.read(512*1024)
