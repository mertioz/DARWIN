"""Exercise the data migration on real impressions, isolated from production."""
from pathlib import Path
import tempfile
import gzip
import json
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'host'))
from storage import Archive,unpacked
from correction import apply_verified_v2
from discoveries import Discoveries
import schema

class Migration(unittest.TestCase):
    def test_corrected_records(self):
        raw=[json.loads(line) for line in gzip.decompress(
              (ROOT/'tests/fixtures/revision-1.ndjson.gz').read_bytes()).splitlines()]
        current=next((ROOT/'data/physical/milestones').glob('*.ndjson.gz'))
        with gzip.open(current,'rb') as lines:
            reference=[json.loads(lines.readline()) for _ in raw]
        with tempfile.TemporaryDirectory() as name:
            d=Path(name)
            (d/'corrected.ndjson.gz').write_bytes(gzip.compress(b'\n'.join(map(schema.compact,reference))))
            a=Archive(name)
            try:
                Discoveries(a,True)
                for record in raw:
                    a.insert(record,utc=1797430010)
                bad=Path(name)/'bad.gz'
                items=reference[:5]
                items[4]['arms'][0]['leaders'][1]['cell']['cost']+=1
                bad.write_bytes(gzip.compress(b'\n'.join(map(schema.compact,items))))
                with self.assertRaises(ValueError):apply_verified_v2(a,bad)
                self.assertEqual(a.audit(1),raw[0])
                items[4]['arms'][0]['leaders'][1]['cell']['cost']-=1
                for _ in range(2):apply_verified_v2(a,d/'corrected.ndjson.gz')
                for i,rec in enumerate(raw):
                    row=a.db.execute('SELECT payload,sha FROM original_v1 WHERE serial=?',(i+1,)).fetchone()
                    self.assertEqual(unpacked(*row),rec)
                    self.assertEqual(a.audit(i+1),reference[i])
                self.assertEqual(a.db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
            finally:
                a.close()

if __name__=='__main__':unittest.main()
