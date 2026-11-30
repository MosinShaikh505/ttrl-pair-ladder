import json,tempfile,time,unittest,urllib.error
from unittest.mock import patch
from authority_fixture import AuthorityFixture
from backend.access import AccessDenied
from backend.engine import Engine
from backend.research import ResearchService,SpotReader
class ResearchTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.f=AuthorityFixture(self.tmp.name);self.grant=self.f.grant();self.e=Engine(self.tmp.name+'/paper.sqlite');self.r=ResearchService(self.e,self.f.policy)
 def tearDown(self):self.r.stop.set();self.e.close();self.tmp.cleanup()
 def start(self):self.r.start(self.f.client_key,self.grant,'btc-updown-5m-test')
 def fake(self,*a,**kw):
  if a[1]=='/markets':return [dict(slug='btc-updown-5m-test',conditionId='c1',outcomes=['Up','Down'],clobTokenIds=['1','2'],resolutionSource='official-oracle',closed=False)]
  return dict(asset_id=a[2]['token_id'],market='c1',timestamp=str(int(time.time()*1000)),bids=[dict(price='.4',size='12.5')],asks=[dict(price='.5',size='20')])
 def count(self):return self.e.db.execute('SELECT count(*) FROM research_observations').fetchone()[0]
 def test_missing_approval_cannot_start(self):
  with self.assertRaises(AccessDenied):self.r.start(self.f.client_key,'invalid','btc-updown-5m-test')
 def test_records_valid_data_without_touching_paper(self):
  self.start();before=self.e.snapshot()
  with patch('backend.market.PolymarketReader.get',side_effect=self.fake):self.r.poll_once()
  self.assertEqual(self.count(),1);self.assertEqual(self.e.snapshot()['cash'],before['cash']);self.assertEqual(self.e.snapshot()['fills'],[])
  snap=self.r.snapshot(self.f.client_key,self.grant);self.assertEqual(snap['status'],'OBSERVING');self.assertTrue(snap['live']['books']);self.assertEqual(snap['execution'],'DISABLED')
 def test_revoked_before_poll_never_requests_network(self):
  self.start();self.f.config['revoked_grants']=['test-grant-1'];self.f.save()
  with patch('backend.market.PolymarketReader.get') as get:self.r.poll_once();get.assert_not_called()
  self.assertEqual(self.count(),0);self.assertIsNone(self.r.job)
 def test_revoked_during_request_never_publishes_or_records(self):
  self.start()
  def revoked(*a,**kw):
   result=self.fake(*a,**kw)
   if a[1]=='/book':self.f.config['revoked_grants']=['test-grant-1'];self.f.save()
   return result
  with patch('backend.market.PolymarketReader.get',side_effect=revoked):self.r.poll_once()
  self.assertEqual(self.count(),0);self.assertEqual(self.r.reader.books,{});self.assertEqual(self.r.status,'LOCKED')
 def test_wrong_token_from_provider_never_records(self):
  self.start()
  def wrong(*a,**kw):
   result=self.fake(*a,**kw)
   if a[1]=='/book':result['asset_id']='wrong'
   return result
  with patch('backend.market.PolymarketReader.get',side_effect=wrong):self.r.poll_once()
  self.assertEqual(self.count(),0);self.assertEqual(self.r.status,'BLOCKED')
 def test_wrong_market_metadata_never_records(self):
  self.start()
  def wrong(*a,**kw):
   result=self.fake(*a,**kw)
   if a[1]=='/markets':result[0]['slug']='other'
   return result
  with patch('backend.market.PolymarketReader.get',side_effect=wrong):self.r.poll_once()
  self.assertEqual(self.count(),0)
 def test_403_stops_automatic_retries(self):
  self.start()
  with patch('backend.market.PolymarketReader.get',side_effect=urllib.error.HTTPError('https://clob.polymarket.com/book',403,'Forbidden',None,None)):self.r.poll_once()
  self.assertIsNone(self.r.job);self.assertEqual(self.r.status,'BLOCKED')
 def test_stop_invalidates_inflight_generation(self):
  self.start()
  def stop(*a,**kw):
   result=self.fake(*a,**kw)
   if a[1]=='/book':self.r.stop_job(self.f.client_key,self.grant)
   return result
  with patch('backend.market.PolymarketReader.get',side_effect=stop):self.r.poll_once()
  self.assertEqual(self.count(),0)
 def test_record_has_provenance_without_credentials(self):
  self.start()
  with patch('backend.market.PolymarketReader.get',side_effect=self.fake):self.r.poll_once()
  payload=self.e.db.execute('SELECT payload FROM research_observations').fetchone()[0]
  self.assertNotIn(self.f.client_key,payload);self.assertNotIn(self.grant,payload);self.assertIn('PUBLIC LIVE SNAPSHOT',payload)
 def test_reference_spot_is_never_settlement_oracle(self):
  now=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
  with patch('backend.market.PolymarketReader.get',return_value=dict(price='58700',time=now)):
   s=SpotReader();s.poll();self.assertFalse(s.public()['BTC']['settlement_oracle'])
 def test_stale_spot_rejected(self):
  with patch('backend.market.PolymarketReader.get',return_value=dict(price='1',time='2020-01-01T00:00:00Z')):
   with self.assertRaises(ValueError):SpotReader().poll()
 def test_binance_scope_required_before_start(self):
  with self.assertRaises(AccessDenied):self.r.start(self.f.client_key,self.grant,'btc-updown-5m-test',reference_binance=True)
 def test_binance_observations_do_not_change_paper_cash(self):
  grant=self.f.grant(scopes=['polymarket.read','binance.read']);self.r.start(self.f.client_key,grant,'btc-updown-5m-test',reference_binance=True)
  def provider(*a,**kw):
   if a[0]=='https://api.binance.com':return [dict(p='500',T=int(time.time()*1000))]
   return self.fake(*a,**kw)
  with patch('backend.market.PolymarketReader.get',side_effect=provider):self.r.poll_once()
  self.assertEqual(set(self.r.snapshot(self.f.client_key,grant)['binance']),{'BTC','ETH','BNB'});self.assertEqual(self.e.s['cash'],'10000.000000')
if __name__=='__main__':unittest.main()
