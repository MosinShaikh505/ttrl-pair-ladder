import tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from backend.access import AccessDenied
from backend.agentic_coordinator import DecisionCoordinator
from backend.agentic_paper_bridge import AgentPaperBridge
from backend.paper_strategy import PaperStrategy
from tests import test_live_paper as fixtures

class PaperBridgeTests(unittest.TestCase):
    def setUp(self):
        fixtures.ObservedPaperTests.setUp(self)
        self.permit=self.a.grant(scopes=['polymarket.read','research.paper','research.strategy'])
        p=self.observation();books=p['market']['books']
        books['UP']['bids']=[[.3,10]];books['UP']['asks']=[[.4,10]]
        books['DOWN']['bids']=[[.4,10]];books['DOWN']['asks']=[[.5,10]]
        self.observation(books=books)
        self.journal_path=Path(self.tmp.name)/'agent-journal.sqlite'
        self.store=DecisionCoordinator(self.journal_path,self.a.policy,clock=lambda:self.now)
        self.legacy=PaperStrategy(self.paper)
        self.bridge=AgentPaperBridge(self.paper,self.store,self.legacy,clock=lambda:self.now)
    def tearDown(self):
        self.store.close();fixtures.ObservedPaperTests.tearDown(self)
    observation=fixtures.ObservedPaperTests.observation
    state=fixtures.ObservedPaperTests.state
    def step(self,guard=lambda:None):
        return self.bridge.step(self.a.client_key,self.permit,fixtures.SLUG,self.account,guard)
    def test_entry_and_same_observation_recovery(self):
        first=self.step();second=self.step()
        self.assertFalse(first['recovered']);self.assertTrue(second['recovered'])
        self.assertEqual(first['paper_result'],second['paper_result']);self.assertEqual(self.state()['state']['fills'],1)
    def test_restart_after_fill_cannot_duplicate(self):
        self.step();self.store.close()
        self.store=DecisionCoordinator(self.journal_path,self.a.policy,clock=lambda:self.now)
        self.bridge=AgentPaperBridge(self.paper,self.store,self.legacy)
        self.assertTrue(self.step()['recovered']);self.assertEqual(self.state()['state']['fills'],1)
    def test_failure_before_fill_can_retry_same_intent(self):
        with patch.object(self.paper,'order',side_effect=ValueError('simulated pre-commit failure')):
            with self.assertRaises(ValueError):self.step()
        self.assertEqual(self.state()['state']['fills'],0);self.assertEqual(self.store.verify()['records'],1)
        self.step();self.assertEqual(self.state()['state']['fills'],1)
    def test_lost_response_after_commit_recovers_once(self):
        actual=self.paper.order
        def committed_then_failed(*args,**kwargs):
            actual(*args,**kwargs);raise ValueError('simulated lost local response')
        with patch.object(self.paper,'order',side_effect=committed_then_failed):
            with self.assertRaises(ValueError):self.step()
        self.assertEqual(self.state()['state']['fills'],1)
        self.assertTrue(self.step()['recovered']);self.assertEqual(self.state()['state']['fills'],1)
    def test_guard_revocation_prevents_any_new_fill(self):
        def denied():raise AccessDenied('session stopped')
        with self.assertRaises(AccessDenied):self.step(denied)
        self.assertEqual(self.state()['state']['fills'],0)
    def test_unbalanced_inventory_blocks_new_entry(self):
        self.paper.order(self.a.client_key,self.permit,fixtures.SLUG,self.account,'manual-before-agent',dict(side='BUY',outcome='UP',qty=1,limit='.4'))
        with self.assertRaisesRegex(ValueError,'Unbalanced'):self.step()
        self.assertEqual(self.store.verify()['records'],0)
    def test_stale_snapshot_fails_before_intent(self):
        self.now+=20
        with self.assertRaises(ValueError):self.step()
        self.assertEqual(self.store.verify()['records'],0)
    def test_legacy_worker_conflict_refused(self):
        self.legacy.status='RUNNING'
        with self.assertRaisesRegex(ValueError,'legacy'):self.step()
        self.assertEqual(self.state()['state']['fills'],0)

    def test_historical_recovery_works_after_quote_expiry_without_order(self):
        first=self.step();self.now+=20
        with patch.object(self.paper,'order',side_effect=AssertionError('recovery must never order')):
            result=self.bridge.recover(self.a.client_key,self.permit,fixtures.SLUG,self.account,first['decision']['decision_id'],lambda:None)
        self.assertTrue(result['historical_only']);self.assertTrue(result['no_trade_attempted'])
        self.assertEqual(result['paper_result'],first['paper_result']);self.assertEqual(self.state()['state']['fills'],1)
    def test_cached_response_tamper_is_rejected_against_fill_journal(self):
        first=self.step()
        row=self.e.db.execute('SELECT key,response FROM observed_paper_commands WHERE account=?',(self.account,)).fetchone()
        response=json.loads(row['response']);response['fill']['fee']='999'
        self.e.db.execute('UPDATE observed_paper_commands SET response=? WHERE account=? AND key=?',(json.dumps(response),self.account,row['key']));self.e.db.commit()
        with self.assertRaises(ValueError):
            self.bridge.recover(self.a.client_key,self.permit,fixtures.SLUG,self.account,first['decision']['decision_id'],lambda:None)
        self.assertEqual(self.state()['state']['fills'],1)
    def test_unfilled_intent_recovery_never_submits(self):
        with patch.object(self.paper,'order',side_effect=ValueError('pre-commit failure')):
            with self.assertRaises(ValueError):self.step()
        decision=json.loads(self.store.db.execute('SELECT result FROM agent_decisions').fetchone()[0])
        with patch.object(self.paper,'order',side_effect=AssertionError('do not submit')):
            result=self.bridge.recover(self.a.client_key,self.permit,fixtures.SLUG,self.account,decision['decision_id'],lambda:None)
        self.assertEqual(result['status'],'UNFILLED_INTENT');self.assertEqual(self.state()['state']['fills'],0)
    def test_unknown_decision_refused(self):
        with self.assertRaises(ValueError):
            self.bridge.recover(self.a.client_key,self.permit,fixtures.SLUG,self.account,'0'*64,lambda:None)
    def test_recovery_requires_current_approval(self):
        first=self.step()
        with patch.object(self.a.policy,'authorize',side_effect=AccessDenied('revoked')):
            with self.assertRaises(AccessDenied):
                self.bridge.recover(self.a.client_key,self.permit,fixtures.SLUG,self.account,first['decision']['decision_id'],lambda:None)
    def test_recovery_cannot_use_another_virtual_account(self):
        first=self.step()
        with self.assertRaises(ValueError):
            self.bridge.recover(self.a.client_key,self.permit,fixtures.SLUG,'0'*32,first['decision']['decision_id'],lambda:None)
