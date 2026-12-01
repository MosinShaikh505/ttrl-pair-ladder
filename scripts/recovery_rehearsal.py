"""Rehearse a signed encrypted backup in a temporary directory; never replace a database."""
import argparse,getpass,json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.recovery_rehearsal import rehearse

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--backup',required=True);p.add_argument('--checkpoint',required=True);p.add_argument('--owner-public-key',required=True);p.add_argument('--expected-checkpoint-sha256',required=True);p.add_argument('--report',required=True)
    a=p.parse_args();out=Path(a.report)
    if os.path.lexists(out):raise SystemExit('Refusing to overwrite existing report')
    password=getpass.getpass('Backup passphrase: ')
    try:
        report=rehearse(a.backup,password,a.checkpoint,a.owner_public_key,a.expected_checkpoint_sha256)
        fd=os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as f:json.dump(report,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    except (ValueError,OSError) as exc:raise SystemExit(str(exc))
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
