"""Offline owner signing and public verification of exact encrypted backup artifacts."""
import argparse
import getpass
import hashlib
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.audit_checkpoint import sign_checkpoint,verify_checkpoint,read_receipt
from scripts.founder_authority import write_new


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    sign=sub.add_parser('sign');sign.add_argument('--archive',required=True);sign.add_argument('--private-key',required=True);sign.add_argument('--owner-public-key');sign.add_argument('--previous');sign.add_argument('--out',required=True)
    verify=sub.add_parser('verify');verify.add_argument('--archive',required=True);verify.add_argument('--checkpoint',required=True);verify.add_argument('--owner-public-key');verify.add_argument('--previous');verify.add_argument('--minimum-sequence',type=int,default=1);verify.add_argument('--expected-checkpoint-sha256');verify.add_argument('--expected-stream-id')
    args=parser.parse_args()
    try:
        if args.action=='sign':
            receipt=sign_checkpoint(args.archive,getpass.getpass('Encrypted backup passphrase: '),args.private_key,
                getpass.getpass('Encrypted owner-key passphrase: '),args.owner_public_key,read_receipt(args.previous) if args.previous else None)
            write_new(args.out,receipt)
            result=dict(path=str(Path(args.out).absolute()),checkpoint_sha256=hashlib.sha256(receipt).hexdigest(),
                        next_step='Keep receipt/latest digest in owner-controlled storage separate from the application host')
        else:result=verify_checkpoint(args.archive,args.checkpoint,args.owner_public_key,args.minimum_sequence,args.expected_checkpoint_sha256,args.previous,args.expected_stream_id)
    except (ValueError,OSError,TypeError) as exc:raise SystemExit(str(exc))
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
