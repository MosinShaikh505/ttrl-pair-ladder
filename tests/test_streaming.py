import copy,json,tempfile,threading,time,unittest
from unittest.mock import patch
from backend.streaming import StreamBooks,observe,URL
from backend.research import ResearchService
from backend.engine import Engine
from backend.market import PolymarketReader
from tests.authority_fixture import AuthorityFixture

class StreamTests(unittest.TestCase):
 def setUp(self):
  self.market=dict(id='c1',tokens=['1','2'],outcomes=['UP','DOWN'])
  self.books=StreamBooks(self.market);self.now=time.time()
 def event(self,token='1',**changes):
  e=dict(event_type='book',asset_id=token,market='c1',timestamp=str(self.now*1000),bids=[dict(price='.4',size='10')],asks=[dict(price='.6',size='10')]);e.update(changes);return e
 def seed(self):
  for t in ('1','2'):self.books.apply(self.event(t),self.now)
 def test_waits_for_both_snapshots(self):
  self.books.apply(self.event(),self.now);self.assertEqual(self.books.public(self.now),{});self.books.apply(self.event('2'),self.now);self.assertEqual(len(self.books.public(self.now)),2)
 def test_delta_upsert_and_delete(self):
  self.seed()
  e=dict(event_type='price_change',market='c1',timestamp=str(self.now*1000),price_changes=[dict(asset_id='1',side='BUY',price='.45',size='5'),dict(asset_id='1',side='BUY',price='.4',size='0')]);self.books.apply(e,self.now)
  self.assertEqual(self.books.public(self.now)['UP']['bids'],[[.45,5.]])
 def test_atomic_reject_crossed_delta(self):
  self.seed();before=copy.deepcopy(self.books.books)
  with self.assertRaises(ValueError):self.books.apply(dict(event_type='price_change',market='c1',timestamp=str(self.now*1000),price_changes=[dict(asset_id='1',side='BUY',price='.7',size='5')]),self.now)
  self.assertEqual(before,self.books.books)
 def test_delta_requires_snapshot(self):
  with self.assertRaises(ValueError):self.books.apply(dict(event_type='price_change',market='c1',timestamp=str(self.now*1000),price_changes=[dict(asset_id='1',side='BUY',price='.4',size='5')]),self.now)
 def test_stale_clears_public_books(self):
  self.seed();self.assertEqual(self.books.public(self.now+16),{})
 def test_wrong_identity_and_timestamp(self):
  for changes in [dict(market='evil'),dict(asset_id='3'),dict(timestamp='NaN'),dict(timestamp=str((self.now-16)*1000)),dict(bids=[dict(price='NaN',size='1')])]:
   with self.subTest(changes=changes),self.assertRaises((ValueError,ArithmeticError)):self.books.apply(self.event(**changes),self.now)
 def test_timestamp_regression(self):
  self.seed()
  with self.assertRaises(ValueError):self.books.apply(self.event(timestamp=str((self.now-1)*1000)),self.now)
 def test_irrelevant_event_does_not_refresh(self):
  self.seed();before=dict(self.books.stamps);self.assertFalse(self.books.apply(dict(event_type='last_trade_price'),self.now));self.assertEqual(before,self.books.stamps)
 def test_depth_bound(self):
  with self.assertRaises(ValueError):self.books.apply(self.event(bids=[{}]*10001),self.now)
 def test_scope_and_revocation_during_receive(self):
  with tempfile.TemporaryDirectory() as tmp:
   auth=AuthorityFixture(tmp);engine=Engine(tmp+'/paper.db');service=ResearchService(engine,auth.policy)
   try:
    with self.assertRaises(PermissionError):service.start(auth.client_key,auth.grant(),'btc-updown-5m-test',stream=True)
    permit=auth.grant(scopes=['polymarket.read','polymarket.stream']);service.start(auth.client_key,permit,'btc-updown-5m-test',stream=True)
    job=copy.deepcopy(service.job);generation=service.generation;test=self
    class Socket:
     sent=[]
     def __enter__(self):return self
     def __exit__(self,*args):pass
     def send(self,msg):self.sent.append(json.loads(msg))
     def recv(self,timeout):
      auth.config['revoked_grants']=['test-grant-1'];auth.save();return json.dumps([test.event(),test.event('2')])
    socket=Socket();reader=PolymarketReader()
    def discover(slug):reader.market=test.market;return reader.market
    with patch.object(reader,'discover',side_effect=discover),self.assertRaises(PermissionError):observe(service,job,generation,reader,lambda:socket)
    self.assertEqual(socket.sent,[dict(assets_ids=['1','2'],type='market')]);self.assertEqual(service.reader.books,{})
    self.assertEqual(engine.db.execute('SELECT COUNT(*) FROM research_observations').fetchone()[0],0)
   finally:engine.close()
 def test_stop_and_publish_do_not_change_paper_balance(self):
  with tempfile.TemporaryDirectory() as tmp:
   auth=AuthorityFixture(tmp);engine=Engine(tmp+'/paper.db');service=ResearchService(engine,auth.policy)
   try:
    permit=auth.grant(scopes=['polymarket.read','polymarket.stream']);service.start(auth.client_key,permit,'btc-updown-5m-test',stream=True)
    job=copy.deepcopy(service.job);reader=PolymarketReader();test=self;before=engine.snapshot()['cash']
    class Socket:
     count=0
     def __enter__(self):return self
     def __exit__(self,*args):pass
     def send(self,msg):pass
     def recv(self,timeout):
      self.count+=1
      if self.count==1:return json.dumps([test.event(),test.event('2')])
      service.stop_job(auth.client_key,permit);return 'PONG'
    def discover(slug):reader.market=test.market;return reader.market
    with patch.object(reader,'discover',side_effect=discover):observe(service,job,service.generation,reader,Socket)
    self.assertEqual(service.reader.books,{});self.assertEqual(engine.snapshot()['cash'],before)
    row=engine.db.execute('SELECT payload FROM research_observations').fetchone();self.assertEqual(json.loads(row[0])['transport'],'websocket');self.assertNotIn(auth.client_key,row[0]);self.assertNotIn(permit,row[0])
   finally:engine.close()
 def test_real_loopback_websocket_handshake(self):
  from websockets.sync.server import serve
  from websockets.sync.client import connect
  with tempfile.TemporaryDirectory() as tmp:
   auth=AuthorityFixture(tmp);engine=Engine(tmp+'/paper.db');service=ResearchService(engine,auth.policy);received=[]
   permit=auth.grant(scopes=['polymarket.read','polymarket.stream']);service.start(auth.client_key,permit,'btc-updown-5m-test',stream=True)
   reader=PolymarketReader()
   def handler(socket):
    received.append(json.loads(socket.recv(timeout=2)));socket.send(json.dumps([self.event(),self.event('2')]))
    from websockets.exceptions import ConnectionClosedOK
    try:socket.recv(timeout=2)
    except ConnectionClosedOK:pass
   server=serve(handler,'127.0.0.1',0);thread=threading.Thread(target=server.serve_forever);thread.start()
   def discover(slug):reader.market=self.market;return reader.market
   # Real local socket protocol; production endpoint cannot be overridden by requests.
   def connector():return connect('ws://127.0.0.1:'+str(server.socket.getsockname()[1]),proxy=None,close_timeout=.1)
   def stop_after_publish():
    deadline=time.monotonic()+2
    while time.monotonic()<deadline:
     with service.lock:
      if service.reader.books:service.stop_job(auth.client_key,permit);return
     time.sleep(.01)
    service.stop.set()
   stopper=threading.Thread(target=stop_after_publish);stopper.start()
   try:
    with patch.object(reader,'discover',side_effect=discover):observe(service,copy.deepcopy(service.job),service.generation,reader,connector)
    self.assertEqual(received,[dict(assets_ids=['1','2'],type='market')]);self.assertEqual(engine.db.execute('SELECT COUNT(*) FROM research_observations').fetchone()[0],1)
   finally:
    service.stop.set();stopper.join();server.shutdown();thread.join();engine.close()
 def test_handshake_denial_stops_automatic_retry(self):
  from types import SimpleNamespace
  class Denied(Exception):response=SimpleNamespace(status_code=403)
  with tempfile.TemporaryDirectory() as tmp:
   auth=AuthorityFixture(tmp);engine=Engine(tmp+'/paper.db');service=ResearchService(engine,auth.policy)
   try:
    service.start(auth.client_key,auth.grant(scopes=['polymarket.read','polymarket.stream']),'btc-updown-5m-test',stream=True)
    with patch('backend.streaming.observe',side_effect=Denied('Provider refused')):service.poll_once()
    self.assertIsNone(service.job);self.assertEqual(service.reader.books,{});self.assertEqual(service.status,'BLOCKED')
   finally:engine.close()
