"""No-network Testnet adapter wire/signature/denial proof using disposable dummy credentials."""
import hashlib,hmac,json,sys,urllib.error,urllib.parse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.binance_testnet import SpotTestnetClient,TestnetCredentials,TestnetError

class Response:
    def __init__(self,value):self.raw=json.dumps(value).encode()
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def read(self,n):return self.raw[:n]
class VerifierTransport:
    def __init__(self,credentials):self.credentials=credentials;self.signed=0;self.calls=0;self.denied=False
    def open(self,request,timeout):
        self.calls+=1;parts=urllib.parse.urlsplit(request.full_url)
        assert parts.scheme=='https' and parts.netloc=='testnet.binance.vision' and timeout==10
        if self.denied:raise urllib.error.HTTPError(request.full_url,429,'dummy rate denial',{},None)
        if parts.path=='/api/v3/time':
            assert request.get_header('X-mbx-apikey') is None
            return Response(dict(serverTime=1000000))
        payload=parts.query if request.get_method()=='GET' else request.data.decode()
        body,signature=payload.rsplit('&signature=',1)
        expected=hmac.new(self.credentials.api_secret.encode(),body.encode(),hashlib.sha256).hexdigest()
        assert hmac.compare_digest(signature,expected) and request.get_header('X-mbx-apikey')==self.credentials.api_key
        self.signed+=1
        if parts.path=='/api/v3/account':return Response(dict(accountType='SPOT',canTrade=True,balances=[dict(asset='USDT',free='10000',locked='0')]))
        assert parts.path=='/api/v3/order/test' and request.get_method()=='POST'
        return Response({})

def drill():
    credentials=TestnetCredentials('DUMMYKEY'*8,'DUMMYSECRET'*8);client=SpotTestnetClient(credentials,clock=lambda:1000)
    transport=VerifierTransport(credentials);client._opener=transport
    balance=client.balances();validation=client.validate_limit('BTCUSDT','BUY','0.0001','100000')
    assert len(balance['balances'])==1 and validation['validated'] and transport.signed==2
    transport.denied=True
    try:client.balances()
    except TestnetError:pass
    else:raise AssertionError('Expected rate denial')
    count=transport.calls
    try:client.balances()
    except TestnetError:pass
    else:raise AssertionError('Expected latched stop')
    assert client.blocked and transport.calls==count
    return dict(test_only=True,transport='Injected fake transport; actual request construction and HMAC verification; NO network',
        signed_requests_verified=2,normalized_balance_assets=1,test_order_validation_passed=True,
        rate_denial_latched=True,retry_after_latch=False,credential_repr_redacted=credentials.api_secret not in repr(client),
        matching_engine_order_sent=False,real_money_orders_sent=0,official_testnet_key_used=False,ci_run=False)
if __name__=='__main__':print(json.dumps(drill(),indent=2))
