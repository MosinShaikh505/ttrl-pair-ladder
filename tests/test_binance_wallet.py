import tempfile,time,unittest,urllib.error
from unittest.mock import patch
from authority_fixture import AuthorityFixture
from backend.access import AccessDenied
from backend.exchanges import BinanceReader,authorized_binance_snapshot
from backend.wallet import authorize_wallet,normalize_wallet
class BinanceTests(unittest.TestCase):
 def fake(self,*a):return [dict(p='58000.125',T=int(time.time()*1000))]
 def test_three_symbols_with_explicit_usdt_quote(self):
  r=BinanceReader()
  with patch('backend.market.PolymarketReader.get',side_effect=self.fake) as get:r.poll()
  self.assertEqual(set(r.public()),{'BTC','ETH','BNB'});self.assertEqual(get.call_count,3)
  self.assertTrue(all(v['quote_currency']=='USDT' and not v['settlement_oracle'] for v in r.public().values()))
 def test_only_public_get_endpoint_used(self):
  r=BinanceReader()
  with patch('backend.market.PolymarketReader.get',side_effect=self.fake) as get:r.poll()
  for call in get.call_args_list:self.assertEqual(call.args[:2],('https://api.binance.com','/api/v3/aggTrades'));self.assertEqual(call.args[2]['limit'],1)
 def test_stale_trade_does_not_publish(self):
  r=BinanceReader()
  with patch('backend.market.PolymarketReader.get',return_value=[dict(p='1',T=1)]):r.poll()
  self.assertEqual(r.public(),{});self.assertIsNotNone(r.error)
 def test_nonfinite_price_rejected(self):
  r=BinanceReader()
  with patch('backend.market.PolymarketReader.get',return_value=[dict(p='NaN',T=int(time.time()*1000))]):r.poll()
  self.assertEqual(r.public(),{})
 def test_empty_response_rejected(self):
  r=BinanceReader()
  with patch('backend.market.PolymarketReader.get',return_value=[]):r.poll()
  self.assertEqual(r.public(),{});self.assertIn('Empty',r.error)
 def test_rate_limit_stops_retries(self):
  r=BinanceReader()
  with patch('backend.market.PolymarketReader.get',side_effect=urllib.error.HTTPError('https://api.binance.com',429,'rate limited',None,None)) as get:
   r.poll();initial=get.call_count;r.poll();self.assertEqual(get.call_count,initial);self.assertGreaterEqual(initial,1);self.assertLessEqual(initial,3)
  self.assertTrue(r.blocked);self.assertEqual(r.public(),{})
 def test_published_trade_expires_from_source_time(self):
  r=BinanceReader()
  with patch('backend.market.PolymarketReader.get',side_effect=self.fake):r.poll()
  with patch('backend.exchanges.time.time',return_value=time.time()+16):self.assertEqual(r.public(),{})

class IndependentBinanceTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.f=AuthorityFixture(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def test_missing_scope_prevents_network_request(self):
  with patch('backend.market.PolymarketReader.get') as get:
   with self.assertRaises(AccessDenied):authorized_binance_snapshot(self.f.policy,self.f.client_key,self.f.grant())
   get.assert_not_called()
 def test_standalone_snapshot_does_not_request_polymarket(self):
  permit=self.f.grant(scopes=['binance.read'])
  with patch('backend.market.PolymarketReader.get',return_value=[dict(p='100',T=int(time.time()*1000))]) as get:
   result=authorized_binance_snapshot(self.f.policy,self.f.client_key,permit)
  self.assertEqual(set(result['data']),{'BTC','ETH','BNB'});self.assertTrue(all(c.args[0]=='https://api.binance.com' for c in get.call_args_list));self.assertEqual(result['execution'],'DISABLED')

class WalletPermissionTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.f=AuthorityFixture(self.tmp.name);self.address='0x'+'12'*20
 def tearDown(self):self.tmp.cleanup()
 def grant(self,**kwargs):return self.f.grant(scopes=['polymarket.read','wallet.read'],wallets=[dict(address=self.address,chain_id=56)],**kwargs)
 def test_exact_address_and_chain_authorized(self):
  result=authorize_wallet(self.f.policy,self.f.client_key,self.grant(),self.address,56)
  self.assertFalse(result['signing']);self.assertFalse(result['transactions']);self.assertFalse(result['ownership_verified']);self.assertEqual(result['network']['symbol'],'BNB')
 def test_different_address_denied(self):
  with self.assertRaises(AccessDenied):authorize_wallet(self.f.policy,self.f.client_key,self.grant(),'0x'+'ab'*20,56)
 def test_different_chain_denied(self):
  with self.assertRaises(AccessDenied):authorize_wallet(self.f.policy,self.f.client_key,self.grant(),self.address,1)
 def test_scope_required(self):
  with self.assertRaises(AccessDenied):authorize_wallet(self.f.policy,self.f.client_key,self.f.grant(),self.address,56)
 def test_revocation_applies_to_wallet(self):
  grant=self.grant();self.f.config['revoked_grants']=['test-grant-1'];self.f.save()
  with self.assertRaises(AccessDenied):authorize_wallet(self.f.policy,self.f.client_key,grant,self.address,56)
 def test_bool_chain_and_invalid_address_rejected(self):
  for a,c in [(self.address,True),(self.address,137),('private-key',56),('0x123',56)]:
   with self.subTest(address=a,chain=c):
    with self.assertRaises(ValueError):normalize_wallet(a,c)
if __name__=='__main__':unittest.main()
