"""Explicit approved observation queue. Never moves capital or arms a strategy."""
import copy
import threading
import time
from datetime import datetime
from .access import AccessDenied
from .market import PolymarketReader


def authorize(policy,key,permit,markets):
    if not isinstance(markets,list) or not 1<=len(markets)<=10:raise ValueError('Approve 1–10 distinct exact market slugs')
    for slug in markets:
        if not isinstance(slug,str) or not 3<=len(slug)<=160 or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in slug):raise ValueError('Exact lowercase market slug required')
    if len(set(markets))!=len(markets):raise ValueError('Distinct market slugs required')
    for slug in markets:
        owner=policy.authorize(key,permit,'polymarket.read',slug)
        policy.authorize(key,permit,'research.rotate',slug)
    return owner


def boundary(value):
    if not isinstance(value,str):raise ValueError('Market start/end metadata required')
    parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
    if parsed.tzinfo is None:raise ValueError('Market timestamps require a timezone')
    return parsed.timestamp()


class MarketRotation:
    def __init__(self,research,strategy,clock=time.time):
        self.research=research;self.strategy=strategy;self.clock=clock;self.lock=threading.RLock();self.step_lock=threading.Lock();self.stop=threading.Event()
        self.generation=0;self.job=None;self.binding=None
        self.view=dict(status='STOPPED',reason='Explicit operator arming required',markets=[],index=0,current=None,completed=[],events=[])

    def event(self,reason):
        self.view['reason']=reason;self.view['events']=(self.view['events']+[dict(at=self.clock(),reason=reason)])[-30:]

    def active(self):
        with self.lock:return self.job is not None

    def start(self,key,permit,markets,guard):
        owner=authorize(self.research.policy,key,permit,markets);guard()
        with self.lock:
            if self.job:raise ValueError('Pause the current rotation before configuring another queue')
            if self.strategy.status=='RUNNING':raise ValueError('Pause paper strategy before arming observation rotation')
            observed=self.research.job
            if observed and (observed['account_id'],observed['device_id'])!=(owner['account_id'],owner['device_id']):raise AccessDenied('Observer belongs to another principal')
            if observed:self.research.stop_job(key,permit)
            self.generation+=1;self.binding=(owner['account_id'],owner['device_id'])
            self.job=dict(key=key,permit=permit,markets=list(markets),owner=owner,guard=guard,next_poll=0,current_end=None,current_condition=None,started=0)
            self.view=dict(status='ARMED',reason='Approved observation queue armed; trading remains separate',markets=list(markets),index=0,current=None,completed=[],events=[])
        return self.snapshot(key,permit)

    def pause(self,reason='Operator paused observation rotation'):
        with self.lock:
            self.generation+=1;self.job=None;self.view['status']='PAUSED';self.event(reason)
        self.strategy.pause(reason)

    def snapshot(self,key,permit):
        with self.lock:
            markets=list(self.view['markets']);generation=self.generation
        if not markets:owner=self.research.policy.authorize(key,permit,'research.rotate')
        else:owner=authorize(self.research.policy,key,permit,markets)
        with self.lock:
            if generation!=self.generation:raise AccessDenied('Rotation changed during status read; retry')
            if self.binding and self.binding!=(owner['account_id'],owner['device_id']):raise AccessDenied('Rotation belongs to another principal')
            result=copy.deepcopy(self.view)
        if markets:authorize(self.research.policy,key,permit,markets)
        else:self.research.policy.authorize(key,permit,'research.rotate')
        result.update(mode='RESEARCH_READ_ONLY',execution='DISABLED',strategy_auto_armed=False,
            inventory='Retained in each existing virtual account; no transfer, reset or guessed settlement',restart='Never auto-resumes')
        return result

    def tick(self):
        if not self.step_lock.acquire(blocking=False):return
        try:self._tick()
        finally:self.step_lock.release()

    def _tick(self):
        with self.lock:
            if not self.job:return
            job=self.job;generation=self.generation
        try:
            job['guard']();authorize(self.research.policy,job['key'],job['permit'],job['markets'])
            with self.lock:
                if generation!=self.generation:return
                current=self.view['current']
                if current:
                    observed=self.research.job
                    if not observed or observed['slug']!=current or (observed['account_id'],observed['device_id'])!=self.binding:
                        raise ValueError('Current approved observer changed or stopped')
                    if self.research.status=='LOCKED' or self.research.status=='BLOCKED' and self.clock()<job['current_end']:raise ValueError('Provider observation blocked; owner review required')
                    if self.clock()>=job['current_end']:
                        self.strategy.pause('Market ended; inventory retained for official settlement review')
                        self.research.stop_job(job['key'],job['permit'])
                        self.view['completed'].append(current);self.view['index']+=1;self.view['current']=None
                        job['next_poll']=0;self.event('Market ended; strategy paused and virtual inventory retained')
                    else:
                        if self.research.status=='OBSERVING':
                            with self.research.lock:metadata=copy.deepcopy(self.research.reader.market);books=self.research.reader.public().get('books')
                            if not metadata or metadata['id']!=job['current_condition'] or boundary(metadata.get('end'))!=job['current_end']:
                                raise ValueError('Observed market identity/end changed; owner review required')
                            if not books:raise ValueError('Current book stale; observation rotation paused')
                            self.view['status']='OBSERVING'
                        elif self.clock()-job['started']>20:raise ValueError('Observer did not become ready within 20 seconds')
                        return
                if self.view['index']>=len(job['markets']):
                    self.job=None;self.view['status']='FINISHED';self.event('Approved queue exhausted; no new account or strategy created');return
                if self.clock()<job['next_poll']:return
                slug=job['markets'][self.view['index']];job['next_poll']=self.clock()+5
            # At most one metadata request/tick; release control while the bounded GET is in flight.
            reader=PolymarketReader();metadata=reader.discover(slug)
            job['guard']();authorize(self.research.policy,job['key'],job['permit'],job['markets'])
            start,end=boundary(metadata.get('start')),boundary(metadata.get('end'))
            if start>=end or not isinstance(metadata.get('id'),str) or not metadata['id']:raise ValueError('Invalid market condition/time metadata')
            with self.lock:
                if generation!=self.generation:return
                if self.clock()>=end or metadata.get('closed') is True:
                    self.view['index']+=1;job['next_poll']=0;self.event('Expired/closed approved market skipped: '+slug);return
                if self.clock()<start:
                    self.view['status']='WAITING_OPEN';self.event('Waiting for approved market opening: '+slug);return
                if metadata.get('active') is not True or metadata.get('closed') is not False or metadata.get('accepting_orders') is not True:raise ValueError('Approved market is not active/accepting observations')
                self.strategy.pause('Observation market selection changed; explicit paper strategy arming required')
                self.research.start(job['key'],job['permit'],slug)
                self.view['current']=slug;self.view['status']='CONNECTING';job['current_end']=end;job['current_condition']=metadata['id'];job['started']=self.clock()
                self.event('Observing approved market: '+slug+'; strategy remains paused')
        except Exception as exc:
            with self.lock:
                if generation!=self.generation:return
                self.pause('Safety pause: '+str(exc))

    def worker(self):
        while not self.stop.wait(1):self.tick()
