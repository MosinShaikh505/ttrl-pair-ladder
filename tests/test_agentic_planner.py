import copy,unittest
from dataclasses import FrozenInstanceError
from decimal import Decimal
from backend.agentic_planner import AgentLimits,plan,risk_gate

class AgentPlannerTests(unittest.TestCase):
    def setUp(self):
        self.c=dict(slug='market-one',snapshot_id=1,active=True,closed=False,accepting_orders=True,end=1400,
            timestamps=[1000,1000],outcomes=['UP','DOWN'],asks=['.4','.5'],bids=['.3','.4'],depth=[10,10])
        self.a=dict(killed=False,cash='10000',exposure='0',daily_pnl='0');self.approved=['market-one','market-two']
    def propose(self):return plan([self.c],self.approved,self.a,1000)
    def test_entry_and_current_risk_gate(self):
        p=self.propose();self.assertEqual(p['action'],'PROPOSE_ENTRY');self.assertEqual(p['qty'],5)
        self.assertTrue(risk_gate(p,self.c,self.approved,self.a,1000)['allowed'])
    def test_multiple_markets_rank_by_pair_cost(self):
        other=copy.deepcopy(self.c);other.update(slug='market-two',asks=['.35','.45'],bids=['.3','.4'])
        self.assertEqual(plan([self.c,other],self.approved,self.a,1000)['slug'],'market-two')
    def test_unapproved_market_cannot_propose(self):self.assertEqual(plan([self.c],[],self.a,1000)['action'],'HOLD')
    def test_stale_and_future_quotes(self):
        for stamp in (980,1003):
            self.c['timestamps']=[stamp,1000];self.assertEqual(self.propose()['action'],'HOLD')
    def test_nonfinite_price_rejected(self):
        self.c['asks']=['NaN','.5']
        with self.assertRaises(ValueError):self.propose()
    def test_entry_cutoff(self):self.c['end']=1030;self.assertEqual(self.propose()['action'],'HOLD')
    def test_cash_budget(self):self.a['cash']='0';self.assertEqual(self.propose()['action'],'HOLD')
    def test_kill_and_loss(self):
        self.a['killed']=True;self.assertEqual(self.propose()['reason'],'KILL_ACTIVE')
        self.a['killed']=False;self.a['daily_pnl']='-200';self.assertEqual(self.propose()['reason'],'LOSS_LIMIT')
    def test_tampered_proposal_refused(self):
        p=self.propose();p['qty']=500
        with self.assertRaises(ValueError):risk_gate(p,self.c,self.approved,self.a,1000)
    def test_policy_immutable_and_hard_caps(self):
        p=AgentLimits()
        with self.assertRaises(FrozenInstanceError):p.max_shares=10
        with self.assertRaises(ValueError):AgentLimits(max_shares=6)
        with self.assertRaises(ValueError):AgentLimits(max_order=Decimal('51'))
    def test_input_immutability_and_determinism(self):
        before=copy.deepcopy(self.c);self.assertEqual(self.propose(),self.propose());self.assertEqual(before,self.c)
    def test_risk_rechecked_after_proposal(self):
        p=self.propose();self.a['killed']=True
        with self.assertRaises(ValueError):risk_gate(p,self.c,self.approved,self.a,1000)
