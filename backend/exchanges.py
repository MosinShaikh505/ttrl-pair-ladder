"""Binance public trade snapshots only. No account keys or trade endpoints."""
import math,time,urllib.error
from .market import PolymarketReader
from .concurrency import parallel_reads
class BinanceReader:
    def __init__(self):self.data={};self.error=None;self.blocked=False
    def poll(self):
        if self.blocked:return
        try:
            parsed={}
            def read(asset):
                symbol=asset+'USDT';raw=PolymarketReader.get('https://api.binance.com','/api/v3/aggTrades',{'symbol':symbol,'limit':1})
                if not isinstance(raw,list) or not raw:raise ValueError('Empty Binance trade response')
                trade=raw[-1];price=float(trade['p']);stamp=float(trade['T'])/1000
                if not math.isfinite(price) or price<=0 or not math.isfinite(stamp) or not -2<=time.time()-stamp<=15:raise ValueError('Invalid or stale Binance trade')
                return asset,dict(product=symbol,price=price,quote_currency='USDT',source='binance.spot',source_ts=stamp,received_at=time.time(),settlement_oracle=False)
            parsed=dict(parallel_reads(read,('BTC','ETH','BNB')))
            self.data=parsed;self.error=None
        except Exception as exc:
            self.data={};self.error=f'{type(exc).__name__}: {exc}'
            if isinstance(exc,urllib.error.HTTPError) and exc.code in (401,403,418,429,451):self.blocked=True
    def public(self):
        return {a:v for a,v in self.data.items() if -2<=time.time()-v['source_ts']<=15}

def authorized_binance_snapshot(policy,client_key,permit):
    policy.authorize(client_key,permit,'binance.read')
    reader=BinanceReader();reader.poll()
    # Do not publish a result if approval expired/revoked during the request.
    policy.authorize(client_key,permit,'binance.read')
    return dict(source='binance.spot',data=reader.public(),error=reader.error,blocked=reader.blocked,quote_currency='USDT',execution='DISABLED',provenance='PUBLIC TRADE SNAPSHOT · COMPARISON ONLY')
