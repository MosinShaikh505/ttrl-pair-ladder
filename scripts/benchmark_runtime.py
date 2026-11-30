"""Reproducible local microbenchmarks. Mock network latency is not live exchange latency."""
import argparse,hashlib,json,os,platform,statistics,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from backend.engine import Engine,encode
from backend.market import fixture
from backend.access import AccessPolicy
from backend.research import ResearchService
from authority_fixture import AuthorityFixture

def summary(samples):
    ordered=sorted(samples)
    return dict(samples=len(samples),p50_ms=statistics.median(samples),p95_ms=ordered[min(len(ordered)-1,int(len(ordered)*.95))],min_ms=min(samples),max_ms=max(samples))
def measure(fn,n):
    samples=[]
    for _ in range(n):
        start=time.perf_counter_ns();fn();samples.append((time.perf_counter_ns()-start)/1e6)
    return summary(samples)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--label',required=True);ap.add_argument('--output',required=True);ap.add_argument('--iterations',type=int,default=60);args=ap.parse_args()
    if not 10<=args.iterations<=2000:raise SystemExit('Iterations must be 10–2000')
    with tempfile.TemporaryDirectory() as directory:
        engine=Engine(directory+'/bench.sqlite');engine.advance(1800,True)
        policy=AccessPolicy()
        try:
            from backend.performance import PublicSnapshotHub
            hub=PublicSnapshotHub(engine,policy);render=hub.frame
        except ImportError:
            def render():
                data=engine.snapshot();data['live']=dict(status='FOUNDER APPROVAL REQUIRED',error=None,market=None,books={},execution='DISABLED',separate_from_paper=True);data['access']=policy.public();return encode(data).encode()
        wire=render();cold=measure(lambda:engine.snapshot(),max(10,args.iterations//3));warm=measure(render,args.iterations)
        # The same tick sequence is used before/after, including round boundaries.
        ticks=[i%600 for i in range(180,180+args.iterations)];iterator=iter(ticks)
        feed=measure(lambda:fixture(next(iterator)),args.iterations)
        h=hashlib.sha256()
        for tick in range(600):
            f=fixture(tick);data={a:{**{k:v for k,v in m.items() if k!='books'},'books':{s:b.public() for s,b in m['books'].items()}} for a,m in f.items()};h.update(encode(data).encode())
        authority=AuthorityFixture(directory);grant=authority.grant(scopes=['polymarket.read','spot.read','binance.read']);research=ResearchService(engine,authority.policy)
        def network(base,path,params=None):
            time.sleep(.01) # Controlled 10 ms per request; no external calls.
            now=time.time()
            if base=='https://gamma-api.polymarket.com':return [dict(slug='btc-updown-5m-test',conditionId='c1',outcomes=['Up','Down'],clobTokenIds=['1','2'])]
            if base=='https://clob.polymarket.com':return dict(asset_id=params['token_id'],market='c1',timestamp=int(now*1000),bids=[dict(price='.4',size='10')],asks=[dict(price='.5',size='10')])
            if base=='https://api.exchange.coinbase.com':return dict(price='58000',time=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(now)))
            if base=='https://api.binance.com':return [dict(p='58000',T=int(now*1000))]
            raise AssertionError('Unexpected network origin')
        with patch('backend.market.PolymarketReader.get',side_effect=network):
            research.start(authority.client_key,grant,'btc-updown-5m-test',reference_spot=True,reference_binance=True)
            network_times=measure(research.poll_once,10)
        assert research.status=='OBSERVING',research.error
        result=dict(label=args.label,python=platform.python_version(),platform=platform.system(),cpu_count=os.cpu_count(),iterations=args.iterations,
            cold_full_snapshot=cold,public_frame=warm,fixture_tick=feed,all_sources_mock_10ms=network_times,public_frame_bytes=len(wire),fixture_600_tick_sha256=h.hexdigest(),
            journal_entries=engine.audit()['count'],paper_equity=engine.snapshot()['equity'],
            limits='Single-process local synthetic workload; network mocked at 10 ms/request; no live-exchange, browser, native-device, end-to-end trading or competitor benchmark. Filesystem and CPU scheduling affect results.')
        Path(args.output).write_text(json.dumps(result,indent=2));engine.close();print(json.dumps(result,indent=2))
if __name__=='__main__':main()
