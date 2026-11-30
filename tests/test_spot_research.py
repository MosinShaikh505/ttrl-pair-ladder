import tempfile,time,unittest
from unittest.mock import patch
from tests.authority_fixture import AuthorityFixture
from backend.spot_research import candles,universe
from backend.access import AccessDenied
class SpotTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.a=AuthorityFixture(self.tmp.name);self.grant=self.a.grant(scopes=['binance.candles','binance.universe'],symbols=['SOLUSDT']);self.step=300000;self.start=(int(time.time()*1000)//self.step-120)*self.step
 def tearDown(self):self.tmp.cleanup()
 def get(self,path,params=None):
  if path.endswith('exchangeInfo'):return dict(symbols=[dict(symbol='SOLUSDT',baseAsset='SOL',quoteAsset='USDT',status='TRADING',isSpotTradingAllowed=True)])
  return [[self.start+i*self.step,'100','102','99','101','10',self.start+(i+1)*self.step-1] for i in range(120)]
 def read(self,symbol='SOLUSDT'):return candles(self.a.policy,self.a.client_key,self.grant,symbol)
 def test_approved_symbol_analysis(self):
  with patch('backend.spot_research.get',side_effect=self.get):r=self.read()
  self.assertEqual(r['symbol'],'SOLUSDT');self.assertEqual(r['execution'],'DISABLED');self.assertEqual(len(r['candles']),120)
 def test_unapproved_symbol_no_network(self):
  with patch('backend.spot_research.get') as get,self.assertRaises(AccessDenied):self.read('XRPUSDT')
  get.assert_not_called()
 def test_closed_candles_only(self):
  def get(path,params=None):
   raw=self.get(path,params)
   if path.endswith('klines'):raw.append([self.start+120*self.step,'100','102','99','101','10',self.start+121*self.step-1]);raw=raw[-120:]
   return raw
  with patch('backend.spot_research.get',side_effect=get):r=self.read()
  self.assertEqual(len(r['candles']),119)
 def test_universe_is_active_spot_only(self):
  with patch('backend.spot_research.get',side_effect=self.get):r=universe(self.a.policy,self.a.client_key,self.grant,limit=1)
  self.assertEqual(r['symbols'][0]['symbol'],'SOLUSDT')
 def test_revocation_during_network_denies_response(self):
  def get(path,params=None):
   raw=self.get(path,params)
   if path.endswith('klines'):self.a.config['revoked_grants']=['test-grant-1'];self.a.save()
   return raw
  with patch('backend.spot_research.get',side_effect=get),self.assertRaises(AccessDenied):self.read()
 def test_stale_source_rejected(self):
  self.start-=10*self.step
  with patch('backend.spot_research.get',side_effect=self.get),self.assertRaises(ValueError):self.read()
 def test_interval_gap_rejected(self):
  def get(path,params=None):
   raw=self.get(path,params)
   if path.endswith('klines'):raw.pop(40)
   return raw
  with patch('backend.spot_research.get',side_effect=get),self.assertRaises(ValueError):self.read()
