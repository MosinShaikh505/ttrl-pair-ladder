"""Save owner-provided Spot Testnet HMAC credentials privately; never generate or activate a key."""
import argparse,getpass,json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.access import ROOT
from backend.binance_testnet import TestnetCredentials,TestnetError,ENVIRONMENT

def save_credentials(path,key,secret):
    path=Path(path).absolute()
    if path.resolve().is_relative_to(ROOT):raise TestnetError('Save credentials outside repository')
    TestnetCredentials(key,secret)
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600)
    with os.fdopen(fd,'w') as f:
        json.dump(dict(environment=ENVIRONMENT,key_type='HMAC_SHA256',api_key=key,api_secret=secret),f);f.write('\n');f.flush();os.fsync(f.fileno())

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',required=True);args=parser.parse_args()
    key=getpass.getpass('Spot TESTNET API key (hidden): ');secret=getpass.getpass('Spot TESTNET API secret (hidden): ')
    try:save_credentials(args.out,key,secret)
    except (TestnetError,OSError):raise SystemExit('Credential save failed; check private destination and existing-file status') from None
    print('Spot Testnet credential file saved. No network request, key creation or trading activation performed.')
if __name__=='__main__':main()
