"""Local agent virtual-fill/journal/recovery proof using real grant verification and mocked source books."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from tests import test_agentic_paper_bridge as fixtures

def drill():
    f=fixtures.PaperBridgeTests();f.setUp()
    try:
        synthetic=f.e.snapshot();first=f.step();again=f.step()
        assert first['paper_result']==again['paper_result'] and again['recovered']
        f.now+=20
        recovered=f.bridge.recover(f.a.client_key,f.permit,fixtures.fixtures.SLUG,f.account,first['decision']['decision_id'],lambda:None)
        assert recovered['historical_only'] and recovered['no_trade_attempted']
        assert f.state()['state']['fills']==1 and f.store.verify()['records']==1 and synthetic['cash']==f.e.snapshot()['cash']
        return dict(test_only=True,source='Mocked binary books; actual local observed-paper database and founder grant verification',
            selected_outcome=first['decision']['outcome'],requested_virtual_shares=first['decision']['qty'],virtual_fills=1,
            durable_decisions=1,repeat_recovered_without_duplicate=True,expired_quote_historical_recovery=True,
            synthetic_account_unchanged=True,binance_order_sent=False,real_money_orders_sent=0,ci_run=False,
            lifecycle='Explicit entry and read-only recovery only; automatic hedge/exit not integrated')
    finally:f.tearDown()
if __name__=='__main__':print(json.dumps(drill(),indent=2))
