"""Spot TESTNET HMAC account reads and order validation only. No matching-engine order route."""
import hashlib,hmac,math,os,re,ssl,stat,threading,time,urllib.error,urllib.parse,urllib.request
from dataclasses import dataclass,field
from decimal import Decimal,localcontext
from pathlib import Path
from .access import ROOT,strict_json

ORIGIN='https://testnet.binance.vision'
ENVIRONMENT='BINANCE_SPOT_TESTNET'
MAX_RESPONSE=1024*1024
class TestnetError(ValueError):pass

@dataclass(frozen=True)
class TestnetCredentials:
    api_key:str=field(repr=False)
    api_secret:str=field(repr=False)
    environment:str=ENVIRONMENT
    def __post_init__(self):
        if self.environment!=ENVIRONMENT:raise TestnetError('Only explicit Spot Testnet credentials accepted')
        for value in (self.api_key,self.api_secret):
            if not isinstance(value,str) or not re.fullmatch('[A-Za-z0-9]{16,256}',value):raise TestnetError('Invalid Testnet credential encoding')

def load_credentials(path):
    path=Path(path).absolute()
    if path.resolve().is_relative_to(ROOT):raise TestnetError('Credential file must be outside repository')
    flags=os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0)
    try:
        fd=os.open(path,flags)
        with os.fdopen(fd,'rb') as source:
            info=os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode) or os.name=='posix' and info.st_mode&0o077:raise TestnetError('Credential file requires owner-only regular-file permissions')
            raw=source.read(16385)
    except OSError:raise TestnetError('Cannot open private credential file') from None
    if len(raw)>16384:raise TestnetError('Credential file exceeds bounds')
    try:
        config=strict_json(raw)
        if not isinstance(config,dict) or set(config)!={'environment','key_type','api_key','api_secret'} or config['key_type']!='HMAC_SHA256':raise ValueError()
        return TestnetCredentials(config['api_key'],config['api_secret'],config['environment'])
    except (ValueError,TypeError,KeyError):raise TestnetError('Invalid HMAC Testnet credential configuration') from None

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise TestnetError('Testnet redirect refused')

def positive(value):
    if not isinstance(value,str) or not re.fullmatch(r'[0-9]{1,18}(\.[0-9]{1,18})?',value) or Decimal(value)<=0:raise TestnetError('Positive plain decimal string required')
    return value

class SpotTestnetClient:
    def __init__(self,credentials,clock=time.time):
        if not isinstance(credentials,TestnetCredentials):raise TestnetError('Explicit Testnet credentials required')
        self.credentials=credentials;self.clock=clock;self.lock=threading.RLock();self.blocked=False
        self._opener=urllib.request.build_opener(NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    def __repr__(self):return '<SpotTestnetClient validation-only credentials=REDACTED>'

    def _send(self,method,path,params,signed):
        if ORIGIN!='https://testnet.binance.vision':raise TestnetError('Production or alternate origin refused')
        allowed={('GET','/api/v3/time'):False,('GET','/api/v3/account'):True,('POST','/api/v3/order/test'):True}
        if (method,path) not in allowed or type(signed) is not bool or allowed[(method,path)]!=signed:raise TestnetError('Endpoint/method not permitted by validation-only adapter')
        if self.blocked:raise TestnetError('Testnet client stopped after access/rate denial; explicit reconfiguration required')
        pairs=sorted(params.items());payload=urllib.parse.urlencode(pairs)
        headers={}
        if signed:
            signature=hmac.new(self.credentials.api_secret.encode(),payload.encode('ascii'),hashlib.sha256).hexdigest()
            payload+='&signature='+signature;headers['X-MBX-APIKEY']=self.credentials.api_key
        url=ORIGIN+path;data=None
        if method=='GET':url+=('?'+payload) if payload else ''
        else:data=payload.encode();headers['Content-Type']='application/x-www-form-urlencoded'
        request=urllib.request.Request(url,data=data,headers=headers,method=method)
        try:
            with self._opener.open(request,timeout=10) as response:
                raw=response.read(MAX_RESPONSE+1)
                if len(raw)>MAX_RESPONSE:raise TestnetError('Testnet response exceeds bounds')
                result=strict_json(raw)
                if isinstance(result,dict) and type(result.get('code')) is int and result['code']<0:
                    if result['code'] in (-2014,-2015,-1002,-1003):self.blocked=True
                    raise TestnetError('Testnet returned API error code '+str(result['code']))
                return result
        except urllib.error.HTTPError as exc:
            code=exc.code;exc.close()
            if code in (401,403,418,429,451):self.blocked=True
            raise TestnetError('Testnet HTTP error '+str(code)+'; no automatic retry') from None
        except TestnetError:raise
        except Exception:raise TestnetError('Testnet transport or response failure; no automatic retry') from None

    def _signed(self,method,path,params):
        with self.lock:
            now=self.clock()
            if isinstance(now,bool) or not isinstance(now,(int,float)) or not math.isfinite(now):raise TestnetError('Invalid local clock')
            data=self._send('GET','/api/v3/time',{},False)
            if not isinstance(data,dict) or type(data.get('serverTime')) is not int or abs(data['serverTime']-now*1000)>30000:raise TestnetError('Server clock offset exceeds 30-second safety bound')
            return self._send(method,path,{**params,'timestamp':data['serverTime'],'recvWindow':5000},True)

    def balances(self):
        data=self._signed('GET','/api/v3/account',{'omitZeroBalances':'true'})
        if not isinstance(data,dict) or data.get('accountType')!='SPOT' or type(data.get('canTrade')) is not bool or not isinstance(data.get('balances'),list) or len(data['balances'])>2000:raise TestnetError('Unsupported Testnet account response')
        balances=[];seen=set()
        for row in data['balances']:
            if not isinstance(row,dict) or not isinstance(row.get('asset'),str) or not re.fullmatch('[A-Z0-9]{1,30}',row['asset']) or row['asset'] in seen:raise TestnetError('Invalid/duplicate Testnet asset')
            seen.add(row['asset']);values=[]
            for name in ('free','locked'):
                value=row.get(name)
                if not isinstance(value,str) or not re.fullmatch(r'[0-9]{1,30}(\.[0-9]{1,18})?',value):raise TestnetError('Invalid Testnet balance encoding')
                values.append(value)
            balances.append(dict(asset=row['asset'],free=values[0],locked=values[1]))
        return dict(environment=ENVIRONMENT,can_trade=data['canTrade'],balances=sorted(balances,key=lambda x:x['asset']),execution='DISABLED')

    def validate_limit(self,symbol,side,quantity,price):
        if not isinstance(symbol,str) or not re.fullmatch('[A-Z0-9]{3,16}USDT',symbol):raise TestnetError('Explicit USDT-quoted test symbol required')
        if side not in ('BUY','SELL'):raise TestnetError('BUY or SELL required')
        quantity=positive(quantity);price=positive(price)
        with localcontext() as context:
            context.prec=80
            if Decimal(quantity)*Decimal(price)>50:raise TestnetError('Validation notional capped at 50 USDT')
        result=self._signed('POST','/api/v3/order/test',dict(symbol=symbol,side=side,type='LIMIT',timeInForce='GTC',quantity=quantity,price=price))
        if result!={}:raise TestnetError('Unexpected Testnet validation response')
        return dict(validated=True,environment=ENVIRONMENT,symbol=symbol,matching_engine_order_sent=False,real_money_orders_sent=0,execution='DISABLED')
