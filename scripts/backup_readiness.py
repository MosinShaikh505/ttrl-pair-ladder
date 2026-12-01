"""Inspect exact signed backup freshness and optional local rehearsal evidence; no decryption or writes."""
import argparse,json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.access import strict_json
from backend.audit_checkpoint import read_receipt,signed_claims,verify_checkpoint_bytes
from backend.recovery import read_archive
from backend.backup_readiness import assess

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('backup','checkpoint','owner-public-key','expected-checkpoint-sha256'):p.add_argument('--'+name,required=True)
    p.add_argument('--rehearsal-report');p.add_argument('--max-backup-hours',type=int,default=24);p.add_argument('--max-rehearsal-hours',type=int,default=24)
    a=p.parse_args()
    try:
        archive=read_archive(a.backup);receipt=read_receipt(a.checkpoint)
        proof=verify_checkpoint_bytes(archive,receipt,a.owner_public_key,expected_sha256=a.expected_checkpoint_sha256)
        claims=signed_claims(receipt,a.owner_public_key)
        report=None
        if a.rehearsal_report:
            with open(a.rehearsal_report,'rb') as source:raw=source.read(65537)
            if len(raw)>65536:raise ValueError('Rehearsal report exceeds bounds')
            report=strict_json(raw)
        result=assess(claims,proof,report,time.time(),a.max_backup_hours,a.max_rehearsal_hours)
    except (ValueError,OSError,KeyError,TypeError) as exc:raise SystemExit(str(exc))
    print(json.dumps(result,indent=2));return 0 if result['status']=='LOCAL_CHECKS_PASS' else 2
if __name__=='__main__':raise SystemExit(main())
