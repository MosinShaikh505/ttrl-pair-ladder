import copy
import json
import tempfile
import time
import unittest
from datetime import datetime,timezone
from decimal import Decimal as D
from unittest.mock import patch
from backend.access import AccessDenied
from backend.engine import Engine
from backend.live_paper import ObservedPaper,verify_observed_accounts
from backend.recovery import verify_database,create_backup,restore_backup
from backend.research import ResearchService
from tests.authority_fixture import AuthorityFixture

SLUG='btc-updown-5m-test'


class ObservedPaperTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.a=AuthorityFixture(self.tmp.name)
        self.e=Engine(self.tmp.name+'/main.sqlite');ResearchService(self.e,self.a.policy)
        self.now=time.time();self.paper=ObservedPaper(self.e,self.a.policy,clock=lambda:self.now)
        self.permit=self.a.grant(scopes=['polymarket.read','research.paper'])
        self.account=self.paper.create(self.a.client_key,self.permit,SLUG)['account'];self.n=0
        self.observation()

    def tearDown(self):
        if self.e:self.e.close()
        self.tmp.cleanup()

    def observation(self,**changes):
        market=dict(id='condition-1',slug=SLUG,tokens=['1','2'],outcomes=['UP','DOWN'],active=True,closed=False,accepting_orders=True,
            end=datetime.fromtimestamp(self.now+300,timezone.utc).isoformat())
        books={name:dict(token=token,timestamp=self.now,bids=[[.4,10],[.39,20]],asks=[[.6,2],[.61,20]]) for name,token in zip(market['outcomes'],market['tokens'])}
        payload=dict(market=dict(market=market,books=books),provenance='PUBLIC LIVE SNAPSHOT · READ ONLY')
        for key,value in changes.items():
            if key=='market':market.update(value)
            elif key=='books':payload['market']['books']=value
        self.e.db.execute('INSERT INTO research_observations(account_id,device_id,grant_id,received_at,payload) VALUES(?,?,?,?,?)',
            ('owner','desktop-1','test-grant-1',self.now,json.dumps(payload)))
        self.e.db.commit();return payload

    def state(self):return self.paper.snapshot(self.a.client_key,self.permit,SLUG,self.account)

    def order(self,side='BUY',qty=5,limit=.99,outcome='UP',key=None):
        self.n+=1
        return self.paper.order(self.a.client_key,self.permit,SLUG,self.account,key or f'observed-order-{self.n}',dict(side=side,qty=qty,limit=limit,outcome=outcome))

    def test_new_account_is_independent_and_idempotent_create(self):
        before=self.e.snapshot();self.assertEqual(self.state()['state']['cash'],'10000.000000')
        self.assertEqual(self.paper.create(self.a.client_key,self.permit,SLUG)['account'],self.account)
        self.order();self.assertEqual(self.e.snapshot()['cash'],before['cash']);self.assertEqual(self.e.snapshot()['audit'],before['audit'])

    def test_buy_sell_and_exact_accounting_conservation(self):
        buy=self.order()['fill'];state=self.state()['state']
        self.assertEqual(D(state['cash'])+D(buy['notional'])+D(buy['fee']),D(10000))
        sell=self.order(side='SELL',qty=2,limit=.3)['fill'];state=self.state()['state']
        self.assertEqual(state['positions']['1']['qty'],'3.000000')
        self.assertEqual(D(state['cash'])+sum(D(p['cost']) for p in state['positions'].values()),D(10000)+D(state['realized']))
        self.assertGreater(D(state['fees']),0)

    def test_partial_depth_and_no_same_snapshot_reuse(self):
        first=self.order(qty=5,limit=.6)['fill'];self.assertEqual(D(first['qty']),D(2));self.assertEqual(D(first['unfilled']),D(3))
        self.observation() # same upstream timestamp/depth in a new DB observation
        with self.assertRaisesRegex(ValueError,'unconsumed'):self.order(qty=1,limit=.6)

    def test_same_key_retries_do_not_fill_again(self):
        first=self.order(key='repeat-observed-order');second=self.order(key='repeat-observed-order')
        self.assertEqual(first,second);self.assertEqual(self.state()['state']['fills'],1)
        with self.assertRaisesRegex(ValueError,'another order'):self.order(qty=1,key='repeat-observed-order')

    def test_no_short_selling(self):
        with self.assertRaises(ValueError):self.order(side='SELL',qty=1,limit=.3)

    def test_stale_and_expired_markets_denied(self):
        self.now+=16
        with self.assertRaisesRegex(ValueError,'Fresh'):self.order()
        self.observation(market={'end':datetime.fromtimestamp(self.now-1,timezone.utc).isoformat()})
        with self.assertRaisesRegex(ValueError,'ended'):self.order()

    def test_closed_inactive_and_nonaccepting_markets_denied(self):
        for fields in [{'closed':True},{'active':False},{'accepting_orders':False},{'end':None}]:
            self.observation(market=fields)
            with self.assertRaises(ValueError):self.order()

    def test_missing_paper_scope_and_wrong_market_denied(self):
        permit=self.a.grant(scopes=['polymarket.read'])
        with self.assertRaises(AccessDenied):self.paper.create(self.a.client_key,permit,SLUG)
        with self.assertRaises(AccessDenied):self.paper.snapshot(self.a.client_key,self.permit,'other-market',self.account)

    def test_cross_device_account_isolation(self):
        self.e.db.execute("UPDATE observed_paper_accounts SET device_id='other' WHERE id=?",(self.account,));self.e.db.commit()
        with self.assertRaisesRegex(ValueError,'not found'):self.state()

    def test_revoked_grant_and_mid_operation_revocation_no_fill(self):
        original=self.paper.book
        def revoke(*args):
            result=original(*args);self.a.config['revoked_grants']=['test-grant-1'];self.a.save();return result
        with patch.object(self.paper,'book',side_effect=revoke),self.assertRaises(AccessDenied):self.order()
        self.assertEqual(self.e.db.execute('SELECT COUNT(*) FROM observed_paper_events').fetchone()[0],0)

    def test_invalid_orders_and_notional_limit(self):
        for kwargs in [dict(qty=True),dict(qty=.5),dict(limit='NaN'),dict(qty='abc'),dict(limit=None),dict(qty=-1),dict(outcome='OTHER'),dict(side='LIVE')]:
            with self.subTest(kwargs=kwargs),self.assertRaises((ValueError,TypeError)):self.order(**kwargs)
        payload=self.observation();books=payload['market']['books'];books['UP']['asks']=[[.6,500]]
        self.observation(books=books)
        with self.assertRaisesRegex(ValueError,'maximum order'):self.order(qty=100)

    def test_corrupt_persisted_cash_blocks_reads_and_restart(self):
        self.order();row=self.e.db.execute('SELECT state FROM observed_paper_accounts WHERE id=?',(self.account,)).fetchone();state=json.loads(row[0]);state['cash']='999999'
        self.e.db.execute('UPDATE observed_paper_accounts SET state=? WHERE id=?',(json.dumps(state),self.account));self.e.db.commit()
        with self.assertRaisesRegex(ValueError,'reconcile'):self.state()
        self.e.close();self.e=None
        with self.assertRaises(ValueError):Engine(self.tmp.name+'/main.sqlite')

    def test_journal_tamper_detected(self):
        self.order();self.e.db.execute("UPDATE observed_paper_events SET payload='{}'");self.e.db.commit()
        with self.assertRaises(ValueError):verify_observed_accounts(self.e.db)

    def test_backup_restore_preserves_virtual_account_and_idempotency(self):
        response=self.order(key='restore-observed-order');before=self.state()
        archive=self.tmp.name+'/backup.ttrlbackup';restored=self.tmp.name+'/restored.sqlite'
        create_backup(self.tmp.name+'/main.sqlite',archive,'temporary-backup-password');restore_backup(archive,restored,'temporary-backup-password')
        engine=Engine(restored)
        try:
            paper=ObservedPaper(engine,self.a.policy,clock=lambda:self.now)
            self.assertEqual(paper.snapshot(self.a.client_key,self.permit,SLUG,self.account),before)
            self.assertEqual(paper.order(self.a.client_key,self.permit,SLUG,self.account,'restore-observed-order',dict(side='BUY',qty=5,limit=.99,outcome='UP')),response)
            self.assertEqual(verify_database(engine.db)['observed_paper']['accounts'],1)
        finally:engine.close()

    def test_unknown_fields_and_missing_key_denied(self):
        with self.assertRaises(ValueError):self.paper.order(self.a.client_key,self.permit,SLUG,self.account,None,{})
        with self.assertRaises(ValueError):self.paper.order(self.a.client_key,self.permit,SLUG,self.account,'valid-key-000',dict(side='BUY',qty=5,limit=.99,outcome='UP',mode='LIVE'))

    def test_exposure_cap_blocks_additional_buys(self):
        for i in range(20):
            self.now+=.1;payload=self.observation();books=payload['market']['books'];books['UP']['asks']=[[.6,100]];books['UP']['bids']=[[.59,1000]];self.observation(books=books)
            try:self.order(qty=70)
            except ValueError as exc:
                self.assertIn('exposure cap',str(exc));break
        else:self.fail('Exposure cap did not stop buying')
        self.assertLessEqual(sum(D(p['cost']) for p in self.state()['state']['positions'].values()),D(500))

    def test_loss_cap_only_blocks_new_buys(self):
        for i in range(10):
            self.now+=.1;payload=self.observation();books=payload['market']['books'];books['UP']['asks']=[[.6,100]];books['UP']['bids']=[[.59,1000]];self.observation(books=books);self.order(qty=70)
        self.now+=.1;payload=self.observation();books=payload['market']['books'];books['UP']['bids']=[[.01,1000]];self.observation(books=books)
        with self.assertRaisesRegex(ValueError,'loss cap'):self.order(qty=1)
        self.assertTrue(self.order(side='SELL',qty=1,limit=.005)['ok'])

    def test_token_mismatch_and_crossed_book_denied(self):
        for change in ['token','cross']:
            payload=self.observation();books=payload['market']['books']
            if change=='token':books['UP']['token']='other'
            else:books['UP']['bids']=[[.7,20]]
            self.observation(books=books)
            with self.assertRaises(ValueError):self.order()

    def test_condition_id_cannot_be_rebound(self):
        self.order();self.observation(market={'id':'another-condition'})
        with self.assertRaisesRegex(ValueError,'condition changed'):self.order()

    def test_global_journal_storage_quota_fails_without_mutation(self):
        before=self.state()
        with patch('backend.live_paper.MAX_EVENT_BYTES',1),self.assertRaisesRegex(ValueError,'storage quota'):self.order()
        self.assertEqual(self.state(),before)
