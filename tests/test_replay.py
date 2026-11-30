import copy,json,tempfile,time,unittest
from unittest.mock import patch
from backend.replay import replay
from backend.engine import Engine
from backend.research import ResearchService
from backend.access import AccessDenied
from tests.authority_fixture import AuthorityFixture

class ReplayTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.engine=Engine(self.tmp.name+'/db');self.auth=AuthorityFixture(self.tmp.name);ResearchService(self.engine,self.auth.policy);self.slug='btc-updown-5m-test';self.permit=self.auth.grant(scopes=['polymarket.read','research.replay'])
 def tearDown(self):self.engine.close();self.tmp.cleanup()
 def insert(self,account='owner',device='desktop-1',slug=None):
  p=dict(transport='websocket',secret='NEVER EXPOSE',market=dict(market=dict(id='c1',slug=slug or self.slug,question='Sample',private_key='NEVER EXPOSE'),books=dict(UP=dict(token='1',timestamp=time.time(),bids=[[.4,5]],asks=[[.6,5]],secret='NEVER EXPOSE'))),binance=dict(BTC=dict(product='BTCUSDT',price=1)),reference_spot=dict(BTC=dict(price=2)))
  with self.engine.lock:
   self.engine.db.execute('INSERT INTO research_observations(account_id,device_id,grant_id,received_at,payload) VALUES(?,?,?,?,?)',(account,device,'old-grant',100,json.dumps(p)));self.engine.db.commit()
 def read(self,**kwargs):return replay(self.engine,self.auth.policy,self.auth.client_key,self.permit,self.slug,**kwargs)
 def test_scope_required(self):
  self.permit=self.auth.grant()
  with self.assertRaises(AccessDenied):self.read()
 def test_empty(self):self.assertEqual(self.read()['frames'],[])
 def test_projection_scopes_and_ledger_isolation(self):
  self.insert();before=copy.deepcopy(self.engine.s);r=self.read();raw=json.dumps(r);self.assertNotIn('NEVER EXPOSE',raw);self.assertNotIn('binance',r['frames'][0]);self.assertNotIn('reference_spot',r['frames'][0]);self.assertEqual(self.engine.s,before);self.assertEqual(r['execution'],'DISABLED')
 def test_optional_reference_approval(self):
  self.insert();self.permit=self.auth.grant(scopes=['polymarket.read','research.replay','binance.read','spot.read']);self.assertIn('binance',self.read()['frames'][0]);self.assertIn('reference_spot',self.read()['frames'][0])
 def test_account_device_and_market_isolation(self):
  self.insert(account='other');self.insert(device='other');self.insert(slug='other-market');self.insert();self.assertEqual(len(self.read()['frames']),1)
 def test_frozen_pagination(self):
  self.insert();self.insert();a=self.read(limit=1);self.insert();b=self.read(limit=1,after=a['next_after_id'],through=a['through_id']);self.assertTrue(a['has_more']);self.assertFalse(b['has_more']);self.assertEqual(b['through_id'],a['through_id']);self.assertGreater(b['frames'][0]['observation_id'],a['frames'][0]['observation_id'])
 def test_deterministic_checksum_and_content_change(self):
  self.insert();a=self.read();self.assertEqual(a,self.read())
  with self.engine.lock:self.engine.db.execute('UPDATE research_observations SET received_at=101');self.engine.db.commit()
  self.assertNotEqual(a['page_sha256'],self.read()['page_sha256'])
 def test_bad_cursor_and_limits(self):
  for args in [dict(after=-1),dict(after=True),dict(limit=0),dict(limit=201),dict(limit=True),dict(after=3,through=1),dict(through='3'),dict(after=2**64),dict(through=2**64)]:
   with self.subTest(args=args),self.assertRaises(ValueError):self.read(**args)
 def test_revocation_during_read(self):
  self.insert();original=self.auth.policy.authorize;calls=[]
  def check(*args,**kw):
   calls.append(args[2])
   if len(calls)==3:self.auth.config['revoked_grants']=['test-grant-1'];self.auth.save()
   return original(*args,**kw)
  with patch.object(self.auth.policy,'authorize',side_effect=check),self.assertRaises(AccessDenied):self.read()
 def test_wrong_slug_refused(self):
  with self.assertRaises(AccessDenied):replay(self.engine,self.auth.policy,self.auth.client_key,self.permit,'unapproved-market')
 def test_malformed_json_not_replayed(self):
  with self.engine.lock:self.engine.db.execute("INSERT INTO research_observations(account_id,device_id,grant_id,received_at,payload) VALUES('owner','desktop-1','old',100,'{bad')");self.engine.db.commit()
  self.assertEqual(self.read()['frames'],[])
