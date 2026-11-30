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
if __name__=='__main__':unittest.main()
