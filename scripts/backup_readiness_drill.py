"""Actual local CLI readiness proof with disposable backup/owner key; no network."""
import hashlib,json,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from tests import test_audit_checkpoint as fixtures
from backend.recovery_rehearsal import rehearse
from backend.backup_readiness import assess
from backend.audit_checkpoint import signed_claims,verify_checkpoint

def drill():
    f=fixtures.CheckpointTests();f.setUp()
    try:
        pin=hashlib.sha256(f.receipt).hexdigest();before=f.e.snapshot()
        report=rehearse(f.archive,fixtures.PASSWORD,f.path,f.public,pin)
        path=f.root/'rehearsal-report.json';path.write_text(json.dumps(report));path.chmod(0o600)
        base=[sys.executable,str(Path(__file__).with_name('backup_readiness.py')),'--backup',str(f.archive),'--checkpoint',str(f.path),'--owner-public-key',str(f.public),'--expected-checkpoint-sha256',pin]
        def call(args,code):
            result=subprocess.run(args,capture_output=True,text=True,timeout=15)
            assert result.returncode==code,(result.returncode,result.stderr)
            return json.loads(result.stdout) if result.stdout else None
        ready=call(base+['--rehearsal-report',str(path)],0)
        missing=call(base,2);assert 'REHEARSAL_MISSING' in missing['reasons']
        wrong=base.copy();wrong[-1]='0'*64;call(wrong,1)
        claims=signed_claims(f.receipt,f.public);proof=verify_checkpoint(f.archive,f.path,f.public,expected_sha256=pin)
        stale=assess(claims,proof,report,time.time()+25*3600)
        assert 'BACKUP_TOO_OLD' in stale['reasons'] and 'REHEARSAL_TOO_OLD' in stale['reasons']
        assert f.e.snapshot()==before
        return dict(test_only=True,transport='Actual local CLI subprocesses; disposable signed encrypted backup',
            ready_status=ready['status'],missing_report_exit=2,wrong_latest_pin_exit=1,
            simulated_25_hour_stale_reasons=stale['reasons'],original_account_unchanged=True,
            public_feeds_contacted=False,production_owner_provisioned=False,ci_run=False)
    finally:f.tearDown()
if __name__=='__main__':print(json.dumps(drill(),indent=2))
