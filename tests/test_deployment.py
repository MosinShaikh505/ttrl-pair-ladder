import os,tempfile,unittest
from unittest.mock import patch
from backend.access import AccessDenied
from backend.deployment import DeploymentLicense
from tests.deployment_fixture import DeploymentFixture
class DeploymentTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.f=DeploymentFixture(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def test_default_locked(self):
  with self.assertRaises(AccessDenied):DeploymentLicense().check()
 def test_registered_signed_installation(self):self.assertTrue(self.f.policy.check()['licensed']);self.assertFalse(self.f.policy.check()['live_execution'])
 def test_license_without_private_installation_key_denied(self):
  self.f.path.unlink()
  with self.assertRaises(AccessDenied):self.f.policy.check()
 def test_different_private_key_denied(self):
  other=DeploymentFixture(self.tmp.name+'/other');self.f.policy.key_path=other.path
  with self.assertRaises(AccessDenied):self.f.policy.check()
 def test_expired_and_live_and_changed_code_denied(self):
  for kwargs in [dict(expires_at=1),dict(mode='LIVE'),dict(runtime_digest='0'*64),dict(installation_id='other')]:
   self.f.issue(**kwargs)
   with self.subTest(kwargs=kwargs),self.assertRaises(AccessDenied):self.f.policy.check()
 def test_revocation_rechecked_without_cache(self):
  self.f.policy.check();self.f.authority.config['revoked_licenses']=['test-license-1'];self.f.authority.save()
  with self.assertRaises(AccessDenied):self.f.policy.check()
 def test_installation_disabled(self):
  self.f.authority.config['installations'][0]['enabled']=False;self.f.authority.save()
  with self.assertRaises(AccessDenied):self.f.policy.check()
 def test_tampered_or_malformed_license(self):
  self.f.license_path.write_text('bad.bad')
  with self.assertRaises(AccessDenied):self.f.policy.check()
 def test_epoch_invalidation(self):
  self.f.authority.config['epoch']=2;self.f.authority.save()
  with self.assertRaises(AccessDenied):self.f.policy.check()
 def test_self_issued_other_root_cannot_match_owner_pin(self):
  other=DeploymentFixture(self.tmp.name+'/other');self.f.policy.trust=other.authority.policy
  with self.assertRaises(AccessDenied):self.f.policy.check()
 def test_key_permissions_fail_closed(self):
  if os.name!='posix':self.skipTest('POSIX permissions')
  os.chmod(self.f.path,0o644)
  with self.assertRaises(AccessDenied):self.f.policy.check()
 def test_release_changed_after_success(self):
  self.f.policy.check()
  with patch('backend.deployment.runtime_digest',return_value='different'),self.assertRaises(AccessDenied):self.f.policy.check()
