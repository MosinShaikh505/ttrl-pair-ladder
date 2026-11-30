"""Shared immutable paper snapshots. No research authorization result is cached."""
from collections import deque
import statistics,threading,time
from .engine import encode

def latency_summary(values):
    ordered=sorted(values)
    if not ordered:return dict(samples=0,p50_ms=None,p95_ms=None)
    return dict(samples=len(ordered),p50_ms=statistics.median(ordered),p95_ms=ordered[min(len(ordered)-1,int(len(ordered)*.95))])

class PublicSnapshotHub:
    def __init__(self,engine,policy):
        self.engine=engine;self.policy=policy;self.lock=threading.RLock();self.key=None;self.paper=None;self.hits=0;self.builds=0;self.latencies=deque(maxlen=512)
    def frame(self):return self.frame_and_revision()[0]
    def frame_and_revision(self):
        with self.lock:
            with self.engine.lock:
                key=(self.engine._revision,self.engine.db.total_changes,self.engine.db.execute('PRAGMA data_version').fetchone()[0])
                if key!=self.key:
                    started=time.perf_counter_ns()
                    data=self.engine.snapshot() # All accounting and full journal checks still run on rebuild.
                    data['live']=dict(status='FOUNDER APPROVAL REQUIRED',error=None,market=None,books={},execution='DISABLED',separate_from_paper=True)
                    self.paper=encode(data).encode();self.key=key;self.builds+=1;self.latencies.append((time.perf_counter_ns()-started)/1e6)
                else:self.hits+=1
            # Public capability metadata is fresh; protected grant checks stay uncached elsewhere.
            access=encode(self.policy.public()).encode()
            return (self.paper[:-1]+b',"access":'+access+b'}',self.key[0])
    def stats(self):
        with self.lock:return dict(cache_hits=self.hits,core_builds=self.builds,core_build_latency=latency_summary(self.latencies),cached_core_bytes=len(self.paper) if self.paper else 0,scope='PUBLIC SYNTHETIC SNAPSHOT ONLY',authorization_cache=False)
