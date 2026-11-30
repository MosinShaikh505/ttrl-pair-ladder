"""Local end-to-end protocol drill using disposable authority and synthetic frames."""
import copy
import json
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.engine import Engine
from backend.market import PolymarketReader
from backend.raw_archive import list_runs,verify_run
from backend.research import ResearchService
from backend.streaming import observe
from tests.authority_fixture import AuthorityFixture


def drill():
    from websockets.sync.server import serve
    from websockets.sync.client import connect
    from websockets.exceptions import ConnectionClosedOK
    with tempfile.TemporaryDirectory(prefix='ttrl-raw-drill-') as root:
        authority=AuthorityFixture(root);engine=Engine(root+'/paper.sqlite')
        service=ResearchService(engine,authority.policy);reader=PolymarketReader()
        slug='btc-updown-5m-test';metadata=dict(id='local-test-condition',tokens=['1','2'],outcomes=['UP','DOWN'])
        permit=authority.grant(scopes=['polymarket.read','polymarket.stream','research.raw','research.replay'])
        service.start(authority.client_key,permit,slug,stream=True,record_raw=True)
        before=engine.snapshot();subscriptions=[]
        def handler(socket):
            subscriptions.append(json.loads(socket.recv(timeout=3)))
            stamp=str(time.time()*1000)
            for token in ['1','2']:
                socket.send(json.dumps(dict(event_type='book',asset_id=token,market=metadata['id'],timestamp=stamp,
                    bids=[dict(price='.4',size='10')],asks=[dict(price='.6',size='12')]),indent=2))
            socket.send(json.dumps(dict(event_type='price_change',market=metadata['id'],timestamp=stamp,
                price_changes=[dict(asset_id='1',side='BUY',price='.45',size='7')])))
            try:socket.recv(timeout=3)
            except ConnectionClosedOK:pass
        server=serve(handler,'127.0.0.1',0);thread=threading.Thread(target=server.serve_forever);thread.start()
        def connector():return connect('ws://127.0.0.1:'+str(server.socket.getsockname()[1]),proxy=None,close_timeout=.1)
        def discover(_):reader.market=metadata;return metadata
        def stopper():
            deadline=time.monotonic()+3
            while time.monotonic()<deadline:
                with engine.lock:count=engine.db.execute('SELECT COUNT(*) FROM raw_frames').fetchone()[0]
                if count==3:
                    service.stop_job(authority.client_key,permit);return
                service.stop.wait(.01)
            service.stop.set()
        stop_thread=threading.Thread(target=stopper);stop_thread.start()
        try:
            with patch.object(reader,'discover',side_effect=discover):
                observe(service,copy.deepcopy(service.job),service.generation,reader,connector)
            run=list_runs(engine,authority.policy,authority.client_key,permit,slug)['runs'][0]
            proof=verify_run(engine,authority.policy,authority.client_key,permit,slug,run['id'])
            repeated=verify_run(engine,authority.policy,authority.client_key,permit,slug,run['id'])
            after=engine.snapshot()
            assert proof==repeated and proof['verified'] and proof['frames']==3
            assert proof['final_books']['UP']['bids'][0]==[.45,7.]
            assert before['cash']==after['cash'] and before['audit']==after['audit']
            return dict(test_only=True,transport='Real local loopback WebSocket; synthetic messages; not public exchange connectivity',
                subscription=subscriptions[0],status=run['status'],proof=proof,repeated_result_identical=proof==repeated,
                paper_cash_unchanged=before['cash']==after['cash'],paper_journal_unchanged=before['audit']==after['audit'],
                credentials_in_output=False,ci_run=False)
        finally:
            service.stop.set();stop_thread.join();server.shutdown();thread.join();engine.close()


if __name__=='__main__':
    print(json.dumps(drill(),indent=2))
