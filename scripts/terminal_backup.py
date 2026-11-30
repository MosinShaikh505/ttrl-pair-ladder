"""Local-only encrypted backup, verification and restore to a NEW database path."""
import argparse,getpass,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.recovery import create_backup,verify_backup,restore_backup

def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    backup=sub.add_parser('backup');backup.add_argument('--db',required=True);backup.add_argument('--out',required=True)
    verify=sub.add_parser('verify');verify.add_argument('--backup',required=True)
    restore=sub.add_parser('restore');restore.add_argument('--backup',required=True);restore.add_argument('--out',required=True);restore.add_argument('--checkpoint');restore.add_argument('--owner-public-key');restore.add_argument('--minimum-sequence',type=int,default=1);restore.add_argument('--expected-checkpoint-sha256');restore.add_argument('--expected-stream-id')
    args=parser.parse_args();password=getpass.getpass('Backup passphrase (16+ characters): ')
    if args.action=='backup' and password!=getpass.getpass('Repeat backup passphrase: '):raise SystemExit('Passphrases do not match')
    try:
        if args.action=='backup':result=create_backup(args.db,args.out,password)
        elif args.action=='verify':result=verify_backup(args.backup,password)
        else:result=restore_backup(args.backup,args.out,password,args.checkpoint,args.owner_public_key,args.minimum_sequence,args.expected_checkpoint_sha256,args.expected_stream_id)
    except (ValueError,OSError,TimeoutError) as exc:raise SystemExit(str(exc))
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
