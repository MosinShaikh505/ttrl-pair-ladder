import hashlib,hmac,json,os,tempfile,unittest,urllib.error,urllib.parse
from pathlib import Path
from unittest.mock import Mock,patch
from backend.binance_testnet import SpotTestnetClient,TestnetCredentials,TestnetError,NoRedirect,load_credentials,MAX_RESPONSE

class Response:
    def __init__(self,data=None,raw=None):self.raw=json.dumps(data).encode() if raw is None else raw
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def read(self,size):return self.raw[:size]

class BinanceTestnetTests(unittest.TestCase):
    def setUp(self):
        self.key='K'*64;self.secret='S'*64;self.client=SpotTestnetClient(TestnetCredentials(self.key,self.secret),clock=lambda:1000)
        self.client._opener=Mock()
    def queue(self,result):self.client._opener.open.side_effect=[Response({'serverTime':1000000}),Response(result)]
    def account(self):return dict(accountType='SPOT',canTrade=True,balances=[dict(asset='USDT',free='10000.00000000',locked='0')])
    def test_account_signature_header_and_normalization(self):
        self.queue(self.account());result=self.client.balances();self.assertEqual(result['balances'][0]['asset'],'USDT')
        requests=[c.args[0] for c in self.client._opener.open.call_args_list];self.assertIsNone(requests[0].get_header('X-mbx-apikey'))
        request=requests[1];self.assertEqual(request.get_header('X-mbx-apikey'),self.key)
        query=urllib.parse.urlsplit(request.full_url).query;payload,signature=query.rsplit('&signature=',1)
        self.assertEqual(signature,hmac.new(self.secret.encode(),payload.encode(),hashlib.sha256).hexdigest())
        self.assertNotIn(self.key,request.full_url);self.assertNotIn(self.secret,query)
    def test_test_order_uses_post_body_not_order_endpoint(self):
        self.queue({});result=self.client.validate_limit('BTCUSDT','BUY','0.0001','100000')
        request=self.client._opener.open.call_args.args[0]
        self.assertEqual(request.full_url,'https://testnet.binance.vision/api/v3/order/test');self.assertEqual(request.get_method(),'POST');self.assertIn(b'signature=',request.data)
        self.assertFalse(result['matching_engine_order_sent'])
    def test_real_order_and_cancel_routes_refused(self):
        for method,path in [('POST','/api/v3/order'),('DELETE','/api/v3/order'),('GET','https://api.binance.com/api/v3/account'),('POST','/sapi/v1/capital/withdraw/apply')]:
            with self.assertRaises(TestnetError):self.client._send(method,path,{},True)
        self.client._opener.open.assert_not_called()
    def test_security_type_mismatch_refused(self):
        with self.assertRaises(TestnetError):self.client._send('GET','/api/v3/account',{},False)
    def test_production_environment_refused(self):
        with self.assertRaises(TestnetError):TestnetCredentials(self.key,self.secret,'PRODUCTION')
    def test_credential_and_client_repr_redacted(self):
        for text in [repr(self.client),repr(self.client.credentials)]:self.assertNotIn(self.key,text);self.assertNotIn(self.secret,text)
    def test_timeout_message_redacted_and_not_retried(self):
        self.client._opener.open.side_effect=TimeoutError(self.key+self.secret)
        with self.assertRaises(TestnetError) as caught:self.client.balances()
        self.assertNotIn(self.key,str(caught.exception));self.assertNotIn(self.secret,str(caught.exception));self.assertEqual(self.client._opener.open.call_count,1)
    def test_http_auth_rate_region_denials_latch(self):
        for code in (401,403,418,429,451):
            self.client.blocked=False;self.client._opener.open.reset_mock()
            self.client._opener.open.side_effect=urllib.error.HTTPError('https://testnet.binance.vision',code,self.secret,{},None)
            with self.assertRaises(TestnetError):self.client.balances()
            self.assertTrue(self.client.blocked)
            with self.assertRaises(TestnetError):self.client.balances()
            self.assertEqual(self.client._opener.open.call_count,1)
    def test_negative_api_auth_error_latches(self):
        self.queue({'code':-2015,'msg':self.secret})
        with self.assertRaises(TestnetError) as caught:self.client.balances()
        self.assertTrue(self.client.blocked);self.assertNotIn(self.secret,str(caught.exception))
    def test_redirect_is_never_followed(self):
        with self.assertRaises(TestnetError):NoRedirect().redirect_request(None,None,None,None,None,None)
    def test_clock_skew_blocks_private_request(self):
        self.client._opener.open.return_value=Response({'serverTime':0})
        with self.assertRaises(TestnetError):self.client.balances()
        self.assertEqual(self.client._opener.open.call_count,1)
    def test_large_and_duplicate_json_response_rejected(self):
        for raw in (b'x'*(MAX_RESPONSE+1),b'{"serverTime":1000000,"serverTime":1000001}'):
            self.client._opener.open.return_value=Response(raw=raw)
            self.client._opener.open.side_effect=None
            with self.assertRaises(TestnetError):self.client.balances()
    def test_malformed_or_duplicate_balance_refused(self):
        data=self.account();data['balances']*=2;self.queue(data)
        with self.assertRaises(TestnetError):self.client.balances()
    def test_invalid_decimals_symbols_sides_refused(self):
        cases=[('BTCUSDT','BUY','NaN','100'),('BTCUSDT','BUY',True,'100'),('BTCUSDT','BUY','1e-4','100'),('BTCBTC','BUY','1','1'),('BTCUSDT','LONG','1','1')]
        for args in cases:
            with self.assertRaises(TestnetError):self.client.validate_limit(*args)
        self.client._opener.open.assert_not_called()
    def test_precise_notional_cap(self):
        with self.assertRaises(TestnetError):self.client.validate_limit('BTCUSDT','BUY','50.000000000000000001','1')
        self.client._opener.open.assert_not_called()
    def test_test_validation_cannot_claim_actual_order(self):
        self.queue({'orderId':123})
        with self.assertRaises(TestnetError):self.client.validate_limit('BTCUSDT','BUY','1','1')
    def test_private_external_credential_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'credentials.json';path.write_text(json.dumps(dict(environment='BINANCE_SPOT_TESTNET',key_type='HMAC_SHA256',api_key=self.key,api_secret=self.secret)));path.chmod(0o600)
            self.assertEqual(load_credentials(path).api_key,self.key)
            if os.name=='posix':
                path.chmod(0o644)
                with self.assertRaises(TestnetError):load_credentials(path)
    def test_repository_credential_file_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'credentials.json'
            with patch('backend.binance_testnet.ROOT',Path(tmp)):
                with self.assertRaises(TestnetError):load_credentials(path)
    def test_alternate_origin_override_refused(self):
        with patch('backend.binance_testnet.ORIGIN','https://api.binance.com'):
            with self.assertRaises(TestnetError):self.client.balances()
        self.client._opener.open.assert_not_called()
    def test_credential_symlink_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'key.json';target.write_text('{}');target.chmod(0o600);link=Path(tmp)/'link.json';link.symlink_to(target)
            with self.assertRaises(TestnetError):load_credentials(link)
    @unittest.skipUnless(os.name=='posix','POSIX FIFO behavior')
    def test_credential_fifo_refused_without_waiting(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'pipe';os.mkfifo(path,0o600)
            with self.assertRaises(TestnetError):load_credentials(path)
    def test_credential_size_bound(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'key.json';path.write_bytes(b'x'*16385);path.chmod(0o600)
            with self.assertRaises(TestnetError):load_credentials(path)
