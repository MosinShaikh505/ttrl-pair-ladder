"""Independent bounded watchdog for the local paper engine, not a live risk service."""
from collections import deque
import threading,time

class HealthMonitor:
 def __init__(self,engine,research,clock=time.monotonic):
  self.engine=engine;self.research=research;self.clock=clock;self.stop=threading.Event();self.alerts=deque(maxlen=100);self.lock=threading.Lock();self.previous=None
 def late(self):return self.engine.worker_expected and self.clock()-self.engine.worker_heartbeat>4
 def check(self):
  late=self.late();condition='WORKER_STALE' if late else 'OK'
  if late and self.engine.lock.acquire(timeout=.05):
   try:
    if self.engine.s['running']:
     self.engine.s['running']=False;self.engine.s['killed']=True;self.engine.log('WATCHDOG',dict(reason='Independent watchdog: paper worker heartbeat stale'));self.engine._persist()
   finally:self.engine.lock.release()
  with self.lock:
   if condition!=self.previous:
    if late:self.alerts.append(dict(at=time.time(),severity='CRITICAL',code=condition,message='Paper worker heartbeat stale; new run/order requests denied. If the engine lock is stuck, the watchdog cannot forcibly unlock it.'))
    elif self.previous:self.alerts.append(dict(at=time.time(),severity='INFO',code='HEARTBEAT_RECOVERED',message='Worker heartbeat recovered; a killed session stays killed.'))
    self.previous=condition
 def snapshot(self):
  self.check();e=self.engine;age=max(0,self.clock()-e.worker_heartbeat)
  with self.lock:alerts=list(self.alerts)[-20:][::-1]
  if not e.lock.acquire(timeout=.05):return dict(status='CRITICAL',worker_age_seconds=age,engine_lock='BUSY',alerts=alerts,live_execution='DISABLED')
  try:paper=dict(running=e.s['running'],killed=e.s['killed'],tick=e.s['tick'],fills=e.s['fill_count'],startup_integrity=e.startup_verification['valid'])
  finally:e.lock.release()
  feed=dict(status='UNAVAILABLE',age_seconds=None,stale=False)
  if self.research.lock.acquire(timeout=.02):
   try:
    observed=self.research.reader.public();feed=dict(status=observed['status'],age_seconds=observed.get('age'),stale=bool(self.research.job and self.research.status=='OBSERVING' and not observed.get('books')))
   finally:self.research.lock.release()
  return dict(feed=feed,status='CRITICAL' if self.late() else 'WARNING' if feed['stale'] else 'OK',worker='ACTIVE' if e.worker_expected else 'MANUAL ONLY',worker_age_seconds=age,engine_lock='AVAILABLE',paper=paper,alerts=alerts,watchdog='Local heartbeat check; does not submit/cancel exchange orders',live_execution='DISABLED')
 def worker(self):
  while not self.stop.wait(.5):
   try:self.check()
   except Exception:
    with self.lock:self.alerts.append(dict(at=time.time(),severity='CRITICAL',code='WATCHDOG_CHECK_FAILED',message='Watchdog check failed; inspect local service'))
