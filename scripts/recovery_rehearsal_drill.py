"""Disposable-key, no-network proof of the operator's isolated recovery rehearsal."""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from tests import test_audit_checkpoint as fixtures
from backend.recovery_rehearsal import rehearse

def drill():
    fixture=fixtures.CheckpointTests();fixture.setUp()
    try:
        before=fixture.e.snapshot()
        result=rehearse(fixture.archive,fixtures.PASSWORD,fixture.path,fixture.public,hashlib.sha256(fixture.receipt).hexdigest())
        assert fixture.e.snapshot()==before and fixture.e.s['running']
        return dict(test_only=True,authority='Disposable offline owner key; not production provisioning',
            rehearsal=result,original_running_account_unchanged=True,public_feeds_contacted=False,off_host_storage_configured=False,ci_run=False)
    finally:fixture.tearDown()
if __name__=='__main__':print(json.dumps(drill(),indent=2))
