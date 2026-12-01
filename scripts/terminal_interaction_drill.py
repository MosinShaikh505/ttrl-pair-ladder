"""Actual local HTTP UI-action backend checks. No browser screenshots or video are produced."""
import hashlib,json,sys,tempfile,threading,time,urllib.error,urllib.request,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.engine import Engine
from backend.server import Server
from backend.operator_auth import OperatorAuth,credential
from tests.deployment_fixture import DeploymentFixture

def drill():
    with tempfile.TemporaryDirectory(prefix='ttrl-terminal-drill-') as directory:
        root=Path(directory);activation=DeploymentFixture(root/'activation');account=root/'operator-account.json'
        password='disposable-interaction-password';account.write_text(json.dumps(credential(password)));account.chmod(0o600)
        engine=Engine(root/'paper.sqlite');server=Server(('127.0.0.1',0),engine,deployment=activation.policy,operator=OperatorAuth(account))
        http=threading.Thread(target=server.serve_forever,daemon=True);worker=threading.Thread(target=engine.worker,daemon=True);http.start();worker.start()
        base='http://127.0.0.1:'+str(server.server_port);cookie='';token='';prefix='interaction-'+uuid.uuid4().hex;checks=[]
        def call(path,body=None,key=None):
            headers={'Content-Type':'application/json'}
            if cookie:headers['Cookie']=cookie
            if token:headers['X-Terminal-Token']=token
            if key:headers['Idempotency-Key']=key
            req=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
            try:
                with urllib.request.urlopen(req,timeout=5) as response:return response.status,response.read(),response.headers
            except urllib.error.HTTPError as exc:return exc.code,exc.read(),exc.headers
        def command(name,body):
            status,raw,_=call('/api/command',body,prefix+'-'+name)
            if status!=200:raise ValueError('Expected successful local command: '+name)
            return json.loads(raw)
        def state():
            status,raw,_=call('/api/state');assert status==200;return json.loads(raw)
        try:
            status,_,_=call('/api/state');assert status==401;checks.append('unauthenticated_state_denied')
            status,raw,headers=call('/api/operator/login',dict(password=password));assert status==200
            cookie=headers['Set-Cookie'].split(';')[0];token=json.loads(raw)['token'];checks.append('operator_login')
            before=state();command('risk',dict(action='config',values=dict(max_order=20,max_exposure=200,loss_limit=50,order_size=5)));checks.append('risk_limits_updated')
            order=dict(action='order',asset='BTC',side='UP',qty=5,limit=.99)
            first=command('order',order);one=state();again=command('order',order);two=state()
            assert first==again and one['cash']==two['cash'] and one['audit']==two['audit']
            assert len(one['fills'])==len(before['fills'])+1;checks.extend(['virtual_order_filled','repeated_command_did_not_duplicate'])
            status,_,_=call('/api/command',dict(action='order',asset='BTC',side='UP',qty=10000,limit=.99),prefix+'-oversized')
            assert status==422 and state()['cash']==two['cash'];checks.append('oversized_order_rejected')
            start=state()['tick'];command('run',dict(action='run'));deadline=time.monotonic()+8
            while time.monotonic()<deadline:
                current=state()
                if current['tick']>=start+3:break
                time.sleep(.3)
            assert current['tick']>=start+3
            command('pause',dict(action='pause'));paused=state();assert not paused['running'];checks.extend(['autonomous_synthetic_clock_advanced','strategy_paused'])
            command('kill',dict(action='kill'));killed=state();assert killed['killed'] and not killed['running'];checks.append('kill_switch_active')
            status,_,_=call('/api/command',order,prefix+'-after-kill');assert status==422;checks.append('new_buy_after_kill_rejected')
            status,csv,_=call('/api/export');assert status==200 and len(csv)>100;checks.append('journal_csv_export')
            return dict(test_only=True,transport='Actual local HTTP server with disposable owner/license/operator authority',checks=checks,
                manual_virtual_fills=1,synthetic_ticks_advanced=current['tick']-start,autonomous_fills_delta=len(current['fills'])-len(two['fills']),
                journal_valid=killed['audit']['valid'],cash_after=str(killed['cash']),export_bytes=len(csv),export_sha256=hashlib.sha256(csv).hexdigest(),
                rendered_browser_test=False,screenshots_created=0,video_created=False,
                provider_data='Synthetic fixtures; not Binance live execution',real_money_orders_sent=0,ci_run=False)
        finally:
            engine.stop.set();server.shutdown();server.server_close();http.join();worker.join();engine.close()
if __name__=='__main__':print(json.dumps(drill(),indent=2))
