"""Local HTTP integration proof: mocked approved feed -> independent virtual account."""
import json
import sys
import tempfile
import threading
import time
import urllib.request
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.engine import Engine
from backend.operator_auth import OperatorAuth,credential
from backend.server import Server
from tests.deployment_fixture import DeploymentFixture


def drill():
    with tempfile.TemporaryDirectory(prefix='ttrl-observed-drill-') as root:
        activation=Path(root)/'activation';f=DeploymentFixture(activation);auth=f.authority
        operator_file=Path(root)/'operator-account.json';operator_file.write_text(json.dumps(credential('local-drill-password-only')));operator_file.chmod(0o600)
        engine=Engine(Path(root)/'paper.sqlite');before=engine.snapshot()
        server=Server(('127.0.0.1',0),engine,policy=auth.policy,deployment=f.policy,operator=OperatorAuth(operator_file))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(server.server_port)
        cookie='';csrf='';slug='btc-updown-5m-test'
        permit=auth.grant(scopes=['polymarket.read','research.paper'])
        def call(path,body=None,idempotency=None):
            headers={'Content-Type':'application/json','Cookie':cookie,'X-Terminal-Token':csrf,'X-Client-Key':auth.client_key,'X-Founder-Grant':permit}
            if idempotency:headers['Idempotency-Key']=idempotency
            request=urllib.request.Request(base+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
            with urllib.request.urlopen(request,timeout=4) as response:return json.load(response),response.headers
        def upstream(base,path,params=None):
            if path=='/markets':return [dict(conditionId='drill-condition',slug=slug,outcomes=['UP','DOWN'],clobTokenIds=['1','2'],active=True,closed=False,acceptingOrders=True,endDate=datetime.fromtimestamp(time.time()+300,timezone.utc).isoformat())]
            if path=='/book':return dict(asset_id=params['token_id'],market='drill-condition',timestamp=str(time.time()*1000),bids=[dict(price='.4',size='20')],asks=[dict(price='.6',size='20')])
            raise AssertionError('Unexpected provider operation')
        try:
            login,headers=call('/api/operator/login',dict(password='local-drill-password-only'))
            cookie=headers['Set-Cookie'].split(';')[0];csrf=login['token']
            with patch('backend.market.PolymarketReader.get',side_effect=upstream):
                call('/api/live',dict(slug=slug));deadline=time.monotonic()+3
                while time.monotonic()<deadline:
                    state,_=call('/api/research')
                    if state['status']=='OBSERVING':break
                    time.sleep(.01)
                else:raise AssertionError('Observed snapshot not published')
                account,_=call('/api/research/paper',dict(action='create',slug=slug));account=account['account']
                order=dict(action='order',slug=slug,account=account,order=dict(side='BUY',outcome='UP',qty=5,limit=.61))
                first,_=call('/api/research/paper',order,'drill-observed-buy-1');repeated,_=call('/api/research/paper',order,'drill-observed-buy-1')
                sell,_=call('/api/research/paper',dict(action='order',slug=slug,account=account,order=dict(side='SELL',outcome='UP',qty=2,limit=.39)),'drill-observed-sell-1')
                result,_=call('/api/research/paper',dict(action='state',slug=slug,account=account))
                assert first==repeated and result['audit']['fills']==2 and result['audit']['valid']
                assert before['cash']==engine.snapshot()['cash'] and before['audit']==engine.snapshot()['audit']
                return dict(test_only=True,feed='Mocked provider responses through the real research observer; no public exchange connectivity',
                    transport='Real local HTTP login, scoped research and virtual-order endpoints',idempotent_repeat_identical=first==repeated,
                    paper_result=result,synthetic_main_cash_unchanged=before['cash']==engine.snapshot()['cash'],
                    synthetic_main_journal_unchanged=before['audit']==engine.snapshot()['audit'],live_orders_sent=0,ci_run=False)
        finally:
            server.shutdown();server.server_close();thread.join();engine.close()


if __name__=='__main__':print(json.dumps(drill(),indent=2))
