"""Smoke tests that run on a clean checkout, with no board and no credentials."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'host'),str(ROOT/'research')]
from collect import PUBLISHED,records
from replay import replay
from target import load_target
import schema

class Publication(unittest.TestCase):
    def test_examples_are_reproducible(self):
        for identity in (113162754,213732612):
            d=json.loads((ROOT/f'examples/programme-{identity}.json').read_bytes())
            program,results=replay(d)
            self.assertEqual(d['leader']['cell']['id'],identity)
            self.assertEqual(results['proof'],d['score'])
            if identity==113162754:
                memory=[0]*4
                for x in ('00100','11100','00000'):
                    answer,memory=program.step(1,[int(b) for b in x],memory)
                self.assertEqual(answer,1)  # Known counterexample: the requested bit was zero.

    def test_physical_series(self):
        status=json.loads((PUBLISHED/'status.json').read_bytes())
        series=json.loads((PUBLISHED/'series.json').read_bytes())
        total=0
        for i,rec in enumerate(records(PUBLISHED),1):
            schema.record(rec,i)
            self.assertEqual(rec['arms'][0]['gen'],schema.expected_gen(i))
            self.assertEqual(series[i-1]['gen'],schema.expected_gen(i))
            for arm,letter in zip(rec['arms'],('a','b')):
                self.assertEqual(arm['leaders'][7]['ood'][7],series[i-1][letter+'_ood'])
                self.assertEqual(arm['leaders'][6]['ood'][6],series[i-1][letter+'_novel'])
                total+=len(arm['leaders'])
        self.assertEqual(total,6880)
        self.assertEqual(i,status['cursor'])
        self.assertEqual(i,len(series))

    def test_native_prefix_when_built(self):
        path=ROOT/'build/short.ndjson'
        if not path.exists():
            self.skipTest('Run lab run 0x6d31ac47 128 first')
        samples=[json.loads(line) for line in path.read_text('utf-8-sig').splitlines()]
        self.assertEqual(len(samples),3)
        for actual,expected in zip(samples,records(PUBLISHED)):
            self.assertEqual(actual,expected)

    def test_target_is_explicit_and_bounded(self):
        settings=dict(ssh='my-lab',hostname='lab-pi',usb='1-1.3',serial='0123456789abcdef')
        with tempfile.TemporaryDirectory() as name:
            path=Path(name)/'target.json'
            with self.assertRaises(ValueError):load_target(path)
            path.write_text(json.dumps(settings))
            self.assertEqual(load_target(path),settings)
            for k,v in (('serial','not-a-chip'),('usb','../other'),('ssh','-invalid'),
                        ('hostname','bad name'),('token','not a supported field')):
                path.write_text(json.dumps({**settings,k:v}))
                with self.assertRaises(ValueError):
                    load_target(path)

if __name__=='__main__':unittest.main()
