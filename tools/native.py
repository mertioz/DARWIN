"""Build the portable C engine and tests. No SDK, GitHub or device required."""
import argparse
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/host'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cc',default=os.getenv('CC','cc'))
    parser.add_argument('--test',action='store_true',help='also run VM and flash tests')
    args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    suffix='.exe' if os.name=='nt' else ''
    opts=[args.cc,'-std=c11','-Wall','-Wextra','-Wpedantic','-Werror','-O3',
          '-fno-strict-aliasing','-Icore',*[str(p.relative_to(ROOT)) for p in sorted((ROOT/'core').glob('*.c'))]]
    targets={'lab':['tools/lab.c']}
    if args.test:
        targets.update(test_core=['tests/test_core.c'],
                       test_storage=['-Itests/mock','-Ifirmware','firmware/storage.c','tests/test_storage.c'])
    for name,inputs in targets.items():
        binary=OUT/(name+suffix)
        subprocess.run([*opts,*inputs,'-o',str(binary)],cwd=ROOT,check=True)
        if name!='lab':
            subprocess.run([str(binary)],cwd=ROOT,check=True)
        else:
            print('Built',binary.relative_to(ROOT),flush=True)

if __name__=='__main__':
    main()
