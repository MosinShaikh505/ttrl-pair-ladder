"""Run on the founder's controlled machine. Signing private key never belongs on clients/server."""
import argparse,base64,getpass,json,os,secrets,sys,time,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.access import AUDIENCE,DOMAIN,b64,canonical,key_hash,strategy_digest

def write_new(path,data):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(data)
def update_policy(path,c):
    p=Path(path);temporary=p.with_name(p.name+'.'+secrets.token_hex(5)+'.tmp')
    write_new(temporary,json.dumps(c,indent=2).encode());os.replace(temporary,p)
def main():
    a=argparse.ArgumentParser(description=__doc__);s=a.add_subparsers(dest='action',required=True)
    init=s.add_parser('init');init.add_argument('--private-key',required=True);init.add_argument('--trust',required=True);init.add_argument('--issuer',default='TTRL-Founder')
    enroll=s.add_parser('enroll');enroll.add_argument('--trust',required=True);enroll.add_argument('--account',required=True);enroll.add_argument('--device',required=True);enroll.add_argument('--client-out',required=True)
    grant=s.add_parser('grant');grant.add_argument('--trust',required=True);grant.add_argument('--private-key',required=True);grant.add_argument('--account',required=True);grant.add_argument('--device',required=True);grant.add_argument('--market',action='append',default=[]);grant.add_argument('--symbol',action='append',default=[]);grant.add_argument('--universe',action='store_true');grant.add_argument('--rotate',action='store_true',help='Approve finite read-only observation rotation across exact markets');grant.add_argument('--evaluate',action='store_true',help='Approve historical rule evaluation for exact candle symbols');grant.add_argument('--strategy',action='store_true',help='Approve explicit automated virtual pair-cost decisions; never real orders');grant.add_argument('--paper',action='store_true',help='Approve separate virtual trades on observed snapshots; never real orders');grant.add_argument('--replay',action='store_true');grant.add_argument('--raw',action='store_true',help='Approve opt-in exact WebSocket frame recording/reconstruction');grant.add_argument('--stream',action='store_true');grant.add_argument('--spot',action='store_true');grant.add_argument('--binance',action='store_true');grant.add_argument('--wallet',action='append',default=[],help='Explicit chain_id:0xaddress binding; Ethereum=1 or BNB=56');grant.add_argument('--hours',type=int,default=1);grant.add_argument('--out',required=True)
    revoke=s.add_parser('revoke');revoke.add_argument('--trust',required=True);revoke.add_argument('--grant-id',required=True)
    suspend=s.add_parser('suspend');suspend.add_argument('--trust',required=True)
    args=a.parse_args()
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    if args.action=='init':
        if Path(args.private_key).exists() or Path(args.trust).exists():raise SystemExit('Refusing to overwrite existing authority files')
        password=getpass.getpass('New private-key passphrase: ')
        if len(password)<12 or password!=getpass.getpass('Repeat passphrase: '):raise SystemExit('Matching passphrase of at least 12 characters required')
        key=Ed25519PrivateKey.generate();pem=key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(password.encode()))
        config=dict(schema=1,audience=AUDIENCE,issuer=args.issuer,epoch=1,disabled=False,public_key=b64(key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)),clients=[],revoked_grants=[])
        write_new(args.private_key,pem);write_new(args.trust,json.dumps(config,indent=2).encode());print('Authority created. Keep encrypted private key on founder-controlled offline storage.');return
    config=json.loads(Path(args.trust).read_text())
    if args.action=='enroll':
        if any(c['account_id']==args.account and c['device_id']==args.device for c in config['clients']):raise SystemExit('Account/device already registered')
        key=secrets.token_urlsafe(48);write_new(args.client_out,json.dumps(dict(client_key=key,account_id=args.account,device_id=args.device),indent=2).encode())
        config['clients'].append(dict(account_id=args.account,device_id=args.device,key_sha256=key_hash(key),enabled=True));update_policy(args.trust,config);print('Client registered. Transfer client credential securely; do not commit it.');return
    if args.action=='revoke':config['revoked_grants']=sorted(set(config['revoked_grants']+[args.grant_id]));update_policy(args.trust,config);print('Grant revoked. Deploy updated trust policy to the server.');return
    if args.action=='suspend':config['disabled']=True;config['epoch']+=1;update_policy(args.trust,config);print('Research suspended. Deploy updated trust policy to the server.');return
    if not 1<=args.hours<=24:raise SystemExit('Grant lifetime must be 1–24 hours')
    if not any(c['account_id']==args.account and c['device_id']==args.device and c.get('enabled') for c in config['clients']):raise SystemExit('Enroll this account/device first')
    if any(not 3<=len(m)<=160 or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in m) for m in args.market):raise SystemExit('Exact market slugs required')
    password=getpass.getpass('Private-key passphrase: ');key=serialization.load_pem_private_key(Path(args.private_key).read_bytes(),password=password.encode())
    if b64(key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw))!=config['public_key']:raise SystemExit('Signing key does not match trust policy')
    from backend.wallet import normalize_wallet
    wallets=[]
    for binding in args.wallet:
        try:
            chain,address=binding.split(':',1);wallets.append(normalize_wallet(address,int(chain)))
        except (ValueError,TypeError):raise SystemExit('Wallet must be supported-chain-id:0x-public-address')
    import re
    if len(args.symbol)>50 or any(not re.fullmatch(r'[A-Z0-9]{3,24}',x) for x in args.symbol):raise SystemExit('Approve at most 50 exact uppercase spot symbols')
    now=int(time.time());claims=dict(audience=AUDIENCE,issuer=config['issuer'],epoch=config['epoch'],jti=uuid.uuid4().hex,account_id=args.account,device_id=args.device,mode='RESEARCH_READ_ONLY',strategy_digest=strategy_digest(),issued_at=now,not_before=now,expires_at=now+args.hours*3600,markets=sorted(set(args.market)),wallets=wallets,symbols=sorted(set(args.symbol)),scopes=['polymarket.read']+(['binance.candles'] if args.symbol else [])+(['binance.universe'] if args.universe else [])+(['research.replay'] if args.replay else [])+(['research.raw'] if args.raw else [])+(['research.paper'] if args.paper else [])+(['research.strategy'] if args.strategy else [])+(['research.evaluate'] if args.evaluate else [])+(['research.rotate'] if args.rotate else [])+(['polymarket.stream'] if args.stream else [])+(['spot.read'] if args.spot else [])+(['binance.read'] if args.binance else [])+(['wallet.read'] if wallets else []))
    body=canonical(claims);permit=b64(body)+'.'+b64(key.sign(DOMAIN+body));write_new(args.out,permit.encode());print('Read-only grant issued; id='+claims['jti']+'; expires='+str(claims['expires_at']))
if __name__=='__main__':main()
