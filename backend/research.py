"""Permission-gated read-only market observation; never used for paper execution."""
import copy,json,math,threading,time,urllib.error
from datetime import datetime,timezone
from .access import AccessDenied
from .raw_archive import RawArchive,RecordingLimit
from .market import PolymarketReader
from .exchanges import BinanceReader
from .concurrency import parallel_reads
from .performance import latency_summary
from collections import deque

SOURCES=[
 dict(id='binance.spot',role='BTC/USDT, ETH/USDT and BNB/USDT comparison trades',url='https://api.binance.com',transport='HTTPS public trade snapshots every 5 seconds; separate approval',execution=False),
 dict(id='trustwallet.injected',role='Founder-approved public account and native balance viewing',url='https://trustwallet.com',transport='User-initiated injected EVM provider; no signing or transfers',execution=False),
 dict(id='polymarket.gamma',role='market discovery and resolution metadata',url='https://gamma-api.polymarket.com',transport='HTTPS GET',execution=False),
 dict(id='polymarket.clob',role='UP/DOWN outcome order books',url='https://clob.polymarket.com',transport='HTTPS snapshots every 5 seconds or separately approved WebSocket',execution=False),
 dict(id='coinbase.exchange',role='BTC/USD and ETH/USD comparison spot',url='https://api.exchange.coinbase.com',transport='HTTPS ticker snapshots every 5 seconds',execution=False),
 dict(id='market.resolution_source',role='official settlement source specified by each market',url=None,transport='metadata only; oracle stream not connected',execution=False),
]
class SpotReader:
    def __init__(self):self.data={};self.error=None
    def poll(self):
        parsed={}
        def read(asset):
            product=asset+'-USD';raw=PolymarketReader.get('https://api.exchange.coinbase.com',f'/products/{product}/ticker')
            price=float(raw['price']);stamp=datetime.fromisoformat(raw['time'].replace('Z','+00:00')).timestamp()
            if not math.isfinite(price) or price<=0 or not math.isfinite(stamp) or time.time()-stamp>15 or stamp>time.time()+2:raise ValueError('Invalid or stale reference spot')
            return asset,dict(product=product,price=price,source='coinbase.exchange',source_ts=stamp,received_at=time.time(),settlement_oracle=False)
        parsed=dict(parallel_reads(read,('BTC','ETH'),max_workers=2))
        self.data=parsed;self.error=None
    def public(self):
        return {a:v for a,v in self.data.items() if time.time()-v['source_ts']<=15}

class ResearchService:
    def __init__(self,engine,policy,interval=5):
        self.engine=engine;self.raw=RawArchive(engine);self.policy=policy;self.interval=interval;self.lock=threading.RLock();self.poll_lock=threading.Lock();self.stop=threading.Event()
        self.reader=PolymarketReader();self.spot=SpotReader();self.binance=BinanceReader();self.job=None;self.generation=0;self.status='LOCKED';self.error=None;self.durations=deque(maxlen=256)
        with engine.lock:
            engine.db.executescript('''CREATE TABLE IF NOT EXISTS research_observations(id INTEGER PRIMARY KEY AUTOINCREMENT,account_id TEXT NOT NULL,device_id TEXT NOT NULL,grant_id TEXT NOT NULL,received_at REAL NOT NULL,payload TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS research_account ON research_observations(account_id,id);''');engine.db.commit()
    def start(self,client_key,permit,slug,reference_spot=False,reference_binance=False,stream=False,record_raw=False):
        principal=self.policy.authorize(client_key,permit,'polymarket.read',slug)
        if record_raw:
            if not stream:raise ValueError('Exact frame recording requires WebSocket mode')
            self.policy.authorize(client_key,permit,'research.raw',slug)
        if stream:self.policy.authorize(client_key,permit,'polymarket.stream',slug)
        if stream and (reference_spot or reference_binance):raise ValueError('Stream mode uses independent comparison snapshots')
        if reference_spot:self.policy.authorize(client_key,permit,'spot.read',slug)
        if reference_binance:self.policy.authorize(client_key,permit,'binance.read',slug)
        if not isinstance(slug,str) or not 3<=len(slug)<=160 or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in slug):raise ValueError('Invalid market slug')
        with self.lock:
            # One observer in this local single-operator version. No silent account takeover.
            if self.job and (self.job['account_id'],self.job['device_id'])!=(principal['account_id'],principal['device_id']):raise AccessDenied('Observation is already assigned to another principal')
            self.generation+=1
            self.job=dict(record_raw=record_raw,stream=stream,client_key=client_key,permit=permit,slug=slug,reference_spot=reference_spot,reference_binance=reference_binance,**principal)
            self.status='CONNECTING';self.error=None;self.reader=PolymarketReader();self.spot=SpotReader();self.binance=BinanceReader()
        return principal
    def poll_once(self):
        if not self.poll_lock.acquire(blocking=False):return
        started=time.perf_counter_ns();observed=False
        try:
            with self.lock:job=copy.deepcopy(self.job);generation=self.generation;binance=copy.deepcopy(self.binance)
            if not job:return
            observed=True
            try:
                self.policy.authorize(job['client_key'],job['permit'],'polymarket.read',job['slug'])
                reader=PolymarketReader();spot=SpotReader()
                if job.get('stream'):
                    observed=False  # HTTP timing excludes a long-lived streaming session.
                    from .streaming import observe
                    observe(self,job,generation,reader)
                    return
                if job['reference_spot']:self.policy.authorize(job['client_key'],job['permit'],'spot.read',job['slug'])
                if job['reference_binance']:self.policy.authorize(job['client_key'],job['permit'],'binance.read',job['slug'])
                def read_source(source):
                    if source=='market':reader.discover(job['slug']);reader.poll()
                    elif source=='spot':
                        try:spot.poll()
                        except Exception as e:spot.error=f'{type(e).__name__}: {e}';spot.data={}
                    elif source=='binance':binance.poll()
                sources=['market']+(['spot'] if job['reference_spot'] else [])+(['binance'] if job['reference_binance'] else [])
                parallel_reads(read_source,sources)
                # Revocation or expiry during a network request must prevent publication and recording.
                principal=self.policy.authorize(job['client_key'],job['permit'],'polymarket.read',job['slug'])
                if job['reference_spot']:self.policy.authorize(job['client_key'],job['permit'],'spot.read',job['slug'])
                if job['reference_binance']:self.policy.authorize(job['client_key'],job['permit'],'binance.read',job['slug'])
                market_snapshot=reader.public()
                if not market_snapshot['books']:raise ValueError('Market snapshot expired during observation')
                payload=dict(binance=binance.public() if job['reference_binance'] else {},binance_error=binance.error if job['reference_binance'] else None,market=market_snapshot,reference_spot=spot.public(),reference_error=spot.error,provenance='PUBLIC LIVE SNAPSHOT · READ ONLY',transport='polling',interval_seconds=self.interval)
                with self.lock:
                    if generation!=self.generation:return
                    with self.engine.lock:
                        self.engine.db.execute('INSERT INTO research_observations(account_id,device_id,grant_id,received_at,payload) VALUES(?,?,?,?,?)',(principal['account_id'],principal['device_id'],principal['grant_id'],time.time(),json.dumps(payload,allow_nan=False,sort_keys=True)))
                        self.engine.db.commit()
                    self.reader=reader;self.spot=spot;self.binance=binance;self.status='OBSERVING';self.error=None
            except Exception as exc:
                with self.lock:
                    if generation!=self.generation:return
                    self.reader=PolymarketReader();self.spot=SpotReader();self.binance=BinanceReader();self.status='LOCKED' if isinstance(exc,AccessDenied) else 'BLOCKED';self.error=f'{type(exc).__name__}: {exc}'
                    response=getattr(exc,'response',None)
                    if getattr(response,'status_code',None) in (401,403,418,429,451):self.job=None;self.generation+=1
                    # Access failures halt until an authorized restart. Provider errors retry on schedule.
                    if isinstance(exc,(AccessDenied,RecordingLimit)) or isinstance(exc,urllib.error.HTTPError) and exc.code in (401,403,418,429,451):self.job=None;self.generation+=1
        finally:
            if observed:
                with self.lock:self.durations.append((time.perf_counter_ns()-started)/1e6)
            self.poll_lock.release()
    def snapshot(self,client_key,permit):
        principal=self.policy.authorize(client_key,permit,'polymarket.read')
        with self.lock:
            if self.job and (self.job['account_id'],self.job['device_id'])!=(principal['account_id'],principal['device_id']):raise AccessDenied('Observation belongs to another principal')
            if self.job and self.job.get('stream'):self.policy.authorize(client_key,permit,'polymarket.stream',self.job['slug'])
            result=dict(recording_requested=bool(self.job and self.job.get('record_raw')),transport='websocket' if self.job and self.job.get('stream') else 'polling',status=self.status,error=self.error,mode='RESEARCH_READ_ONLY',execution='DISABLED',sources=SOURCES,principal=principal)
            if self.job and self.job['slug'] in principal['markets']:
                result.update(binance=self.binance.public() if 'binance.read' in principal['scopes'] else {},binance_error=self.binance.error if 'binance.read' in principal['scopes'] else None,binance_blocked=self.binance.blocked if 'binance.read' in principal['scopes'] else False,live=self.reader.public(),reference_spot=self.spot.public() if 'spot.read' in principal['scopes'] else {},reference_error=self.spot.error if 'spot.read' in principal['scopes'] else None,market_slug=self.job['slug'],auto_refresh_seconds=.5 if self.job.get('stream') else self.interval)
            else:result.update(live=dict(status='NOT CONNECTED',books={},market=None,error=None),reference_spot={})
            from .data_quality import assess
            result['data_quality']=assess(result['live'],time.time())
            return result
    def stop_job(self,client_key,permit):
        self.snapshot(client_key,permit)
        with self.lock:self.job=None;self.generation+=1;self.reader=PolymarketReader();self.spot=SpotReader();self.binance=BinanceReader();self.status='LOCKED';self.error=None
    def performance(self):
        with self.lock:return dict(status=self.status,observation_latency=latency_summary(self.durations),poll_interval_seconds=self.interval,transport='WEBSOCKET SESSION' if self.job and self.job.get('stream') else 'BOUNDED PARALLEL HTTP SNAPSHOTS',live_latency_certified=False)
    def worker(self):
        while not self.stop.is_set():
            self.poll_once();self.stop.wait(self.interval)
