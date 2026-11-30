"""Validated market data and deterministic synthetic research feed. No order submission."""
from __future__ import annotations
import json, math, random, time, urllib.request, urllib.parse
from decimal import Decimal, ROUND_HALF_UP
from dataclasses import dataclass
from functools import lru_cache
from .concurrency import parallel_reads
D = Decimal
MICRO = D('0.000001')
def money(v):
    x=D(str(v))
    if not x.is_finite(): raise ValueError('Non-finite amount')
    return x.quantize(MICRO, rounding=ROUND_HALF_UP)
def fee(qty,price,rate):
    # Cash-equivalent paper fee; actual venue share deduction/rounding is NOT emulated.
    return money(D(qty)*price*rate*(1-price))
@dataclass
class Book:
    asset: str
    market: str
    side: str
    ts: float
    bids: list
    asks: list
    fee_rate: Decimal
    source: str
    def validate(self,now,max_age=8):
        if not math.isfinite(self.ts) or self.ts>now+2 or now-self.ts>max_age:
            raise ValueError('Stale or future book')
        if self.side not in ('UP','DOWN') or not self.market: raise ValueError('Invalid market')
        for levels in (self.bids,self.asks):
            if not levels: raise ValueError('Empty book')
            for p,q in levels:
                if not p.is_finite() or not 0<p<1 or not isinstance(q,int) or q<1:
                    raise ValueError('Invalid price or quantity')
        if self.bids[0][0]>=self.asks[0][0]: raise ValueError('Crossed book')
        if self.bids!=sorted(self.bids,reverse=True) or self.asks!=sorted(self.asks):
            raise ValueError('Unsorted book')
        if not self.fee_rate.is_finite() or not 0<=self.fee_rate<=1: raise ValueError('Unknown fee')
    def public(self):
        return dict(asset=self.asset,market=self.market,side=self.side,ts=self.ts,
            bids=[[float(p),q] for p,q in self.bids],asks=[[float(p),q] for p,q in self.asks],
            fee_rate=float(self.fee_rate),source=self.source)

@lru_cache(maxsize=16)
def _round_path(asset_index,round_id):
    """Immutable deterministic path; fixture exposes only the current prefix value."""
    base=58700 if asset_index==0 else 2035
    rng=random.Random(314159+asset_index*100000+round_id)
    path=[base*(1+round_id*0.0003)]
    for _ in range(300):path.append(path[-1]*math.exp(rng.gauss(0,0.00028)))
    return tuple(path)

def fixture(tick):
    """Seeded synthetic scenario. One tick = 1 simulated second, rounds = 300 ticks.
    Each observation depends only on tick and seed. No future prices reach the engine.
    Fair probability is an assumption of this fixture, NOT a trained forecast.
    """
    out={}
    for idx,asset in enumerate(('BTC','ETH')):
        n=tick%300; round_id=tick//300
        path=_round_path(idx,round_id)
        spot=path[n+1];strike=path[0];remaining=300-n
        z=math.log(spot/strike)/(0.00028*math.sqrt(max(1,remaining)))
        fair=max(.025,min(.975,.5*(1+math.erf(z/math.sqrt(2)))))
        noise=.045*math.sin(tick*.14+idx*1.7)+.012*math.sin(tick*.71)
        mid=max(.03,min(.97,fair+noise))
        books={}
        for side in ('UP','DOWN'):
            m=mid if side=='UP' else 1-mid
            ask=D(str(round(min(.99,m+.008),3)))
            bid=D(str(round(max(.001,m-.008),3)))
            asks=[];bids=[]
            for i in range(6):
                ap=ask+D(i)*D('.004');bp=bid-D(i)*D('.004')
                q=4+((tick*7+i*13+idx*5)%29)
                if ap<1:asks.append([ap,q])
                if bp>0:bids.append([bp,q+3])
            books[side]=Book(asset,f'{asset}-SYN-{round_id}',side,float(tick),bids,asks,D('.05') if asset=='BTC' else D('.01'),'SYNTHETIC')
        out[asset]=dict(asset=asset,market=f'{asset}-SYN-{round_id}',round=round_id,
            remaining=remaining,spot=spot,strike=strike,fair=fair,books=books,ts=float(tick))
    return out

class PolymarketReader:
    """Fixed-origin GET-only connector. No private keys or money-moving endpoints."""
    def __init__(self): self.status='NOT CONNECTED';self.error=None;self.market=None;self.books={};self.last_success=None
    @staticmethod
    def get(base,path,params=None):
        url=base+path+('?' + urllib.parse.urlencode(params) if params else '')
        req=urllib.request.Request(url,headers={'User-Agent':'TTRL-Pair-Research/1.0','Accept':'application/json'})
        with urllib.request.urlopen(req,timeout=7) as resp:
            if int(resp.headers.get('Content-Length','0'))>2_000_000:raise ValueError('Oversized response')
            payload=resp.read(2_000_001)
            if len(payload)>2_000_000:raise ValueError('Oversized response')
            return json.loads(payload)
    def discover(self,slug):
        if not isinstance(slug,str) or not 3<=len(slug)<=160 or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in slug):
            raise ValueError('Enter an exact lowercase market slug')
        result=self.get('https://gamma-api.polymarket.com','/markets',{'slug':slug})
        if not isinstance(result,list) or not result:raise ValueError('Market not found')
        m=result[0]
        if m.get('slug')!=slug:raise ValueError('Provider returned a different market')
        def arr(k):
            v=m.get(k,[]);return json.loads(v) if isinstance(v,str) else v
        outcomes=arr('outcomes');tokens=arr('clobTokenIds')
        if len(tokens)!=2 or len(outcomes)!=2 or len(set(tokens))!=2 or len(set(outcomes))!=2:raise ValueError('Two distinct outcomes and tokens required')
        if any(not isinstance(t,str) or not t.isdigit() for t in tokens):raise ValueError('Invalid outcome token IDs')
        self.market=dict(id=m.get('conditionId'),slug=m.get('slug'),question=m.get('question'),
            outcomes=outcomes,tokens=tokens,closed=m.get('closed'),active=m.get('active'),
            resolution_source=m.get('resolutionSource'),description=m.get('description'),start=m.get('startDate'),end=m.get('endDate'),accepting_orders=m.get('acceptingOrders'),fees_enabled=m.get('feesEnabled'))
        self.status='METADATA READY';self.error=None;self.books={}
        return self.market
    def poll(self):
        if not self.market: raise ValueError('Discover a market first')
        self.status='CONNECTING';parsed={}
        try:
            condition=self.market.get('id')
            if not isinstance(condition,str) or not condition:raise ValueError('Market condition identity required')
            def read(pair):
                outcome,token=pair
                raw=self.get('https://clob.polymarket.com','/book',{'token_id':token})
                stamp=float(raw['timestamp'])/1000
                bids=sorted([[float(x['price']),float(x['size'])] for x in raw['bids']],reverse=True)
                asks=sorted([[float(x['price']),float(x['size'])] for x in raw['asks']])
                if not bids or not asks or bids[0][0]>=asks[0][0]:raise ValueError('Empty or crossed exchange book')
                if any(not math.isfinite(p) or not math.isfinite(q) or not 0<p<1 or q<=0 for levels in (bids,asks) for p,q in levels):raise ValueError('Invalid exchange levels')
                if not math.isfinite(stamp) or time.time()-stamp>15 or stamp>time.time()+2:raise ValueError('Stale exchange timestamp')
                if str(raw.get('asset_id'))!=str(token):raise ValueError('Book token identity mismatch')
                if raw.get('market') is not None and raw['market']!=condition:raise ValueError('Book condition identity mismatch')
                return outcome,dict(bids=bids[:15],asks=asks[:15],timestamp=stamp,token=token)
            parsed=dict(parallel_reads(read,zip(self.market['outcomes'],self.market['tokens']),max_workers=2))
            self.books=parsed;self.last_success=time.time();self.status='LIVE READ ONLY';self.error=None
        except Exception as exc:
            self.books={};self.status='BLOCKED';self.error=f'{type(exc).__name__}: {exc}'
            raise
    def public(self):
        age=time.time()-self.last_success if self.last_success else None
        fresh=age is not None and 0<=age<=15 and self.status=='LIVE READ ONLY' and bool(self.books) and all(isinstance(b.get('timestamp'),(int,float)) and math.isfinite(b['timestamp']) and -2<=time.time()-b['timestamp']<=15 for b in self.books.values())
        return dict(status=self.status if self.status!='LIVE READ ONLY' or fresh else 'STALE',error=self.error,
            market=self.market,books=self.books if fresh else {},last_success=self.last_success,age=age,
            execution='DISABLED',separate_from_paper=True)
