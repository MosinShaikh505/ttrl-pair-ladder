import unittest
from backend.backup_readiness import assess
class ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.claims=dict(created_at=1000,sequence=1,archive_sha256='a'*64,owner_key_sha256='b'*64)
        self.proof=dict(valid=True,latest_digest_pinned=True,archive_sha256='a'*64,checkpoint_sha256='c'*64,sequence=1)
        self.report=dict(kind='ISOLATED_SIGNED_RECOVERY_REHEARSAL',passed=True,archive_sha256='a'*64,
            checkpoint_sha256='c'*64,owner_key_sha256='b'*64,sequence=1,latest_checkpoint_pinned=True,
            account_state_preserved=True,journals_preserved=True,resumed_strategy=False,
            production_database_opened=False,restored_copy_retained=False,completed_at_unix=1100)
    def check(self,now=1200):return assess(self.claims,self.proof,self.report,now)
    def test_current_exact_local_evidence(self):self.assertEqual(self.check()['status'],'LOCAL_CHECKS_PASS');self.assertFalse(self.check()['production_ready'])
    def test_missing_and_legacy_report(self):
        self.assertIn('REHEARSAL_MISSING',assess(self.claims,self.proof,None,1200)['reasons'])
        self.report.pop('completed_at_unix');self.assertIn('REHEARSAL_TIME_MISSING',self.check()['reasons'])
    def test_old_backup_and_rehearsal(self):
        reasons=self.check(100000)['reasons'];self.assertIn('BACKUP_TOO_OLD',reasons);self.assertIn('REHEARSAL_TOO_OLD',reasons)
    def test_wrong_archive_and_failed_report(self):
        self.report['archive_sha256']='d'*64;self.assertIn('REHEARSAL_BINDING_MISMATCH',self.check()['reasons'])
        self.report['passed']=False;self.assertNotEqual(self.check()['status'],'LOCAL_CHECKS_PASS')
    def test_future_clock_and_nonfinite(self):
        self.assertIn('CHECKPOINT_CLOCK_FUTURE',self.check(900)['reasons'])
        for now in (float('nan'),True):
            with self.assertRaises(ValueError):self.check(now)
    def test_unpinned_and_invalid_policy_refused(self):
        self.proof['latest_digest_pinned']=False
        with self.assertRaises(ValueError):self.check()
        self.proof['latest_digest_pinned']=True
        with self.assertRaises(ValueError):assess(self.claims,self.proof,self.report,1200,max_backup_hours=0)
    def test_exact_age_boundary_passes(self):
        self.report['completed_at_unix']=1000
        self.assertEqual(self.check(87400)['status'],'LOCAL_CHECKS_PASS')
    def test_boolean_success_is_not_integer_or_string(self):
        for value in (1,'true'):
            self.report['passed']=value
            self.assertIn('REHEARSAL_BINDING_MISMATCH',self.check()['reasons'])
    def test_proof_binding_mismatch_refused(self):
        self.proof['archive_sha256']='e'*64
        with self.assertRaisesRegex(ValueError,'binding mismatch'):self.check()
    def test_rehearsal_future_and_before_checkpoint(self):
        for stamp in (999,1300):
            self.report['completed_at_unix']=stamp
            self.assertIn('REHEARSAL_CLOCK_INVALID',self.check()['reasons'])
