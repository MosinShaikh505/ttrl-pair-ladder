import hashlib,json,unittest
from unittest.mock import patch
from tests import test_audit_checkpoint as fixtures
PASSWORD=fixtures.PASSWORD
from backend.recovery_rehearsal import rehearse
class RehearsalTests(unittest.TestCase):
    setUp=fixtures.CheckpointTests.setUp
    tearDown=fixtures.CheckpointTests.tearDown
    def run_rehearsal(self,**kwargs):
        return rehearse(self.archive,PASSWORD,self.path,self.public,hashlib.sha256(self.receipt).hexdigest(),**kwargs)
    def test_preserves_original_running_state_and_cleans_workspace(self):
        before=self.e.snapshot();archive=self.archive.read_bytes();work=self.root/'work';work.mkdir()
        result=self.run_rehearsal(work_parent=work)
        self.assertTrue(result['passed']);self.assertFalse(result['resumed_strategy']);self.assertTrue(result['account_state_preserved']);self.assertEqual(before,self.e.snapshot());self.assertTrue(self.e.s['running']);self.assertEqual(self.archive.read_bytes(),archive);self.assertEqual(list(work.iterdir()),[])
    def test_requires_latest_pin(self):
        for pin in [None,'', '0'*64]:
            with self.assertRaises(ValueError):rehearse(self.archive,PASSWORD,self.path,self.public,pin)
    def test_wrong_password_cleanup(self):
        work=self.root/'work';work.mkdir()
        with self.assertRaises(ValueError):rehearse(self.archive,'incorrect-passphrase',self.path,self.public,hashlib.sha256(self.receipt).hexdigest(),work)
        self.assertEqual(list(work.iterdir()),[])
    def test_ciphertext_tamper_rejected(self):
        data=self.archive.read_bytes();self.archive.write_bytes(data[:-1]+bytes([data[-1]^1]))
        with self.assertRaises(ValueError):self.run_rehearsal()
    def test_wrong_owner_rejected(self):
        self.public.write_text(json.dumps({'schema':1,'public_key':'a'*43}))
        with self.assertRaises(ValueError):self.run_rehearsal()
    def test_report_contains_no_passphrase_or_account_values(self):
        report=json.dumps(self.run_rehearsal());self.assertNotIn(PASSWORD,report);self.assertNotIn(self.e.s['id'],report);self.assertNotIn('cash',report)
    def test_failure_during_startup_cleans_workspace(self):
        work=self.root/'work';work.mkdir()
        with patch('backend.engine.Engine',side_effect=ValueError('startup failure')):
            with self.assertRaisesRegex(ValueError,'startup failure'):self.run_rehearsal(work_parent=work)
        self.assertEqual(list(work.iterdir()),[])
