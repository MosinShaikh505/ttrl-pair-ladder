import copy,tempfile,unittest
from pathlib import Path
from backend.access import AccessDenied
from backend.agentic_coordinator import DecisionCoordinator

class Policy:
    def __init__(self):self.enabled=True;self.owner='owner'
    def authorize(self,key,permit,scope,market):
        if not self.enabled or key!='test-key' or permit!='test-grant':raise AccessDenied('Denied')
        return dict(account_id=self.owner,device_id='device')
class CoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'journal.sqlite'
        self.policy=Policy();self.now=1000;self.store=DecisionCoordinator(self.path,self.policy,clock=lambda:self.now)
        self.c=dict(slug='market-one',snapshot_id=1,active=True,closed=False,accepting_orders=True,end=1400,
            timestamps=[1000,1000],outcomes=['UP','DOWN'],asks=['.4','.5'],bids=['.3','.4'],depth=[10,10])
        self.account=dict(killed=False,cash='10000',exposure='0',daily_pnl='0')
    def tearDown(self):self.store.close();self.tmp.cleanup()
    def evaluate(self,candidates=None,guard=lambda:None):
        return self.store.evaluate('test-key','test-grant',candidates or [self.c],self.account,guard)
    def test_duplicate_returns_one_durable_record(self):
        first=self.evaluate();second=self.evaluate()
        self.assertFalse(first['replayed']);self.assertTrue(second['replayed']);self.assertEqual(first['decision'],second['decision']);self.assertEqual(self.store.verify()['records'],1)
    def test_restart_preserves_deduplication(self):
        self.evaluate();self.store.close();self.store=DecisionCoordinator(self.path,self.policy,clock=lambda:self.now)
        self.assertTrue(self.evaluate()['replayed'])
    def test_changed_inputs_same_observation_refused(self):
        self.evaluate();self.account['cash']='9999'
        with self.assertRaisesRegex(ValueError,'changed'):self.evaluate()
    def test_revocation_prevents_replay(self):
        self.evaluate();self.policy.enabled=False
        with self.assertRaises(AccessDenied):self.evaluate()
    def test_expired_snapshot_cannot_replay_entry(self):
        self.evaluate();self.now=1020
        with self.assertRaises(ValueError):self.evaluate()
    def test_added_market_cannot_repropose_selected_snapshot(self):
        self.evaluate();other=copy.deepcopy(self.c);other['slug']='market-two';other['asks']=['.49','.5']
        with self.assertRaisesRegex(ValueError,'already has a proposal'):self.evaluate([self.c,other])
    def test_guard_failure_leaves_no_decision(self):
        def denied():raise AccessDenied('Operator session revoked')
        with self.assertRaises(AccessDenied):self.evaluate(guard=denied)
        self.assertEqual(self.store.verify()['records'],0)
    def test_state_only_tamper_detected(self):
        self.evaluate();self.store.db.execute("UPDATE agent_decisions SET result='{}'")
        with self.assertRaises(ValueError):self.store.verify()
    def test_owner_scopes_have_separate_streams(self):
        self.evaluate();self.policy.owner='other-owner';self.assertFalse(self.evaluate()['replayed'])
        self.assertEqual(self.store.verify()['records'],2)
    def test_credentials_not_stored_and_input_unchanged(self):
        before=copy.deepcopy(self.c);self.evaluate();rows=str(self.store.db.execute('SELECT * FROM agent_decisions').fetchall())
        self.assertNotIn('test-key',rows);self.assertNotIn('test-grant',rows);self.assertEqual(before,self.c)
