"""Create an offline reproduction bundle with an explicit inclusion list."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/DARWIN-V2-preuves.zip'
def pack():
    items={}
    def add(p,asname=None):
        path=ROOT/p
        name=asname or Path(p).as_posix()
        assert path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(ROOT)
        assert 'private/' not in name and '.key' not in name and 'target.json' not in name
        items[name]=path.read_bytes()
    for p in ['LICENSE','NOTICE','THIRD_PARTY.md','.gitattributes','CMakeLists.txt','docs/rapport.md',
              'research/exhaustive.py','research/collect.py','tests/test_storage.c','tests/test_core.c',
              'data/controls/conventional.csv','output/pdf/DARWIN-V2-Rapport-scientifique.pdf']:
        add(p)
    for folder in ('core','firmware','host','v2','tests/mock','data/physical/milestones','docs/licenses'):
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts:add(p.relative_to(ROOT))
    for name in ('native.py','pi.py','target.py','upgrade.py','client.py','observatory.py','deploy.py','replay.py',
                 'lab.c','build.ps1','requirements-windows.txt','admin.py'):
        add('tools/'+name)
    add('ops/board.py');add('v2/README.md','README.md');add('v2/verify.py','verify.py')
    for p in ('core.log','unit.log','analysis.json','stress.json','effects.json','legacy.json','deployment.json',
              'transfer.csv','cycles.csv','long.csv','browser/ui.json'):
        add('results/v2/'+p)
    r=ROOT/'results/v2'
    for folder in ['replicates','physical','physical/cut','exit']:
        for p in (r/folder).iterdir():
            if p.is_file() and p.suffix in ('.gz','.csv','.json','.dwn','.txt'):add(p.relative_to(ROOT))
    for k in ('private/access.key','private/target.json'):
        if (ROOT/k).is_file():
            s=(ROOT/k).read_bytes().strip()
            assert not any(s in data for data in items.values())
    sums=''.join(f'{hashlib.sha256(items[k]).hexdigest()}  {k}\n' for k in sorted(items))
    with ZipFile(OUT,'w',ZIP_DEFLATED,compresslevel=7) as z:
        for k in sorted(items): z.writestr(k,items[k])
        z.writestr('SHA256SUMS',sums)
    with tempfile.TemporaryDirectory(dir=ROOT/'tmp') as tmp:
        with ZipFile(OUT) as z:
            assert z.testzip() is None
            z.extractall(tmp)
        subprocess.run([sys.executable,'verify.py'],cwd=tmp,check=True)
    sha=hashlib.sha256(OUT.read_bytes()).hexdigest()
    OUT.with_suffix('.zip.sha256').write_text(sha+'  '+OUT.name+'\n','ascii')
    print(sha,OUT.stat().st_size)
if __name__=='__main__':pack()
