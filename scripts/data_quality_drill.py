"""Real local HTTP quote-quality safety proof with mocked market books."""
import json,sys,tempfile,threading,time,urllib.request
from pathlib import Path
from datetime import datetime,timezone
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.engine import Engine
from backend.operator_auth import OperatorAuth,credential
from backend.server import Server
from tests.deployment_fixture import DeploymentFixture


def drill():
    with tempfile.TemporaryDirectory(prefix='ttrl-quality-') as directory:
        root=Path(directory);f=DeploymentFixture(root/'activation');a=f.authority;e=Engine(root/'paper.sqlite')
        p=root/'operator-account.json';p.write_text(json.dumps(credential('rotation-test-password')));p.chmod(0o600)
        server=Server(('127.0.0.1',0),e,policy=a.policy,deployment=f.policy,operator=OperatorAuth(p));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base='http://127.0.0.1:'+str(server.server_port);cookie='';token='';markets=['btc-updown-5m-first','btc-updown-5m-next'];now=time.time()
        permit=a.grant(scopes=['polymarket.read','research.paper','research.strategy'],markets=markets)
        def call(path,body=None,idempotency=None):
            headers={'Content-Type':'application/json','Cookie':cookie,'X-Terminal-Token':token,'X-Client-Key':a.client_key,'X-Founder-Grant':permit}
            if idempotency:headers['Idempotency-Key']=idempotency
            request=urllib.request.Request(base+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
            with urllib.request.urlopen(request,timeout=4) as response:return json.load(response),response.headers
        skew=[0];observation_time=[time.time()]
        def provider(base,path,params=None):
            if path=='/markets':
                slug=params['slug'];i=markets.index(slug)
                return [dict(conditionId='condition-'+slug,slug=slug,outcomes=['UP','DOWN'],clobTokenIds=[str(i*2+1),str(i*2+2)],active=True,closed=False,acceptingOrders=True,
                    startDate=datetime.fromtimestamp(now-100 if i==0 else now+60,timezone.utc).isoformat(),endDate=datetime.fromtimestamp(now+60 if i==0 else now+600,timezone.utc).isoformat())]
            if path=='/book':
                token=params['token_id'];i=0 if token in ['1','2'] else 1
                return dict(asset_id=token,market='condition-'+markets[i],timestamp=str((observation_time[0]-(skew[0] if token=='1' else 0))*1000),bids=[dict(price='.3',size='20')],asks=[dict(price='.4',size='20')])
            raise AssertionError('Unexpected provider operation')
        try:
            login,headers=call('/api/operator/login',dict(password='rotation-test-password'));cookie=headers['Set-Cookie'].split(';')[0];token=login['token']
            with patch('backend.market.PolymarketReader.get',side_effect=provider):
                call('/api/live',dict(slug=markets[0]));observation_time[0]=time.time();server.research.poll_once()
                initial,_=call('/api/research');assert initial['data_quality']['status']=='PASS', {'quality':initial['data_quality'],'error':initial.get('error')}
                account,_=call('/api/research/paper',dict(action='create',slug=markets[0]));account=account['account']
                call('/api/research/strategy',dict(action='start',slug=markets[0],account=account));server.paper_strategy.tick()
                before,_=call('/api/research/paper?slug='+markets[0]+'&account='+account)
                assert before['state']['fills']==1
                skew[0]=4;observation_time[0]=time.time();server.research.poll_once()
                blocked,_=call('/api/research');assert 'ASYNC_PAIR_SKEW' in blocked['data_quality']['reasons']
                server.paper_strategy.tick()
                strategy,_=call('/api/research/strategy?slug='+markets[0]+'&account='+account)
                after,_=call('/api/research/paper?slug='+markets[0]+'&account='+account)
                assert strategy['status']=='PAUSED' and before==after
                return dict(test_only=True,transport='Real local HTTP; disposable owner/license/operator; mocked source books',
                    initial_quality=initial['data_quality']['status'],blocked_reasons=blocked['data_quality']['reasons'],
                    pair_skew_seconds=blocked['data_quality']['pair_skew_seconds'],strategy_status=strategy['status'],
                    unresolved_virtual_inventory_preserved=before==after,virtual_fills_before_pause=before['state']['fills'],
                    real_orders_sent=0,ci_run=False)
        finally:server.shutdown();server.server_close();thread.join();e.close()


if __name__=='__main__':print(json.dumps(drill(),indent=2))
