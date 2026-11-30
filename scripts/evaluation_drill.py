"""Local HTTP research evaluation proof with disposable authority and mocked candles."""
import copy,json,sys,tempfile,threading,time,urllib.request
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.engine import Engine
from backend.operator_auth import OperatorAuth,credential
from backend.server import Server
from backend.strategy_evaluation import evaluate
from scripts.reproduce_evaluation import verify_export
from tests.deployment_fixture import DeploymentFixture


def drill():
    with tempfile.TemporaryDirectory(prefix='ttrl-evaluation-') as directory:
        root=Path(directory);f=DeploymentFixture(root/'activation');a=f.authority;e=Engine(root/'paper.sqlite');before=e.snapshot()
        p=root/'operator-account.json';p.write_text(json.dumps(credential('disposable-evaluation-password')));p.chmod(0o600)
        server=Server(('127.0.0.1',0),e,policy=a.policy,deployment=f.policy,operator=OperatorAuth(p));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base='http://127.0.0.1:'+str(server.server_port);cookie='';token='';permit=a.grant(scopes=['polymarket.read','binance.candles','research.evaluate'],symbols=['SOLUSDT'])
        def call(path,body):
            req=urllib.request.Request(base+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Cookie':cookie,'X-Terminal-Token':token,'X-Client-Key':a.client_key,'X-Founder-Grant':permit})
            with urllib.request.urlopen(req,timeout=4) as response:return json.load(response),response.headers
        step=300000;start=(int(time.time()*1000)//step-120)*step
        def provider(path,params=None):
            if path.endswith('exchangeInfo'):return dict(symbols=[dict(symbol='SOLUSDT',baseAsset='SOL',quoteAsset='USDT',status='TRADING',isSpotTradingAllowed=True)])
            return [[start+i*step,100+i*.1,102+i*.1,99+i*.1,101+i*.1,1000,start+(i+1)*step-1] for i in range(120)]
        try:
            login,headers=call('/api/operator/login',dict(password='disposable-evaluation-password'));cookie=headers['Set-Cookie'].split(';')[0];token=login['token']
            with patch('backend.spot_research.get',side_effect=provider):
                result,_=call('/api/research/evaluate',dict(symbol='SOLUSDT'));repeated,_=call('/api/research/evaluate',dict(symbol='SOLUSDT'))
            listing,_=call('/api/research/evaluations',dict(action='list',symbol='SOLUSDT'))
            record=result['recording'];loaded,_=call('/api/research/evaluations',dict(action='load',symbol='SOLUSDT',id=record['id']))
            replay,_=call('/api/research/evaluations',dict(action='verify',symbol='SOLUSDT',id=record['id']))
            export=root/'export.json';export.write_text(json.dumps(loaded));offline=verify_export(export,record['report_sha256'])
            assert loaded==result and len(listing['reports'])==1 and replay['verified'] and offline['verified']
            assert result['dataset_sha256']==repeated['dataset_sha256'] and result['folds']==repeated['folds']
            assert before['cash']==e.snapshot()['cash'] and before['audit']==e.snapshot()['audit']
            return dict(test_only=True,transport='Real local HTTP login and approved evaluation route; provider data mocked',
                summary={k:result[k] for k in ['symbol','provenance','dataset','dataset_sha256','test_bars','unused_tail_bars','aggregate','folds','execution']},
                repeated_selection_and_dataset_identical=True,saved_report_id=record['id'],saved_report_sha256=record['report_sha256'],deduplicated_reports=len(listing['reports']),stored_load_identical=loaded==result,server_reproduction_verified=replay['verified'],offline_export_verified=offline['verified'],synthetic_account_unchanged=True,
                model_trained=False,public_venue_validation=False,real_orders_sent=0,ci_run=False)
        finally:server.shutdown();server.server_close();thread.join();e.close()


if __name__=='__main__':print(json.dumps(drill(),indent=2))
