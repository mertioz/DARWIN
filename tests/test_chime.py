"""Execute the built PIO words in a deliberately small reference interpreter."""
from pathlib import Path
import hashlib
import json
import re
import unittest

HEADER=Path(__file__).resolve().parents[1]/'build/pico/chime.pio.h'

def signal(count,loud,stuck=None):
    fixture=json.loads(Path(__file__).with_name('fixtures').joinpath('chime.json').read_bytes())
    source=Path(__file__).resolve().parents[1]/'firmware/chime.pio'
    assert hashlib.sha256(source.read_bytes()).hexdigest()==fixture['source_sha256']
    words=fixture['words']
    if HEADER.exists():
        built=[int(v,16) for v in re.findall(r'^\s+(0x[0-9a-f]{4}), //',HEADER.read_text(),re.M)]
        assert words==built
    assert len(words)==23
    x=y=pin=clock=pc=0
    history=[]
    osr=count-1+(256 if loud else 0)
    for _ in range(5000):
        op=words[pc]
        pc+=1
        ins=op>>13
        arg=(op>>5)&7
        imm=op&31
        if ins==7:
            assert arg==0
            if pin!=imm:
                history.append((clock,imm))
            pin=imm
        elif ins==3:
            val=osr&((1<<imm)-1)
            osr>>=imm
            if arg==1: x=val
            elif arg==2: y=val
            else: raise AssertionError('OUT')
        elif ins==0:
            take=arg==0 or (arg==3 and y==0) or (arg==6 and (pin if stuck is None else stuck))
            if arg==2:
                take=x!=0
                x-=1
            if take: pc=imm
        elif ins==5:
            success=bool(op&8)
        elif ins==4:
            if not (op&128):
                assert pin==0
                return history,success
        else: raise AssertionError(op)
        clock+=1+((op>>8)&31)
    raise AssertionError('Unbounded PIO')

class Timings(unittest.TestCase):
    def test_exact_pulses(self):
        for count in (54,108,162,216):
            for loud in (False,True):
                history,ok=signal(count,loud)
                self.assertTrue(ok)
                self.assertEqual(len(history),count*2)
                for i in range(count):
                    self.assertEqual(history[2*i][0]-history[0][0],32*i)
                    self.assertEqual(history[2*i+1][0]-history[2*i][0],16 if loud else 8)
    def test_fail_closed(self):
        for stuck in (0,1):
            for loud in (False,True):
                history,ok=signal(216,loud,stuck)
                self.assertFalse(ok)
                self.assertEqual(len(history),2)
                self.assertEqual(history[-1][1],0)

if __name__=='__main__':
    unittest.main()
