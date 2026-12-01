import copy
import tempfile
import time
import unittest
from datetime import datetime,timezone
from unittest.mock import patch
from backend.access import AccessDenied
from backend.engine import Engine
from backend.research import ResearchService
from backend.live_paper import ObservedPaper
from backend.paper_strategy import PaperStrategy
from backend.market_rotation import MarketRotation
from backend.market import PolymarketReader
from tests.authority_fixture import AuthorityFixture

MARKETS=['btc-updown-5m-first','btc-updown-5m-next']


class RotationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.a=AuthorityFixture(self.tmp.name);self.e=Engine(self.tmp.name+'/paper.sqlite');self.r=ResearchService(self.e,self.a.policy)
        self.paper=ObservedPaper(self.e,self.a.policy);self.strategy=PaperStrategy(self.paper);self.now=time.time()
        self.rotation=MarketRotation(self.r,self.strategy,clock=lambda:self.now)
        self.permit=self.a.grant(scopes=['polymarket.read','research.rotate','research.paper'],markets=MARKETS)
        self.starts={MARKETS[0]:self.now-100,MARKETS[1]:self.now+10};self.ends={MARKETS[0]:self.now+10,MARKETS[1]:self.now+100}

    def tearDown(self):self.e.close();self.tmp.cleanup()

    def metadata(self,reader,slug):
        reader.market=dict(id='condition-'+slug,slug=slug,tokens=['1','2'],outcomes=['UP','DOWN'],active=True,closed=False,accepting_orders=True,
            start=datetime.fromtimestamp(self.starts[slug],timezone.utc).isoformat(),end=datetime.fromtimestamp(self.ends[slug],timezone.utc).isoformat())
        return reader.market

    def tick(self,discover=None):
        test=self
        def read(reader,slug):return (discover or test.metadata)(reader,slug)
        with patch('backend.market_rotation.PolymarketReader.discover',read):self.rotation.tick()

    def start(self,markets=None,guard=lambda:None):return self.rotation.start(self.a.client_key,self.permit,markets or MARKETS,guard)

    def test_approved_first_market_selected_without_strategy_or_account(self):
        before=self.e.snapshot();self.start();self.tick()
        self.assertEqual(self.r.job['slug'],MARKETS[0]);self.assertEqual(self.strategy.status,'PAUSED')
        self.assertEqual(self.e.db.execute('SELECT COUNT(*) FROM observed_paper_accounts').fetchone()[0],0)
        self.assertEqual(self.e.snapshot()['cash'],before['cash']);self.assertEqual(self.e.snapshot()['audit'],before['audit'])

    def test_market_end_rotates_preserving_unresolved_inventory(self):
        account=self.paper.create(self.a.client_key,self.permit,MARKETS[0])['account']
        metadata=self.metadata(PolymarketReader(),MARKETS[0]);books={o:dict(token=t,timestamp=self.now,bids=[[.4,20]],asks=[[.6,20]]) for o,t in zip(metadata['outcomes'],metadata['tokens'])}
        import json
        self.e.db.execute('INSERT INTO research_observations(account_id,device_id,grant_id,received_at,payload) VALUES(?,?,?,?,?)',('owner','desktop-1','test-grant-1',self.now,json.dumps(dict(market=dict(market=metadata,books=books)))));self.e.db.commit()
        self.paper.order(self.a.client_key,self.permit,MARKETS[0],account,'retained-inventory-order',dict(side='BUY',outcome='UP',qty=5,limit=.61))
        before=self.e.db.execute('SELECT state FROM observed_paper_accounts WHERE id=?',(account,)).fetchone()[0]
        self.start();self.tick();self.now+=11;self.tick()
        self.assertEqual(self.r.job['slug'],MARKETS[1]);self.assertEqual(self.strategy.status,'PAUSED')
        self.assertEqual(self.e.db.execute('SELECT state FROM observed_paper_accounts WHERE id=?',(account,)).fetchone()[0],before)
        self.assertEqual(len(self.rotation.view['completed']),1)
        self.now+=100;self.tick();self.assertEqual(self.rotation.view['status'],'FINISHED');self.assertIsNone(self.r.job)

    def test_future_open_waits_and_does_not_start_early(self):
        self.start([MARKETS[1]]);self.tick();self.assertEqual(self.rotation.view['status'],'WAITING_OPEN');self.assertIsNone(self.r.job)
        self.now+=11;self.tick();self.assertEqual(self.r.job['slug'],MARKETS[1])

    def test_expired_approved_market_skipped_one_metadata_read_per_tick(self):
        self.ends[MARKETS[0]]=self.now-1;self.starts[MARKETS[1]]=self.now-1
        self.start();self.tick();self.assertIsNone(self.r.job);self.assertEqual(self.rotation.view['index'],1)
        self.tick();self.assertEqual(self.r.job['slug'],MARKETS[1])

    def test_missing_rotation_scope_or_unapproved_queue_refused_before_network(self):
        permit=self.a.grant(scopes=['polymarket.read'],markets=MARKETS)
        with self.assertRaises(AccessDenied):self.rotation.start(self.a.client_key,permit,MARKETS,lambda:None)
        with self.assertRaises(AccessDenied):self.start(['unapproved-market'])

    def test_duplicate_and_oversized_queues_refused(self):
        for markets in [[MARKETS[0]]*2,['market-'+str(i) for i in range(11)]]:
            with self.assertRaises(ValueError):self.start(markets)

    def test_revocation_or_operator_loss_pauses_queue(self):
        self.start();self.a.config['revoked_grants']=['test-grant-1'];self.a.save();self.tick();self.assertEqual(self.rotation.view['status'],'PAUSED');self.assertIsNone(self.rotation.job)

    def test_guard_loss_after_network_suppresses_selection(self):
        calls=[]
        def guard():
            calls.append(1)
            if len(calls)>2:raise AccessDenied('Operator session ended')
        self.start(guard=guard);self.tick();self.assertEqual(self.rotation.view['status'],'PAUSED');self.assertIsNone(self.r.job)

    def test_stop_during_metadata_request_suppresses_late_publish(self):
        self.start()
        def cancel(reader,slug):
            result=self.metadata(reader,slug);self.rotation.pause();return result
        self.tick(cancel);self.assertIsNone(self.r.job);self.assertEqual(self.rotation.view['status'],'PAUSED')

    def test_provider_failure_pauses_without_next_market_fallback(self):
        self.start()
        def denied(reader,slug):raise ValueError('HTTP 403 provider access denied')
        self.tick(denied);self.assertEqual(self.rotation.view['index'],0);self.assertIsNone(self.rotation.job)

    def test_paper_strategy_must_be_paused_before_rotation_arm(self):
        self.strategy.status='RUNNING'
        with self.assertRaisesRegex(ValueError,'Pause paper strategy'):self.start()

    def test_restart_never_rearms_queue(self):
        self.start();other=MarketRotation(self.r,self.strategy);other.tick();self.assertFalse(other.active());self.assertIsNone(other.job)

    def test_no_credentials_in_status(self):
        import json
        self.start();status=self.rotation.snapshot(self.a.client_key,self.permit);raw=json.dumps(status)
        self.assertNotIn(self.a.client_key,raw);self.assertNotIn(self.permit,raw);self.assertFalse(status['strategy_auto_armed'])

    def test_new_start_stops_existing_own_observer(self):
        self.r.start(self.a.client_key,self.permit,MARKETS[0]);self.start();self.assertIsNone(self.r.job)

    def test_closing_book_error_can_rotate_after_known_end(self):
        self.start();self.tick();self.r.status='BLOCKED';self.r.error='Market closing: empty book';self.now+=11;self.tick()
        self.assertEqual(self.r.job['slug'],MARKETS[1])

    def test_access_denial_with_stopped_observer_never_tries_next(self):
        self.start();self.tick();self.r.status='BLOCKED';self.r.job=None;self.now+=11;self.tick()
        self.assertEqual(self.rotation.view['status'],'PAUSED');self.assertEqual(self.rotation.view['index'],0)
