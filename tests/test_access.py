import json,tempfile,time,unittest
from backend.access import AccessDenied,AccessPolicy
from authority_fixture import AuthorityFixture
class AccessTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.f=AuthorityFixture(self.tmp.name);self.permit=self.f.grant()
 def tearDown(self):self.tmp.cleanup()
 def check(self,permit=None,scope='polymarket.read',market='btc-updown-5m-test',key=None):return self.f.policy.authorize(key or self.f.client_key,permit or self.permit,scope,market)
 def test_no_founder_config_defaults_demo(self):
  p=AccessPolicy();self.assertFalse(p.public()['research_configured'])
  with self.assertRaises(AccessDenied):p.authorize(self.f.client_key,self.permit,'polymarket.read')
 def test_valid_signed_grant(self):self.assertEqual(self.check()['mode'],'RESEARCH_READ_ONLY')
 def test_expired(self):
  with self.assertRaises(AccessDenied):self.check(self.f.grant(expires_at=int(time.time())-1))
 def test_future(self):
  with self.assertRaises(AccessDenied):self.check(self.f.grant(not_before=int(time.time())+600))
 def test_lifetime_capped(self):
  with self.assertRaises(AccessDenied):self.check(self.f.grant(expires_at=int(time.time())+90000))
 def test_signature_tamper(self):
  body,sig=self.permit.split('.');sig=('A' if sig[0]!='A' else 'B')+sig[1:]
  with self.assertRaises(AccessDenied):self.check(body+'.'+sig)
 def test_wrong_client_key(self):
  with self.assertRaises(AccessDenied):self.check(key='x'*64)
 def test_cross_account(self):
  with self.assertRaises(AccessDenied):self.check(self.f.grant(account_id='another'))
 def test_cross_device(self):
  with self.assertRaises(AccessDenied):self.check(self.f.grant(device_id='phone'))
 def test_wrong_market(self):
  with self.assertRaises(AccessDenied):self.check(market='another-market')
 def test_missing_scope(self):
  with self.assertRaises(AccessDenied):self.check(self.f.grant(scopes=['polymarket.read']),scope='spot.read')
 def test_live_mode_even_if_signed_is_disabled(self):
  with self.assertRaises(AccessDenied):self.check(self.f.grant(mode='LIVE'))
 def test_code_digest_mismatch(self):
  with self.assertRaises(AccessDenied):self.check(self.f.grant(strategy_digest='0'*64))
 def test_revoke_reloaded_without_restart(self):
  self.check();self.f.config['revoked_grants']=['test-grant-1'];self.f.save()
  with self.assertRaises(AccessDenied):self.check()
 def test_epoch_bump_invalidates_old_grants(self):
  self.f.config['epoch']=2;self.f.save()
  with self.assertRaises(AccessDenied):self.check()
 def test_disabled_client(self):
  self.f.config['clients'][0]['enabled']=False;self.f.save()
  with self.assertRaises(AccessDenied):self.check()
 def test_global_suspend(self):
  self.f.config['disabled']=True;self.f.save()
  with self.assertRaises(AccessDenied):self.check()
 def test_unavailable_policy_after_valid_request_fails_closed(self):
  self.check();self.f.path.unlink()
  with self.assertRaises(AccessDenied):self.check()
 def test_corrupted_policy_fails_closed(self):
  self.f.path.write_text('{broken')
  with self.assertRaises(AccessDenied):self.check()
 def test_wrong_audience(self):
  with self.assertRaises(AccessDenied):self.check(self.f.grant(audience='other-app'))
 def test_wrong_issuer(self):
  with self.assertRaises(AccessDenied):self.check(self.f.grant(issuer='other-founder'))
 def test_missing_or_malformed_grant(self):
  for permit in ['none','x.y.z','A.A',' ']:
   with self.subTest(permit=permit):
    with self.assertRaises(AccessDenied):self.check(permit)
if __name__=='__main__':unittest.main()
