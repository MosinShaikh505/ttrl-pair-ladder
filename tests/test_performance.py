import hashlib,json,sqlite3,tempfile,threading,unittest
from unittest.mock import patch
from backend.access import AccessPolicy,AccessDenied
from backend.concurrency import parallel_reads
from backend.engine import Engine,encode
from backend.market import fixture,_round_path,PolymarketReader
from backend.performance import PublicSnapshotHub
from authority_fixture import AuthorityFixture

class SnapshotTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.path=self.tmp.name+'/cache.sqlite';self.e=Engine(self.path);self.h=PublicSnapshotHub(self.e,AccessPolicy())
 def tearDown(self):self.e.close();self.tmp.cleanup()
 def test_unchanged_viewers_share_one_verified_build(self):
  with patch.object(self.e,'snapshot',wraps=self.e.snapshot) as snap:
   a=self.h.frame();b=self.h.frame();self.assertEqual(a,b);self.assertEqual(snap.call_count,1)
  self.assertEqual(self.h.stats()['cache_hits'],1)
 def test_successful_command_invalidates_snapshot(self):
  self.h.frame();self.e.command('cache-run-key',dict(action='run'));s=json.loads(self.h.frame());self.assertTrue(s['running']);self.assertEqual(self.h.stats()['core_builds'],2)
 def test_advance_invalidates_tick(self):
  self.h.frame();self.e.advance(1);self.assertEqual(json.loads(self.h.frame())['tick'],1)
 def test_new_session_invalidates_account(self):
  old=json.loads(self.h.frame())['session'];self.e.command('cache-new-key',dict(action='new_session'));self.assertNotEqual(json.loads(self.h.frame())['session'],old)
 def test_same_connection_journal_tampering_invalidates_verified_frame(self):
  self.e.command('cache-fill-key',dict(action='order',asset='BTC',side='UP',qty=5,limit=.99));self.assertTrue(json.loads(self.h.frame())['audit']['valid'])
  self.e.db.execute("UPDATE events SET payload='{}'");self.e.db.commit();self.assertFalse(json.loads(self.h.frame())['audit']['valid'])
 def test_external_connection_tampering_invalidates_verified_frame(self):
  self.e.command('cache-ext-key',dict(action='pause'));self.assertTrue(json.loads(self.h.frame())['audit']['valid'])
  other=sqlite3.connect(self.path);other.execute("UPDATE events SET payload='{}'");other.commit();other.close()
  self.assertFalse(json.loads(self.h.frame())['audit']['valid'])
 def test_caller_cannot_mutate_shared_frame(self):
  first=self.h.frame();data=json.loads(first);data['cash']=999999
  self.assertEqual(json.loads(self.h.frame())['cash'],10000);self.assertIsInstance(first,bytes)
 def test_legacy_research_fields_never_enter_shared_cache(self):
  self.e.reader.market={'question':'restricted'};self.e.reader.books={'Up':{'private':'quote'}}
  data=json.loads(self.h.frame());self.assertEqual(data['live']['books'],{});self.assertIsNone(data['live']['market'])
 def test_fresh_public_policy_after_suspend_without_engine_change(self):
  f=AuthorityFixture(self.tmp.name);h=PublicSnapshotHub(self.e,f.policy);self.assertTrue(json.loads(h.frame())['access']['research_configured'])
  f.config['disabled']=True;f.save();self.assertFalse(json.loads(h.frame())['access']['research_configured']);self.assertEqual(h.stats()['core_builds'],1)
 def test_cached_public_frame_does_not_cache_protected_permission(self):
  f=AuthorityFixture(self.tmp.name);grant=f.grant();h=PublicSnapshotHub(self.e,f.policy);h.frame();f.policy.authorize(f.client_key,grant,'polymarket.read')
  f.config['revoked_grants']=['test-grant-1'];f.save();h.frame()
  with self.assertRaises(AccessDenied):f.policy.authorize(f.client_key,grant,'polymarket.read')

class RevisionNotificationTests(unittest.TestCase):
 def test_committed_change_wakes_waiting_viewer(self):
  with tempfile.TemporaryDirectory() as directory:
   e=Engine(directory+'/notify.sqlite');revision=e._revision;ready=threading.Event();woke=threading.Event()
   def wait():
    with e.changed:
     ready.set()
     if e.changed.wait_for(lambda:e._revision!=revision,timeout=2):woke.set()
   t=threading.Thread(target=wait);t.start();self.assertTrue(ready.wait(1));e.command('notify-viewer-key',dict(action='pause'));t.join(2);self.assertTrue(woke.is_set());e.close()
 def test_frame_carries_committed_revision(self):
  with tempfile.TemporaryDirectory() as directory:
   e=Engine(directory+'/revision.sqlite');h=PublicSnapshotHub(e,AccessPolicy());frame,revision=h.frame_and_revision();self.assertEqual(revision,e._revision);self.assertEqual(json.loads(frame)['tick'],0);e.close()

class FixtureCacheTests(unittest.TestCase):
 def test_600_tick_output_identical_to_preoptimization_baseline(self):
  digest=hashlib.sha256()
  for tick in range(600):
   f=fixture(tick);data={a:{**{k:v for k,v in m.items() if k!='books'},'books':{s:b.public() for s,b in m['books'].items()}} for a,m in f.items()};digest.update(encode(data).encode())
  self.assertEqual(digest.hexdigest(),'825e46cd6adf873dc1cd090b0681a982761006f2c53887858b67ce80c56f1501')
 def test_books_remain_independently_mutable(self):
  a=fixture(50);a['BTC']['books']['UP'].asks[0][1]=999999;self.assertNotEqual(fixture(50)['BTC']['books']['UP'].asks[0][1],999999)
 def test_round_cache_is_bounded_and_path_immutable(self):
  for i in range(20):fixture(i*300)
  self.assertLessEqual(_round_path.cache_info().currsize,16);self.assertIsInstance(_round_path(0,0),tuple)
 def test_api_feed_does_not_expose_future_path(self):self.assertNotIn('path',fixture(10)['BTC'])

class ParallelReadTests(unittest.TestCase):
 def test_bounded_three_way_concurrency(self):
  lock=threading.Lock();barrier=threading.Barrier(3);active=0;peak=0
  def task(i):
   nonlocal active,peak
   with lock:active+=1;peak=max(peak,active)
   try:barrier.wait(timeout=2);return i*2
   finally:
    with lock:active-=1
  self.assertEqual(parallel_reads(task,range(6),max_workers=99),[0,2,4,6,8,10]);self.assertEqual(peak,3)
 def test_empty_input_does_not_invoke_reader(self):self.assertEqual(parallel_reads(lambda _:(_ for _ in ()).throw(AssertionError()),[]),[])
 def test_failure_waits_for_other_inflight_reads(self):
  barrier=threading.Barrier(2);done=threading.Event()
  def task(i):
   barrier.wait(timeout=2)
   if i==0:raise ValueError('provider failed')
   done.set();return i
  with self.assertRaises(ValueError):parallel_reads(task,[0,1])
  self.assertTrue(done.is_set())
 def test_both_outcome_books_read_concurrently_and_validated(self):
  r=PolymarketReader();r.market=dict(id='c1',outcomes=['Up','Down'],tokens=['1','2']);barrier=threading.Barrier(2)
  def get(base,path,params):
   import time
   barrier.wait(timeout=2);return dict(asset_id=params['token_id'],market='c1',timestamp=int(time.time()*1000),bids=[dict(price='.4',size='5')],asks=[dict(price='.5',size='5')])
  with patch('backend.market.PolymarketReader.get',side_effect=get):r.poll()
  self.assertEqual(set(r.public()['books']),{'Up','Down'})
if __name__=='__main__':unittest.main()
