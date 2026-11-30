import copy,json,math,os,sqlite3,tempfile,unittest
from decimal import Decimal as D
from backend.engine import Engine,Rejected,analytics,eigenvalues,encode
from backend.market import Book,fee,fixture

class EngineTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.path=self.temp.name+'/test.sqlite';self.e=Engine(self.path);self.n=0
 def tearDown(self):self.e.close();self.temp.cleanup()
 def cmd(self,**payload):self.n+=1;return self.e.command(f'test-key-{self.n:04}',payload)
 def buy(self,**kw):return self.cmd(action='order',asset='BTC',side='UP',qty=5,limit=.99,**kw)
 def test_starts_without_invented_profit(self):
  s=self.e.snapshot();self.assertEqual(s['pnl'],0);self.assertEqual(s['cash'],10000);self.assertFalse(s['running']);self.assertIsNone(s['metrics']['win_rate'])
 def test_fill_cash_and_fee_conservation(self):
  f=self.buy()['result'];s=self.e.snapshot();self.assertEqual(D(str(s['cash']))+D(str(f['cost'])),D(10000));self.assertGreater(D(str(f['fee'])),0)
 def test_fee_formula_symmetry(self):
  self.assertEqual(fee(100,D('.5'),D('.05')),D('1.250000'));self.assertEqual(fee(100,D('.3'),D('.05')),fee(100,D('.7'),D('.05')))
 def test_idempotent_order_exactly_once(self):
  payload=dict(action='order',asset='BTC',side='UP',qty=5,limit=.99)
  a=self.e.command('one-order-key',payload);b=self.e.command('one-order-key',payload)
  self.assertEqual(a,b);self.assertEqual(len(self.e.s['fills']),1)
 def test_idempotency_payload_conflict(self):
  self.e.command('same-key-123',dict(action='pause'))
  with self.assertRaises(Rejected):self.e.command('same-key-123',dict(action='run'))
 def test_limit_protects_price(self):
  before=copy.deepcopy(self.e.s)
  with self.assertRaises(Rejected):self.cmd(action='order',asset='BTC',side='UP',qty=5,limit=.001)
  self.assertEqual(before,self.e.s)
 def test_partial_fill_depth(self):
  a=self.e.feed['BTC'];first=a['books']['UP'].asks[0];first[1]=2
  f=self.cmd(action='order',asset='BTC',side='UP',qty=10,limit=str(first[0]))['result']
  self.assertEqual(f['qty'],2);self.assertEqual(f['unfilled'],8);self.assertEqual(f['status'],'PARTIAL')
 def test_depth_not_reused_same_tick(self):
  a=self.e.feed['BTC']['books']['UP'];limit=a.asks[0][0];qty=a.asks[0][1]
  self.cmd(action='order',asset='BTC',side='UP',qty=qty,limit=str(limit))
  with self.assertRaises(Rejected):self.cmd(action='order',asset='BTC',side='UP',qty=1,limit=str(limit))
 def test_order_notional_guard_rolls_back(self):
  self.cmd(action='config',values={'max_order':1});before=self.e.s['cash'];count=self.e.audit()['count']
  with self.assertRaises(Rejected):self.buy()
  self.assertEqual(self.e.s['cash'],before);self.assertEqual(count,self.e.audit()['count'])
 def test_exposure_limit(self):
  self.cmd(action='config',values={'max_order':1,'max_exposure':1})
  self.cmd(action='order',asset='BTC',side='UP',qty=1,limit=.99)
  with self.assertRaises(Rejected):self.cmd(action='order',asset='BTC',side='UP',qty=1,limit=.99)
 def test_invalid_nan_boolean_inputs(self):
  for bad in [float('nan'),float('inf'),'NaN',True,-1,0,1]:
   with self.subTest(bad=bad):
    with self.assertRaises((Rejected,ValueError)):self.cmd(action='order',asset='BTC',side='UP',qty=5,limit=bad)
  with self.assertRaises(Rejected):self.cmd(action='order',asset='BTC',side='UP',qty=True,limit=.8)
 def test_kill_blocks_buys_and_restart(self):
  self.cmd(action='kill')
  with self.assertRaises(Rejected):self.buy()
  with self.assertRaises(Rejected):self.cmd(action='run')
 def test_stale_book_rejected(self):
  self.e.feed['BTC']['books']['UP'].ts=-100
  with self.assertRaises(ValueError):self.buy()
 def test_crossed_book_rejected(self):
  self.e.feed['BTC']['books']['UP'].bids[0][0]=D('.99')
  with self.assertRaises(ValueError):self.buy()
 def test_configuration_atomic(self):
  old=self.e.s['config'].copy()
  with self.assertRaises(Rejected):self.cmd(action='config',values={'max_order':1,'max_exposure':0})
  self.assertEqual(old,self.e.s['config'])
 def test_config_rejected_during_run(self):
  self.cmd(action='run')
  with self.assertRaises(Rejected):self.cmd(action='config',values={'max_order':1})
 def test_no_same_tick_clock_step_while_running(self):
  self.cmd(action='run')
  with self.assertRaises(Rejected):self.cmd(action='step',count=1)
 def test_settlement_realizes_accounting(self):
  self.buy();cost=D(self.e.s['fills'][0]['cost']);self.e.advance(300)
  s=self.e.snapshot();settlement=s['settlements'][0]
  self.assertEqual(s['positions'],[]);self.assertAlmostEqual(s['pnl'],s['realized'],places=6)
  self.assertEqual(D(str(settlement['pnl'])),D(str(settlement['payout']))-cost)
 def test_complete_set_payout_independent_of_winner(self):
  self.buy();self.cmd(action='order',asset='BTC',side='DOWN',qty=5,limit=.99)
  cost=sum((D(f['cost']) for f in self.e.s['fills']),D(0));self.assertEqual(self.e.snapshot()['paired'],5)
  self.e.advance(300);settled=self.e.snapshot()['settlements'][0]
  self.assertEqual(D(str(settled['payout'])),D(5));self.assertEqual(D(str(settled['pnl'])),D(5)-cost)
 def test_restart_retains_balances_and_stops_strategy(self):
  self.buy();self.cmd(action='run');cash=self.e.s['cash'];self.e.close();self.e=Engine(self.path)
  self.assertEqual(self.e.s['cash'],cash);self.assertFalse(self.e.s['running']);self.assertTrue(self.e.audit()['valid'])
 def test_hash_chain_detects_mutation(self):
  self.buy();self.assertTrue(self.e.audit()['valid']);self.e.db.execute("UPDATE events SET payload='{}'");self.e.db.commit();self.assertFalse(self.e.audit()['valid'])
 def test_session_reset_preserves_prior_session(self):
  old=self.e.s['id'];self.buy();self.cmd(action='new_session')
  self.assertNotEqual(old,self.e.s['id']);self.assertEqual(self.e.snapshot()['cash'],10000)
  saved=json.loads(self.e.db.execute('SELECT state FROM sessions WHERE id=?',(old,)).fetchone()[0]);self.assertEqual(len(saved['fills']),1);self.assertFalse(saved['running'])
 def test_repeat_new_session_does_not_fork_twice(self):
  payload=dict(action='new_session');a=self.e.command('session-key-123',payload);b=self.e.command('session-key-123',payload);self.assertEqual(a,b)
 def test_seeded_replay_deterministic(self):
  self.assertEqual(fixture(151)['BTC']['spot'],fixture(151)['BTC']['spot']);self.assertNotEqual(fixture(151)['BTC']['spot'],fixture(152)['BTC']['spot'])
 def test_auto_strategy_ledger_reconciles_over_six_rounds(self):
  self.e.advance(1800,True);s=self.e.snapshot();self.assertGreater(len(s['settlements']),0)
  events=self.e.db.execute('SELECT kind,payload FROM events').fetchall();cost=sum((D(json.loads(r['payload'])['cost']) for r in events if r['kind']=='FILL'),D(0));payout=sum((D(json.loads(r['payload'])['payout']) for r in events if r['kind']=='SETTLE'),D(0))
  self.assertEqual(D(self.e.s['cash']),D(10000)-cost+payout);self.assertTrue(s['audit']['valid']);self.assertGreaterEqual(s['cash'],0)
 def test_synthetic_inference_requires_sample_minimum(self):
  self.assertIsNone(analytics([],[])['mean_inference']);self.assertIsNotNone(analytics([],[1,2,3,4,5])['mean_inference'])
 def test_pca_eigenvalues_known_correlated_matrix(self):
  self.assertEqual(eigenvalues([[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]),[.25]*4)
  vals=eigenvalues([[1]*4 for _ in range(4)]);self.assertAlmostEqual(vals[0],1,places=7);self.assertAlmostEqual(sum(vals),1)
 def test_live_data_not_used_for_paper_account(self):
  self.e.reader.status='BLOCKED';self.e.reader.error='403 Forbidden';self.buy();s=self.e.snapshot();self.assertEqual(s['live']['status'],'BLOCKED');self.assertEqual(s['fills'][0]['source'],'SYNTHETIC PAPER')

if __name__=='__main__':unittest.main()
