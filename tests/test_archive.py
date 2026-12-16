from contextlib import closing
import json
import gzip
import struct
import zlib
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'host'))
import schema
from storage import Archive,unpacked
from discoveries import Discoveries,fingerprint

def synthetic_snapshot():
    # This fixture only exercises framing and checksums. C tests cover a real
    # population and the flash write path, independently of any user's backups.
    body=bytearray(schema.SIZE)
    struct.pack_into('<IIQQ',body,0,schema.VERSION,schema.SEED,1,1)
    header=bytearray(256)
    struct.pack_into('<IIIIQQ',header,0,0x44575231,schema.VERSION,len(body),zlib.crc32(body),1,0)
    struct.pack_into('<I',header,32,zlib.crc32(header[:32]))
    return bytes(header+body)

class StoreTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)
        self.store=Archive(self.path)
        self.alerts=Discoveries(self.store,True)
        dataset=next((ROOT/'data/physical/milestones').glob('*.ndjson.gz'))
        with gzip.open(dataset,'rb') as lines:
            self.record=next(json.loads(line) for i,line in enumerate(lines,1) if i==111)
        self.proofs=json.loads((ROOT/'tests/fixtures/proofs.json').read_bytes())
        self.sent=[]
    def tearDown(self):
        self.store.close()
        self.temp.cleanup()
    def wire(self,cmd):
        parts=cmd.split()
        if parts[0]=='PROOF':
            return self.proofs[int(parts[-1])]
        self.assertEqual(parts[0],'ARCHIVED')
        self.assertFalse(self.store.db.in_transaction)
        # A concurrent reader sees the full export before acknowledgement.
        with closing(sqlite3.connect(self.store.path)) as reader:
            p=reader.execute('SELECT payload,sha FROM discoveries WHERE serial=?',(int(parts[1]),)).fetchone()
            self.assertEqual(unpacked(*p)['proofs'],self.proofs)
            files=list(self.alerts.vault.glob('*.json'))
            self.assertEqual(len(files),1)
            self.assertEqual(json.loads(files[0].read_bytes())['proofs'],self.proofs)
        self.sent.append(cmd)
        return {'ok':True}
    def fake_next(self,serial,gain=200):
        # Synthetic follow-up, persisted only in a temporary directory.
        self.record['serial']=serial
        for a,p in zip(self.record['arms'],self.proofs):
            a['gen']=schema.expected_gen(serial)
            a['epoch']=a['gen']//32768-1
            p['serial']=serial
        p=self.proofs[0]
        p['mean']+=gain
        p['rounds']=[v+gain for v in p['rounds']]
        p['tasks'][1]+=gain*6
        p['behavior'][0]+=1
        self.store.insert(self.record)
    def test_records(self):
        self.assertTrue(self.store.insert(self.record))
        self.assertFalse(self.store.insert(self.record))
        self.assertEqual(self.store.audit(111),self.record)
        self.assertEqual(self.store.series()[0]['a_ood'],self.record['arms'][0]['leaders'][7]['ood'][7])
        self.assertEqual(self.store.rows('SELECT n FROM diary')[0]['n'],1)
        self.record['arms'][0]['grafts']+=1
        with self.assertRaises(ValueError): self.store.insert(self.record)
        self.record['arms'][0]['leaders'][0]['cell']['g']='ff1234'
        with self.assertRaises(ValueError): self.store.insert(self.record)
        self.assertEqual(self.sent,[])
    def test_alert_is_committed_and_unique(self):
        self.store.insert(self.record)
        self.assertEqual(self.alerts.review(111,self.wire),'reference')
        self.assertIsNone(self.alerts.review(111,self.wire))
        self.assertIsNone(self.alerts.review(110,self.wire))
        self.assertEqual(self.sent,[])
        self.fake_next(116)
        self.assertEqual(self.alerts.review(116,self.wire),'gain')
        self.assertEqual(len(self.sent),1)
        self.assertTrue(self.sent[0].endswith(' 80'))
        self.alerts.observe(dict(busy=0,serial=116,errors=0,tones=11,requested=11,stops=0))
        self.assertEqual(self.alerts.list()[0]['signal'],'complete')
        self.fake_next(121)
        self.assertEqual(self.alerts.review(121,self.wire),'duplicate')
        self.assertEqual(len(self.sent),1)
        self.store.close()
        self.store=Archive(self.path)
        self.alerts=Discoveries(self.store,True)
        self.assertIsNone(self.alerts.review(116,self.wire))
        self.assertEqual(len(self.sent),1)
    def test_bad_confirmation_and_silent_mode(self):
        self.store.insert(self.record)
        self.proofs[0]['crc']^=1
        with self.assertRaises(ValueError):self.alerts.review(111,self.wire)
        self.proofs[0]['crc']^=1
        self.alerts.review(111,self.wire)
        self.alerts.set('quiet')
        self.assertEqual(self.alerts.settings()['ms'],40)
        self.alerts.set('off')
        self.fake_next(116)
        self.assertEqual(self.alerts.review(116,self.wire),'gain')
        self.assertEqual(self.sent,[])
        self.assertEqual(self.alerts.list()[0]['signal'],'muted')
        self.alerts.set('on')
        self.assertIsNone(self.alerts.review(116,self.wire))
        self.assertEqual(self.sent,[])
    def test_no_sound_after_failed_reread(self):
        self.store.insert(self.record)
        self.alerts.review(111,self.wire)
        self.fake_next(116)
        with patch('discoveries.sqlite3.connect',side_effect=sqlite3.OperationalError()):
            with self.assertRaises(sqlite3.OperationalError):self.alerts.review(116,self.wire)
        self.assertEqual(self.sent,[])
        self.assertIsNone(self.alerts.review(116,self.wire))
    def test_no_signal_uncommissioned(self):
        self.alerts=Discoveries(self.store,False)
        self.assertFalse(self.alerts.settings()['enabled'])
        self.assertIn('error',self.alerts.set('on'))
        self.store.insert(self.record)
        self.alerts.review(111,self.wire)
        self.fake_next(116)
        self.alerts.review(116,self.wire)
        self.assertEqual(self.sent,[])
    def test_plateau(self):
        self.store.insert(self.record);self.alerts.review(111,self.wire)
        self.fake_next(116,50)
        self.assertEqual(self.alerts.review(116,self.wire),'plateau')
        self.assertEqual(self.sent,[])
    def test_snapshot(self):
        buf=synthetic_snapshot()
        meta=self.store.save_snapshot(buf)
        self.assertEqual(self.store.read_snapshot(meta['name']),buf)
        self.assertEqual(self.store.read_snapshot('../science.sqlite'),None)
        for i in (0,25,32,456,86000):
            bad=bytearray(buf);bad[i]^=1
            with self.assertRaises(ValueError):self.store.save_snapshot(bad)
        self.assertEqual(len(self.store.snapshots()),1)
        (self.store.folder/meta['name']).write_bytes(bad)
        with self.assertRaises(ValueError):self.store.read_snapshot(meta['name'])
        self.store.refresh_snapshots()
        self.assertEqual(self.store.bad_snapshots,1)
    def test_gc(self):
        for i in range(1,21):
            self.record['serial']=i
            for arm in self.record['arms']:
                arm['gen']=schema.expected_gen(i)
                arm['epoch']=max(0,arm['gen']-1)//32768
            self.store.insert(self.record)
        with patch('storage.KEEP_RAW',5),patch('storage.KEEP_SERIES',10):
            self.store.maintain()
        self.assertIsNone(self.store.audit(15))
        self.assertEqual(self.store.audit(11)['serial'],11)
        self.assertEqual(self.store.summary()['first_final'],6)
        self.assertEqual(len(self.store.series()),10)
        self.assertEqual(self.store.summary()['first_raw'],16)
        self.assertEqual(self.store.db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
    def test_semantic_hash(self):
        # Unused gene and irrelevant pin changes cannot create a novelty.
        a=bytes([0,1,14,0,0,0,0,0x55,0,1,2])
        b=bytes([0,2,14,0,0,0,0,0x55,0,4,0,0x66,2,3,4])
        self.assertEqual(fingerprint(a.hex()),fingerprint(b.hex()))
        self.assertNotEqual(fingerprint(a.hex()),fingerprint(a.hex().replace('5500','5501')))
if __name__=='__main__':
    unittest.main()
