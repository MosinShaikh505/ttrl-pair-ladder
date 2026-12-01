import json
from decimal import Decimal as D
from unittest.mock import patch
from tests import test_live_paper as fixtures
SLUG=fixtures.SLUG
from backend.access import AccessDenied
from backend.paper_strategy import PaperStrategy


# Reuse only fixture helpers; do not inherit the complete manual-account suite.
class StrategyTests(__import__('unittest').TestCase):
    setUp=fixtures.ObservedPaperTests.setUp
    tearDown=fixtures.ObservedPaperTests.tearDown
    observation=fixtures.ObservedPaperTests.observation
    state=fixtures.ObservedPaperTests.state
    order=fixtures.ObservedPaperTests.order

    def arm(self):
        self.permit=self.a.grant(scopes=['polymarket.read','research.paper','research.strategy'])
        self.strategy=PaperStrategy(self.paper)
        return self.strategy.start(self.a.client_key,self.permit,SLUG,self.account,lambda:None)

    def cheap(self):
        self.now+=.1;p=self.observation();books=p['market']['books']
        for b in books.values():b['bids']=[[.39,20]];b['asks']=[[.4,20]]
        self.observation(books=books)

    def test_separate_strategy_scope_required(self):
        with self.assertRaises(AccessDenied):PaperStrategy(self.paper).start(self.a.client_key,self.permit,SLUG,self.account,lambda:None)

    def test_start_never_sends_a_fill_without_tick(self):
        self.cheap();self.arm();self.assertEqual(self.state()['state']['fills'],0)

    def test_two_observations_enter_then_hedge(self):
        before=self.e.snapshot();self.cheap();self.arm();self.strategy.tick()
        self.assertEqual(self.state()['state']['fills'],1);self.assertEqual(self.strategy.last['phase'],'ENTRY')
        self.cheap();self.strategy.tick();state=self.state()['state']
        self.assertEqual(state['fills'],2);self.assertEqual(self.strategy.last['phase'],'HEDGE')
        self.assertEqual(D(state['positions']['1']['qty']),D(state['positions']['2']['qty']))
        self.assertLess(sum(D(x['cost']) for x in state['positions'].values()),D(state['positions']['1']['qty']))
        self.assertEqual(self.e.snapshot()['audit'],before['audit']);self.assertEqual(self.e.snapshot()['cash'],before['cash'])

    def test_same_observation_processed_once(self):
        self.cheap();self.arm();self.strategy.tick();self.strategy.tick()
        self.assertEqual(self.state()['state']['fills'],1)

    def test_expensive_pair_is_held(self):
        self.arm();self.strategy.tick();self.assertEqual(self.state()['state']['fills'],0)

    def test_expensive_hedge_retains_residual(self):
        self.cheap();self.arm();self.strategy.tick();self.now+=.1;p=self.observation();books=p['market']['books'];books['DOWN']['asks']=[[.7,20]];self.observation(books=books)
        self.strategy.tick();self.assertEqual(self.state()['state']['fills'],1);self.assertIn('HOLD',self.strategy.reason)

    def test_pause_prevents_further_work_and_discards_secrets(self):
        self.cheap();self.arm();self.strategy.pause();self.strategy.tick();self.assertIsNone(self.strategy.job);self.assertEqual(self.state()['state']['fills'],0)

    def test_grant_revocation_pauses_without_fill(self):
        self.cheap();self.arm();self.a.config['revoked_grants']=['test-grant-1'];self.a.save();self.strategy.tick()
        self.assertEqual(self.strategy.status,'PAUSED');self.assertIsNone(self.strategy.job)
        self.assertEqual(self.e.db.execute('SELECT COUNT(*) FROM observed_paper_events').fetchone()[0],0)

    def test_guard_loss_before_commit_prevents_fill(self):
        self.cheap();self.arm();calls=[]
        def guard():
            calls.append(1)
            if len(calls)>1:raise AccessDenied('Operator session ended')
        self.strategy.job['guard']=guard;self.strategy.tick()
        self.assertEqual(self.strategy.status,'PAUSED');self.assertEqual(self.state()['state']['fills'],0)

    def test_stale_book_pauses(self):
        self.cheap();self.arm();self.now+=16;self.strategy.tick();self.assertEqual(self.strategy.status,'PAUSED')

    def test_restart_does_not_resume(self):
        self.cheap();self.arm();other=PaperStrategy(self.paper);other.tick();self.assertEqual(other.status,'STOPPED');self.assertEqual(self.state()['state']['fills'],0)

    def test_unbalanced_account_cannot_be_rearmed(self):
        self.cheap();self.order();self.permit=self.a.grant(scopes=['polymarket.read','research.paper','research.strategy'])
        with self.assertRaisesRegex(ValueError,'manual review'):PaperStrategy(self.paper).start(self.a.client_key,self.permit,SLUG,self.account,lambda:None)

    def test_late_entry_cutoff(self):
        self.cheap();from datetime import datetime,timezone
        self.observation(market={'end':datetime.fromtimestamp(self.now+15,timezone.utc).isoformat()})
        self.arm();self.strategy.tick();self.assertEqual(self.state()['state']['fills'],0);self.assertIn('cutoff',self.strategy.reason)

    def test_scope_snapshot_does_not_expose_credentials(self):
        self.cheap();self.arm();snapshot=self.strategy.snapshot(self.a.client_key,self.permit,SLUG,self.account)
        raw=json.dumps(snapshot);self.assertNotIn(self.a.client_key,raw);self.assertNotIn(self.permit,raw)
        with self.assertRaises(ValueError):self.strategy.snapshot(self.a.client_key,self.permit,SLUG,'f'*32)

    def test_paused_status_cannot_leak_to_another_market_account(self):
        self.cheap();self.arm();self.strategy.tick();self.strategy.pause()
        permit=self.a.grant(scopes=['polymarket.read','research.paper','research.strategy'],markets=[SLUG,'other-market'])
        other=self.paper.create(self.a.client_key,permit,'other-market')['account']
        with self.assertRaises(AccessDenied):self.strategy.snapshot(self.a.client_key,permit,'other-market',other)

    def test_fractional_top_depth_does_not_create_strategy_residual(self):
        self.cheap();p=self.observation();books=p['market']['books']
        for b in books.values():b['bids']=[[.39,20]];b['asks']=[[.4,.5]]
        self.observation(books=books);self.arm();self.strategy.tick()
        self.assertEqual(self.state()['state']['fills'],0)

    def test_asynchronous_pair_safety_pause_preserves_inventory(self):
        self.cheap();self.arm();self.strategy.tick();before=self.state()['state']
        self.now+=.1;p=self.observation();books=p['market']['books'];books['UP']['timestamp']=self.now-4
        self.observation(books=books);self.strategy.tick()
        self.assertEqual(self.strategy.status,'PAUSED');self.assertIn('ASYNC_PAIR_SKEW',self.strategy.reason)
        self.assertIsNone(self.strategy.job);self.assertEqual(self.state()['state'],before)
