"""Founder-scoped Binance spot discovery and closed-candle research; GET-only."""
import json,math,re,time,urllib.request,urllib.parse
from .access import AccessDenied
from .strategy_lab import analyze,STRATEGIES
SYMBOL=re.compile(r'^[A-Z0-9]{3,24}$')
INTERVALS={'1m':60000,'5m':300000,'15m':900000,'1h':3600000,'4h':14400000,'1d':86400000}

def get(path,params=None):
 if path not in ('/api/v3/exchangeInfo','/api/v3/klines'):raise ValueError('Read-only spot endpoint required')
 url='https://api.binance.com'+path+('?' + urllib.parse.urlencode(params) if params else '')
 req=urllib.request.Request(url,headers={'User-Agent':'TTRL-Spot-Research/1.0','Accept':'application/json'})
 with urllib.request.urlopen(req,timeout=7) as response:
  raw=response.read(20_000_001)
  if len(raw)>20_000_000:raise ValueError('Spot metadata size limit')
  return json.loads(raw)

def universe(policy,key,permit,after='',limit=100):
 policy.authorize(key,permit,'binance.universe')
 if not isinstance(after,str) or len(after)>24 or after and not SYMBOL.fullmatch(after) or type(limit) is not int or not 1<=limit<=200:raise ValueError('Invalid discovery page')
 raw=get('/api/v3/exchangeInfo')
 if not isinstance(raw,dict):raise ValueError('Invalid symbol catalog')
 symbols=raw.get('symbols')
 if not isinstance(symbols,list) or len(symbols)>20000:raise ValueError('Invalid exchange symbol catalog')
 rows=[]
 for s in symbols:
  if not isinstance(s,dict):raise ValueError('Invalid symbol metadata')
  name=s.get('symbol','')
  if s.get('status')=='TRADING' and s.get('isSpotTradingAllowed') is True and SYMBOL.fullmatch(name):rows.append(dict(symbol=name,base=s.get('baseAsset'),quote=s.get('quoteAsset'),execution='DISABLED'))
 rows=sorted(rows,key=lambda r:r['symbol']);eligible=[r for r in rows if r['symbol']>after];page=eligible[:limit]
 policy.authorize(key,permit,'binance.universe')
 return dict(source='binance.exchangeInfo',available=len(rows),symbols=page,has_more=len(eligible)>limit,next_after=page[-1]['symbol'] if page else after,coverage='Validated ASCII symbol IDs (3–24 characters) reported by this provider; not every cryptocurrency or venue',execution='DISABLED')

def candles(policy,key,permit,symbol,interval='5m',strategy='ema_trend'):
 if not isinstance(symbol,str) or not SYMBOL.fullmatch(symbol) or interval not in INTERVALS or strategy not in STRATEGIES:raise ValueError('Invalid spot symbol or interval')
 principal=policy.authorize(key,permit,'binance.candles',symbol=symbol)
 info=get('/api/v3/exchangeInfo',dict(symbol=symbol));rows=info.get('symbols',[])
 if len(rows)!=1 or rows[0].get('symbol')!=symbol or rows[0].get('status')!='TRADING' or rows[0].get('isSpotTradingAllowed') is not True:raise ValueError('Symbol is not an active spot market')
 raw=get('/api/v3/klines',dict(symbol=symbol,interval=interval,limit=120));now=int(time.time()*1000);step=INTERVALS[interval];bars=[];previous=-1
 if not isinstance(raw,list) or len(raw)>120:raise ValueError('Invalid candle batch')
 for r in raw:
  if not isinstance(r,list) or len(r)<7 or type(r[0]) is not int or type(r[6]) is not int or r[0]<=previous or r[6]!=r[0]+step-1:raise ValueError('Invalid candle timestamp or ordering')
  previous=r[0]
  if r[6]>=now:continue # unfinished current candle never informs a signal
  if bars and r[0]!=bars[-1]['time']+step:raise ValueError('Candle interval gap')
  bars.append(dict(time=r[0],open=r[1],high=r[2],low=r[3],close=r[4],volume=r[5],closed=True))
 if not bars or now-(bars[-1]['time']+step)>2*step:raise ValueError('Historical source is stale for this interval')
 result=analyze(bars,strategy)
 policy.authorize(key,permit,'binance.candles',symbol=symbol)
 return dict(symbol=symbol,base_asset=rows[0].get('baseAsset'),quote_currency=rows[0].get('quoteAsset'),interval=interval,source='binance.klines',provenance='PUBLIC CLOSED-CANDLE SNAPSHOT · READ ONLY',received_at=time.time(),model='fixed educational rules; not trained or validated alpha',**result)
