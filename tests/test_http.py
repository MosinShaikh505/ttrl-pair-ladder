import json,threading,tempfile,unittest,urllib.request,urllib.error
from pathlib import Path
from backend.operator_auth import OperatorAuth,credential
from backend.engine import Engine
from backend.server import Server,TOKEN
from tests.deployment_fixture import DeploymentFixture
class HTTPTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.engine=Engine(self.tmp.name+'/db.sqlite');self.deployment=DeploymentFixture(self.tmp.name);self.operator_path=Path(self.tmp.name)/'operator-account.json';self.operator_path.write_text(json.dumps(credential('test-only-operator-password')));self.operator_path.chmod(0o600);self.operator=OperatorAuth(self.operator_path);self.cookie='ttrl_operator='+self.operator.login('test-only-operator-password');self.server=Server(('127.0.0.1',0),self.engine,deployment=self.deployment.policy,operator=self.operator)
  self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.base='http://127.0.0.1:'+str(self.server.server_port)
 def tearDown(self):self.server.shutdown();self.server.server_close();self.thread.join();self.engine.close();self.tmp.cleanup()
 def call(self,path,body=None,token=TOKEN,origin=None,key='http-key-12345'):
  headers={'Content-Type':'application/json','X-Terminal-Token':token,'Idempotency-Key':key,'Cookie':self.cookie}
  if origin:headers['Origin']=origin
  req=urllib.request.Request(self.base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
  try:
   with urllib.request.urlopen(req,timeout=2) as r:return r.status,r.read(),r.headers
  except urllib.error.HTTPError as e:return e.code,e.read(),e.headers
 def test_https_enforcement_and_trusted_proxy_headers(self):
  self.server.require_https=True
  self.assertEqual(self.call('/api/state')[0],426)
  req=urllib.request.Request(self.base+'/api/state',headers={'Cookie':self.cookie,'X-Forwarded-Proto':'https'})
  with urllib.request.urlopen(req) as response:self.assertEqual(response.status,200);self.assertIn('max-age',response.headers['Strict-Transport-Security'])
  self.server.trusted_proxies=set()
  with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(req)
  self.assertEqual(error.exception.code,426)
 def test_https_login_cookie_is_secure(self):
  self.server.require_https=True
  req=urllib.request.Request(self.base+'/api/operator/login',data=b'{"password":"test-only-operator-password"}',headers={'Content-Type':'application/json','X-Forwarded-Proto':'https'})
  with urllib.request.urlopen(req) as response:self.assertIn('; Secure',response.headers['Set-Cookie'])
 def test_automated_paper_requires_independent_scope(self):
  self.assertEqual(self.call('/api/research/strategy',{'action':'start','slug':'btc-updown-5m-test'})[0],403)
  self.assertEqual(self.call('/api/research/strategy',{'action':'start','mode':'LIVE'})[0],403)
  self.assertEqual(self.call('/api/research/strategy',{'action':'pause'})[0],200)
 def test_rotation_requires_founder_and_does_not_promote_execution(self):
  self.assertEqual(self.call('/api/research/rotation',{'action':'start','markets':['btc-updown-5m-test']})[0],403)
  self.assertEqual(self.call('/api/research/rotation',{'action':'start','mode':'LIVE'})[0],403)
  self.assertEqual(self.call('/api/research/rotation',{'action':'pause'})[0],200)
  for path in ['/api/research/rotation','/api/research/paper?slug=test','/api/research/strategy?slug=test']:
   self.assertEqual(self.call(path)[0],403)
 def test_saved_evaluation_history_needs_independent_approval(self):
  self.assertEqual(self.call('/api/research/evaluations',{'action':'list','symbol':'SOLUSDT'})[0],403)
  self.assertEqual(self.call('/api/research/evaluations',{'action':'load','symbol':'SOLUSDT','id':'f'*32})[0],403)
 def test_walk_forward_endpoints_keep_demo_and_approved_data_separate(self):
  status,body,_=self.call('/api/lab/evaluate',{'asset':'SOL'})
  self.assertEqual(status,200);self.assertIn('SYNTHETIC',json.loads(body)['provenance'])
  self.assertEqual(self.call('/api/research/evaluate',{'symbol':'SOLUSDT'})[0],403)
  self.assertEqual(self.call('/api/lab/evaluate',{'asset':'SOL'},token='')[0],403)
 def test_observed_paper_needs_separate_scope_and_cannot_promote(self):
  self.assertEqual(self.call('/api/research/paper',{'action':'create','slug':'btc-updown-5m-test'})[0],403)
  self.assertEqual(self.call('/api/research/paper',{'action':'create','slug':'btc-updown-5m-test','mode':'LIVE'})[0],403)
 def test_raw_archive_endpoints_need_independent_grant(self):
  self.assertEqual(self.call('/api/research/raw/runs',{'slug':'btc-updown-5m-test'})[0],403)
  self.assertEqual(self.call('/api/research/raw/verify',{'slug':'btc-updown-5m-test','run_id':'a'*32})[0],403)
 def test_reachable_client_without_login_denied(self):
  for path in ['/api/session','/api/state','/api/export','/api/access','/api/events']:
   with self.subTest(path=path):
    with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(self.base+path)
    self.assertEqual(error.exception.code,401)
 def test_http_login_cookie_and_logout(self):
  req=urllib.request.Request(self.base+'/api/operator/login',data=b'{"password":"test-only-operator-password"}',headers={'Content-Type':'application/json'})
  with urllib.request.urlopen(req) as response:
   cookie=response.headers['Set-Cookie'];self.assertIn('HttpOnly',cookie);self.assertIn('SameSite=Strict',cookie);token=json.load(response)['token']
  self.cookie=cookie.split(';')[0]
  self.assertEqual(self.call('/api/command',{'action':'run'},token=token)[0],200)
  self.assertEqual(self.call('/api/operator/logout',{},token=token)[0],200)
  self.assertEqual(self.call('/api/state')[0],401)
 def test_open_stream_locks_after_operator_logout(self):
  with urllib.request.urlopen(urllib.request.Request(self.base+'/api/events',headers={'Cookie':self.cookie}),timeout=3) as stream:
   self.assertTrue(stream.readline().startswith(b'data: '));stream.readline();self.operator.logout(self.cookie)
   self.assertEqual(stream.readline(),b'event: operator_locked\n')
 def test_http_wrong_password_and_cross_origin_login_denied(self):
  self.assertEqual(self.call('/api/operator/login',{'password':'wrong-password-long-enough'})[0],401)
  self.assertEqual(self.call('/api/operator/login',{'password':'test-only-operator-password'},origin='https://evil.example')[0],403)
 def test_runtime_accounting_corruption_blocks_command(self):
  self.engine.s['cash']='999999'
  self.assertEqual(self.call('/api/command',{'action':'run'})[0],422)
  self.assertFalse(self.engine.s['running'])
 def test_revoked_deployment_blocks_state_and_commands(self):
  self.assertEqual(self.call('/api/state')[0],200)
  self.deployment.authority.config['revoked_licenses']=['test-license-1'];self.deployment.authority.save()
  self.assertEqual(self.call('/api/state')[0],423);self.assertEqual(self.call('/api/command',dict(action='run'))[0],423)
 def test_enforcement_halts_running_session(self):
  self.engine.command('license-run-001',dict(action='run'));self.deployment.license_path.unlink();self.assertFalse(self.server.enforce_deployment());self.assertTrue(self.engine.s['killed']);self.assertFalse(self.engine.s['running']);self.assertTrue(self.server.research.stop.is_set());self.assertTrue(self.engine.audit()['valid'])
 def test_open_stream_receives_lock_event_on_revocation(self):
  with urllib.request.urlopen(urllib.request.Request(self.base+'/api/events',headers={'Cookie':self.cookie}),timeout=3) as stream:
   self.assertTrue(stream.readline().startswith(b'data: '));stream.readline()
   self.deployment.authority.config['revoked_licenses']=['test-license-1'];self.deployment.authority.save();self.server.enforce_deployment()
   self.assertEqual(stream.readline(),b'event: license_locked\n');self.assertIn(b'locked',stream.readline())
 def test_bad_host_is_rejected(self):
  req=urllib.request.Request(self.base+'/api/state',headers={'Host':'attacker.example'})
  with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(req)
  self.assertEqual(error.exception.code,400)
 def test_duplicate_json_and_transfer_encoding_refused(self):
  headers={'Content-Type':'application/json','X-Terminal-Token':TOKEN,'Cookie':self.cookie}
  req=urllib.request.Request(self.base+'/api/command',data=b'{"action":"run","action":"kill"}',headers=headers)
  with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(req)
  self.assertEqual(error.exception.code,422)
  req=urllib.request.Request(self.base+'/api/command',data=b'{}',headers={**headers,'Transfer-Encoding':'chunked'})
  with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(req)
  self.assertEqual(error.exception.code,422)
 def test_security_headers(self):
  _,_,headers=self.call('/api/state');self.assertIn("frame-ancestors 'none'",headers['Content-Security-Policy']);self.assertEqual(headers['X-Frame-Options'],'DENY')
 def test_rate_limit_enforced(self):
  for _ in range(120):self.server.guard.allow('127.0.0.1','GET')
  self.assertEqual(self.call('/api/state')[0],429)
 def test_research_replay_requires_signed_approval(self):
  self.assertEqual(self.call('/api/research/replay',dict(slug='btc-updown-5m-test'))[0],403)
 def test_strategy_lab_is_synthetic_and_needs_operator_token(self):
  self.assertEqual(self.call('/api/lab/demo',dict(asset='SOL'),token='')[0],403)
  code,body,_=self.call('/api/lab/demo',dict(asset='SOL'));self.assertEqual(code,200);self.assertIn('SYNTHETIC',json.loads(body)['provenance'])
 def test_health_details_need_operator_token(self):
  self.assertEqual(self.call('/api/health/detail',token='')[0],403);self.assertEqual(self.call('/api/health/detail')[0],200)
 def test_spot_research_needs_founder(self):
  self.assertEqual(self.call('/api/research/candles',dict(symbol='SOLUSDT'))[0],403);self.assertEqual(self.call('/api/research/universe',{})[0],403)
 def test_stale_worker_blocks_paper_orders(self):
  self.engine.worker_expected=True;self.engine.worker_heartbeat=0
  self.assertEqual(self.call('/api/command',dict(action='order',asset='BTC',side='UP',qty=1,limit=.6))[0],422)
 def test_health_and_fresh_state(self):
  code,body,_=self.call('/api/health');self.assertEqual(code,200);self.assertEqual(json.loads(body)['execution'],'paper-only')
  code,body,_=self.call('/api/state');self.assertEqual(json.loads(body)['pnl'],0)
 def test_missing_operator_token_blocked(self):self.assertEqual(self.call('/api/command',{'action':'run'},token='')[0],403)
 def test_cross_origin_mutation_blocked(self):self.assertEqual(self.call('/api/command',{'action':'run'},origin='https://evil.example')[0],403)
 def test_cross_site_token_fetch_blocked(self):
  req=urllib.request.Request(self.base+'/api/session',headers={'Sec-Fetch-Site':'cross-site'})
  with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(req)
  self.assertEqual(e.exception.code,403)
 def test_idempotency_through_http(self):
  a=self.call('/api/command',dict(action='order',asset='BTC',side='UP',qty=5,limit=.9));b=self.call('/api/command',dict(action='order',asset='BTC',side='UP',qty=5,limit=.9));self.assertEqual(a[0],200);self.assertEqual(a[1],b[1]);self.assertEqual(len(self.engine.s['fills']),1)
 def test_invalid_order_returns_validation_error(self):self.assertEqual(self.call('/api/command',dict(action='order',asset='BAD',side='UP',qty=1,limit=.5))[0],422)
 def test_export_contains_authoritative_journal(self):
  self.call('/api/command',dict(action='run'));code,body,headers=self.call('/api/export');self.assertEqual(code,200);self.assertIn(b'previous_sha256',body);self.assertIn(b'RUN',body);self.assertIn('text/csv',headers['Content-Type'])
 def test_unknown_api_does_not_fall_back_to_html(self):self.assertEqual(self.call('/api/missing')[0],404)
 def test_static_path_cannot_escape_build(self):self.assertEqual(self.call('/%2e%2e/%2e%2e/backend/engine.py')[0],404)
 def test_demo_operator_token_does_not_unlock_research(self):
  self.assertEqual(self.call('/api/live',{'slug':'btc-updown-5m-test'})[0],403)
 def test_mode_field_cannot_promote_demo_command(self):
  self.assertEqual(self.call('/api/command',{'action':'run','mode':'LIVE'})[0],403)
  self.assertFalse(self.engine.s['running'])
 def test_live_execution_routes_disabled(self):
  for path in ['/api/mode','/api/execute','/api/orders/live']:
   with self.subTest(path=path):self.assertEqual(self.call(path,{'mode':'LIVE'})[0],403)
 def test_public_snapshot_does_not_leak_research_quotes(self):
  self.engine.reader.market={'question':'restricted'};self.engine.reader.books={'Up':{'secret':'quote'}}
  code,body,_=self.call('/api/state');s=json.loads(body)
  self.assertEqual(s['live']['books'],{});self.assertIsNone(s['live']['market']);self.assertFalse(s['access']['live_execution'])
 def test_research_read_requires_founder_approval(self):
  self.assertEqual(self.call('/api/research')[0],403)
 def test_wallet_authorization_requires_founder_grant(self):
  self.assertEqual(self.call('/api/wallet/authorize',{'address':'0x'+'12'*20,'chain_id':56})[0],403)
 def test_performance_endpoint_requires_operator_token(self):
  self.assertEqual(self.call('/api/performance',token='')[0],403)
  code,body,_=self.call('/api/performance');self.assertEqual(code,200);self.assertFalse(json.loads(body)['public_snapshots']['authorization_cache'])
 def test_state_route_uses_shared_serialization(self):
  self.call('/api/state');self.call('/api/state');self.assertGreaterEqual(self.server.public_feed.stats()['cache_hits'],1)
 def test_stream_capacity_is_bounded(self):
  for _ in range(16):self.assertTrue(self.server.stream_slots.acquire(blocking=False))
  try:self.assertEqual(self.call('/api/events')[0],503)
  finally:
   for _ in range(16):self.server.stream_slots.release()
if __name__=='__main__':unittest.main()
