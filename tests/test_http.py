import json,threading,tempfile,unittest,urllib.request,urllib.error
from backend.engine import Engine
from backend.server import Server,TOKEN
class HTTPTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.engine=Engine(self.tmp.name+'/db.sqlite');self.server=Server(('127.0.0.1',0),self.engine)
  self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.base='http://127.0.0.1:'+str(self.server.server_port)
 def tearDown(self):self.server.shutdown();self.server.server_close();self.thread.join();self.engine.close();self.tmp.cleanup()
 def call(self,path,body=None,token=TOKEN,origin=None,key='http-key-12345'):
  headers={'Content-Type':'application/json','X-Terminal-Token':token,'Idempotency-Key':key}
  if origin:headers['Origin']=origin
  req=urllib.request.Request(self.base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
  try:
   with urllib.request.urlopen(req,timeout=2) as r:return r.status,r.read(),r.headers
  except urllib.error.HTTPError as e:return e.code,e.read(),e.headers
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
