"""Manual Spot Testnet account/validation checks. No real or testnet matching-engine orders."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.binance_testnet import SpotTestnetClient,load_credentials,TestnetError

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--credentials-file',required=True)
    sub=p.add_subparsers(dest='action',required=True);sub.add_parser('account')
    order=sub.add_parser('validate');order.add_argument('--symbol',required=True);order.add_argument('--side',choices=['BUY','SELL'],required=True);order.add_argument('--quantity',required=True);order.add_argument('--price',required=True)
    args=p.parse_args()
    try:
        client=SpotTestnetClient(load_credentials(args.credentials_file))
        if args.action=='account':
            data=client.balances();result=dict(environment=data['environment'],can_trade=data['can_trade'],assets_returned=len(data['balances']),execution='DISABLED')
        else:result=client.validate_limit(args.symbol,args.side,args.quantity,args.price)
    except TestnetError as exc:raise SystemExit(str(exc))
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
