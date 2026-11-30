"""Public CLOB stream, isolated from paper accounting and gated on every receive."""
import copy,json,math,time
from decimal import Decimal
from .access import AccessDenied,strict_json
from .market import PolymarketReader

URL='wss://ws-subscriptions-clob.polymarket.com/ws/market'
class StreamBooks:
    """Full depth retained for deltas; published views contain only top fifteen levels."""
    def __init__(self,market):self.market=market;self.books={};self.stamps={}
    @staticmethod
    def number(value,price=False):
        n=Decimal(str(value))
        if not n.is_finite() or n<0 or (price and not 0<n<1):raise ValueError('Invalid stream level')
        return n
    def apply(self,event,now=None):
        now=time.time() if now is None else now
        kind=event.get('event_type')
        if kind not in ('book','price_change'):return False
        if event.get('market')!=self.market['id']:raise ValueError('Unexpected stream market')
        stamp=float(event['timestamp'])/1000
        if not math.isfinite(stamp) or not -2<=now-stamp<=15:raise ValueError('Stale stream event')
        books=copy.deepcopy(self.books);stamps=dict(self.stamps)
        if kind=='book':
            token=event['asset_id'];changes=[(token,None)]
        else:
            raw=event['price_changes']
            if not isinstance(raw,list) or not 1<=len(raw)<=1000:raise ValueError('Invalid stream delta batch')
            changes=[(c['asset_id'],c) for c in raw]
        for token,change in changes:
            if token not in self.market['tokens'] or stamp<stamps.get(token,0):raise ValueError('Unexpected token or timestamp regression')
            if kind=='book':
                book={}
                for side in ('bids','asks'):
                    levels=event[side]
                    if not isinstance(levels,list) or len(levels)>10000:raise ValueError('Stream depth limit')
                    book[side]={}
                    for level in levels:
                        p=self.number(level['price'],True);q=self.number(level['size'])
                        if p in book[side]:raise ValueError('Duplicate stream level')
                        if q:book[side][p]=q
                books[token]=book
            else:
                if token not in books:raise ValueError('Delta before full snapshot')
                side={'BUY':'bids','SELL':'asks'}.get(change['side'])
                if not side:raise ValueError('Invalid stream side')
                p=self.number(change['price'],True);q=self.number(change['size'])
                if q:books[token][side][p]=q
                else:books[token][side].pop(p,None)
            b=books[token]
            if any(len(b[s])>10000 for s in ('bids','asks')):raise ValueError('Stream depth limit')
            if b['bids'] and b['asks'] and max(b['bids'])>=min(b['asks']):raise ValueError('Crossed stream book')
            stamps[token]=stamp
        self.books=books;self.stamps=stamps
        return True
    def public(self,now=None):
        now=time.time() if now is None else now
        if set(self.books)!=set(self.market['tokens']) or any(not -2<=now-t<=15 for t in self.stamps.values()):return {}
        return {outcome:dict(token=token,timestamp=self.stamps[token],**{s:[[float(p),float(q)] for p,q in sorted(self.books[token][s].items(),reverse=s=='bids')[:15]] for s in ('bids','asks')}) for outcome,token in zip(self.market['outcomes'],self.market['tokens'])}

def connect_market():
    # Fixed provider only. Credentials are NEVER forwarded to the exchange.
    from websockets.sync.client import connect
    return connect(URL,open_timeout=7,close_timeout=1,max_size=1048576,max_queue=16,ping_interval=None,compression=None)

def observe(service,job,generation,reader,connector=None):
    def authorize():
        if service.stop.is_set():return False
        with service.lock:
            if generation!=service.generation:return False
        scopes=['polymarket.read','polymarket.stream']+(['research.raw'] if job.get('record_raw') else [])
        for scope in scopes:
            principal=service.policy.authorize(job['client_key'],job['permit'],scope,job['slug'])
        return principal
    if not authorize():return
    reader.discover(job['slug'])
    principal=authorize()
    if not principal:return
    books=StreamBooks(reader.market);started=time.monotonic();ping_at=started;published=0;run=None;status='ENDED'
    try:
        with (connector or connect_market)() as socket:
            if not authorize():return
            socket.send(json.dumps(dict(assets_ids=reader.market['tokens'],type='market')))
            if job.get('record_raw'):
                with service.lock:
                    principal=authorize()
                    if not principal:return
                    run=service.raw.begin(principal,job['slug'],reader.market)
            # Reconnect for two fresh snapshots. The venue protocol has no sequence guarantee.
            while time.monotonic()-started<60:
                if not authorize():status='STOPPED';break
                now=time.monotonic()
                if now-ping_at>=10:socket.send('PING');ping_at=now
                try:raw=socket.recv(timeout=.5)
                except TimeoutError:
                    if time.monotonic()-started>15 and not books.public():raise ValueError('Stream books stale; resynchronization required')
                    continue
                received=time.time()
                if not authorize():status='STOPPED';break
                if raw=='PONG':continue
                if not isinstance(raw,str) or len(raw.encode())>1048576:raise ValueError('Invalid stream frame')
                events=strict_json(raw);events=events if isinstance(events,list) else [events]
                if len(events)>1000 or any(not isinstance(e,dict) for e in events):raise ValueError('Invalid stream batch')
                changed=False
                for event in events:changed=books.apply(event,now=received) or changed
                view=books.public(now=received)
                # Store every accepted data frame, including the first one-sided snapshot.
                # Persist before normalized publication; a full archive halts rather than silently dropping.
                with service.lock:
                    if not authorize():status='STOPPED';break
                    if run:service.raw.append(run,received,raw,view)
                    if not changed or not view:continue
                    reader.books=view;reader.last_success=received;reader.status='LIVE READ ONLY'
                    service.reader=copy.deepcopy(reader);service.status='OBSERVING';service.error=None
                    if time.monotonic()-published>=.5:
                        principal=authorize()
                        if not principal:status='STOPPED';break
                        payload=dict(market=reader.public(),transport='websocket',execution='DISABLED',raw_run_id=run)
                        with service.engine.lock:
                            service.engine.db.execute('INSERT INTO research_observations(account_id,device_id,grant_id,received_at,payload) VALUES(?,?,?,?,?)',(principal['account_id'],principal['device_id'],principal['grant_id'],received,json.dumps(payload,allow_nan=False,sort_keys=True)))
                            service.engine.db.commit()
                        published=time.monotonic()
    except Exception:
        status='FAILED';raise
    finally:
        if run:service.raw.finish(run,status)
    with service.lock:
        if generation==service.generation:service.reader=PolymarketReader();service.status='RESYNCING'
