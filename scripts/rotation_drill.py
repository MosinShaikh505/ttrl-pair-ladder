"""Real local HTTP approved-queue proof with mocked source and simulated rollover clock."""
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
    with tempfile.TemporaryDirectory(prefix='ttrl-rotation-') as directory:
        root=Path(directory);f=DeploymentFixture(root/'activation');a=f.authority;e=Engine(root/'paper.sqlite')
        p=root/'operator-account.json';p.write_text(json.dumps(credential('rotation-test-password')));p.chmod(0o600)
        server=Server(('127.0.0.1',0),e,policy=a.policy,deployment=f.policy,operator=OperatorAuth(p));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base='http://127.0.0.1:'+str(server.server_port);cookie='';token='';markets=['btc-updown-5m-first','btc-updown-5m-next'];now=time.time();clock=[now]
        server.rotation.clock=lambda:clock[0]
        permit=a.grant(scopes=['polymarket.read','research.rotate','research.paper'],markets=markets)
        def call(path,body=None,idempotency=None):
            headers={'Content-Type':'application/json','Cookie':cookie,'X-Terminal-Token':token,'X-Client-Key':a.client_key,'X-Founder-Grant':permit}
            if idempotency:headers['Idempotency-Key']=idempotency
            request=urllib.request.Request(base+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
            with urllib.request.urlopen(request,timeout=4) as response:return json.load(response),response.headers
        def provider(base,path,params=None):
            if path=='/markets':
                slug=params['slug'];i=markets.index(slug)
                return [dict(conditionId='condition-'+slug,slug=slug,outcomes=['UP','DOWN'],clobTokenIds=[str(i*2+1),str(i*2+2)],active=True,closed=False,acceptingOrders=True,
                    startDate=datetime.fromtimestamp(now-100 if i==0 else now+60,timezone.utc).isoformat(),endDate=datetime.fromtimestamp(now+60 if i==0 else now+600,timezone.utc).isoformat())]
            if path=='/book':
                token=params['token_id'];i=0 if token in ['1','2'] else 1
                return dict(asset_id=token,market='condition-'+markets[i],timestamp=str(time.time()*1000),bids=[dict(price='.4',size='20')],asks=[dict(price='.6',size='20')])
            raise AssertionError('Unexpected provider operation')
        try:
            login,headers=call('/api/operator/login',dict(password='rotation-test-password'));cookie=headers['Set-Cookie'].split(';')[0];token=login['token']
            with patch('backend.market.PolymarketReader.get',side_effect=provider):
                call('/api/research/rotation',dict(action='start',markets=markets));server.rotation.tick();server.research.poll_once()
                account,_=call('/api/research/paper',dict(action='create',slug=markets[0]));account=account['account']
                call('/api/research/paper',dict(action='order',slug=markets[0],account=account,order=dict(side='BUY',outcome='UP',qty=5,limit=.61)),'rotation-drill-order-1')
                before,_=call('/api/research/paper',dict(action='state',slug=markets[0],account=account))
                account_count=e.db.execute('SELECT COUNT(*) FROM observed_paper_accounts').fetchone()[0];main=e.snapshot();clock[0]=now+61;server.rotation.tick();server.research.poll_once()
                rotation,_=call('/api/research/rotation');after,_=call('/api/research/paper?slug='+markets[0]+'&account='+account)
                assert rotation['current']==markets[1] and before==after and server.paper_strategy.status=='PAUSED'
                assert len(after['state']['positions'])==1 and main['cash']==e.snapshot()['cash'] and main['audit']==e.snapshot()['audit']
                clock[0]=now+601;server.rotation.tick();finished,_=call('/api/research/rotation');assert finished['status']=='FINISHED' and e.db.execute('SELECT COUNT(*) FROM observed_paper_accounts').fetchone()[0]==account_count
                return dict(test_only=True,transport='Real local HTTP; public source mocked; market-end clock simulated',
                    selected_next_market=rotation['current'],completed_first_market=markets[0] in rotation['completed'],
                    unresolved_virtual_account_preserved=before==after,unresolved_positions=len(after['state']['positions']),
                    strategy_auto_armed=False,queue_exhausted=finished['status']=='FINISHED',
                    virtual_accounts_total=e.db.execute('SELECT COUNT(*) FROM observed_paper_accounts').fetchone()[0],accounts_created_by_rotation=e.db.execute('SELECT COUNT(*) FROM observed_paper_accounts').fetchone()[0]-account_count,
                    synthetic_account_unchanged=True,real_orders_sent=0,ci_run=False)
        finally:server.shutdown();server.server_close();thread.join();e.close()


if __name__=='__main__':print(json.dumps(drill(),indent=2))
