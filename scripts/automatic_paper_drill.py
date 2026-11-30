"""Real local mTLS + background virtual strategy proof; provider responses mocked."""
import json
import ssl
import sys
import tempfile
import threading
import time
import urllib.request
import urllib.error
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.engine import Engine
from backend.operator_auth import OperatorAuth,credential
from backend.server import Server
from backend.transport import server_context
from tests.deployment_fixture import DeploymentFixture
from tests.tls_fixture import certificates


def drill():
    with tempfile.TemporaryDirectory(prefix='ttrl-auto-mtls-drill-') as root:
        root=Path(root);f=DeploymentFixture(root/'activation');auth=f.authority;c=certificates(root/'tls')
        p=root/'operator-account.json';p.write_text(json.dumps(credential('temporary-auto-drill-password')));p.chmod(0o600)
        engine=Engine(root/'paper.sqlite');before=engine.snapshot()
        server=Server(('127.0.0.1',0),engine,policy=auth.policy,deployment=f.policy,operator=OperatorAuth(p))
        server.require_https=True;server.tls_context=server_context(c['server'],c['server_key'],c['ca'])
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        strategy_thread=threading.Thread(target=server.paper_strategy.worker,daemon=True);strategy_thread.start()
        context=ssl.create_default_context(cafile=c['ca']);context.load_cert_chain(c['client'],c['client_key'])
        base='https://localhost:'+str(server.server_port);cookie='';csrf='';slug='btc-updown-5m-test'
        permit=auth.grant(scopes=['polymarket.read','research.paper','research.strategy'])
        def call(path,body=None):
            request=urllib.request.Request(base+path,headers={'Content-Type':'application/json','Cookie':cookie,'X-Terminal-Token':csrf,'X-Client-Key':auth.client_key,'X-Founder-Grant':permit},data=json.dumps(body).encode() if body is not None else None)
            with urllib.request.urlopen(request,context=context,timeout=4) as response:return json.load(response),response.headers
        def upstream(base,path,params=None):
            if path=='/markets':return [dict(conditionId='auto-drill-condition',slug=slug,outcomes=['UP','DOWN'],clobTokenIds=['1','2'],active=True,closed=False,acceptingOrders=True,endDate=datetime.fromtimestamp(time.time()+300,timezone.utc).isoformat())]
            if path=='/book':return dict(asset_id=params['token_id'],market='auto-drill-condition',timestamp=str(time.time()*1000),bids=[dict(price='.39',size='20')],asks=[dict(price='.4',size='20')])
            raise AssertionError('Unexpected provider operation')
        def wait_fills(account,expected):
            deadline=time.monotonic()+4
            while time.monotonic()<deadline:
                state,_=call('/api/research/paper',dict(action='state',slug=slug,account=account))
                if state['audit']['fills']==expected:return state
                time.sleep(.15)
            raise AssertionError('Expected automated fill count not reached')
        try:
            login,headers=call('/api/operator/login',dict(password='temporary-auto-drill-password'))
            cookie=headers['Set-Cookie'].split(';')[0];csrf=login['token']
            assert '; Secure' in headers['Set-Cookie'] and 'Strict-Transport-Security' in headers
            with patch('backend.market.PolymarketReader.get',side_effect=upstream):
                call('/api/live',dict(slug=slug));deadline=time.monotonic()+3
                while time.monotonic()<deadline:
                    state,_=call('/api/research')
                    if state['status']=='OBSERVING':break
                    time.sleep(.15)
                else:raise AssertionError('No observation published')
                account,_=call('/api/research/paper',dict(action='create',slug=slug));account=account['account']
                call('/api/research/strategy',dict(action='start',slug=slug,account=account))
                wait_fills(account,1)
                try:
                    call('/api/research/paper',dict(action='order',slug=slug,account=account,order=dict(side='BUY',outcome='UP',qty=1,limit=.4)))
                except urllib.error.HTTPError as exc:
                    assert exc.code==422 and 'Pause automated' in json.loads(exc.read())['error']
                else:raise AssertionError('Manual order was allowed during automation')
                # Reprocessing the same observation through the running worker must not create a second fill.
                server.paper_strategy.tick();unchanged,_=call('/api/research/paper',dict(action='state',slug=slug,account=account));assert unchanged['audit']['fills']==1
                call('/api/live',dict(slug=slug));final=wait_fills(account,2)
                call('/api/research/stop',{});server.paper_strategy.tick()
                strategy,_=call('/api/research/strategy',dict(action='state',slug=slug,account=account));assert strategy['status']=='PAUSED'
                assert final['state']['positions']['1']['qty']==final['state']['positions']['2']['qty']
                assert before['cash']==engine.snapshot()['cash'] and before['audit']==engine.snapshot()['audit']
                return dict(test_only=True,transport='Real local HTTPS with required client certificate; disposable CA explicitly trusted by test client',
                    hostname_verification=context.check_hostname,certificate_verification_required=context.verify_mode==ssl.CERT_REQUIRED,
                    secure_cookie=True,hsts=True,provider='Mocked Gamma/CLOB responses; not sustained public-exchange connectivity',
                    background_strategy=True,manual_orders_blocked_while_armed=True,observer_stop_pauses_strategy=True,repeated_observation_no_extra_fill=True,paper_account=final,
                    synthetic_main_cash_unchanged=True,synthetic_main_journal_unchanged=True,real_orders_sent=0,ci_run=False)
        finally:
            server.paper_strategy.stop.set();strategy_thread.join();server.shutdown();server.server_close();thread.join();engine.close()


if __name__=='__main__':print(json.dumps(drill(),indent=2))
