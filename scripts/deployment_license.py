"""Offline owner licensing; never place the founder private key on an app server."""
import argparse,getpass,json,os,secrets,sys,time,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.access import b64,unb64,canonical,strict_json
from backend.deployment import DOMAIN,AUDIENCE,runtime_digest,PINNED_OWNER_FILE
from scripts.founder_authority import write_new,update_policy

def main():
 from cryptography.hazmat.primitives import serialization
 from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
 parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
 identity=sub.add_parser('identity');identity.add_argument('--installation-id',required=True);identity.add_argument('--key-out',required=True);identity.add_argument('--request-out',required=True)
 enroll=sub.add_parser('enroll');enroll.add_argument('--trust',required=True);enroll.add_argument('--request',required=True)
 issue=sub.add_parser('issue');issue.add_argument('--trust',required=True);issue.add_argument('--private-key',required=True);issue.add_argument('--installation-id',required=True);issue.add_argument('--hours',type=int,default=8);issue.add_argument('--out',required=True)
 revoke=sub.add_parser('revoke');revoke.add_argument('--trust',required=True);revoke.add_argument('--license-id',required=True)
 pin=sub.add_parser('pin-owner');pin.add_argument('--trust',required=True)
 args=parser.parse_args()
 if args.action=='identity':
  if not 3<=len(args.installation_id)<=80 or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in args.installation_id):raise SystemExit('Use an installation label of 3–80 letters/digits/hyphens/underscores')
  if Path(args.key_out).exists() or Path(args.request_out).exists():raise SystemExit('Refusing to overwrite identity files')
  key=Ed25519PrivateKey.generate();request=dict(installation_id=args.installation_id,public_key=b64(key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)),nonce=secrets.token_hex(16));request['proof']=b64(key.sign(DOMAIN+canonical(request)))
  write_new(args.key_out,key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));write_new(args.request_out,json.dumps(request,indent=2).encode());print('Installation key created. Transfer only the public request to the owner.');return
 config=strict_json(Path(args.trust).read_text())
 if args.action=='pin-owner':
  existing=strict_json(PINNED_OWNER_FILE.read_text())
  if existing.get('public_key') not in (None,config['public_key']):raise SystemExit('Owner already pinned; key rotation requires an explicitly reviewed new release')
  Ed25519PublicKey.from_public_bytes(unb64(config['public_key']))
  PINNED_OWNER_FILE.write_text(json.dumps(dict(schema=1,owner='TTRL / Mosin Liyakat Shaikh',public_key=config['public_key'],state='PINNED_PUBLIC_KEY'),indent=2)+'\n');print('Public owner root pinned for this release. Build first, then issue the deployment license.');return
 if args.action=='enroll':
  request=strict_json(Path(args.request).read_text());proof=unb64(request.pop('proof'));Ed25519PublicKey.from_public_bytes(unb64(request['public_key'])).verify(proof,DOMAIN+canonical(request))
  if any(x['installation_id']==request['installation_id'] for x in config.get('installations',[])):raise SystemExit('Installation already enrolled')
  config.setdefault('installations',[]).append(dict(installation_id=request['installation_id'],public_key=request['public_key'],enabled=True));update_policy(args.trust,config);print('Public installation identity enrolled; no runtime license issued.');return
 if args.action=='revoke':
  config['revoked_licenses']=sorted(set(config.get('revoked_licenses',[])+[args.license_id]));update_policy(args.trust,config);print('License revoked in this trust file. Distribute updated policy to the protected server.');return
 if strict_json(PINNED_OWNER_FILE.read_text()).get('public_key')!=config['public_key']:raise SystemExit('Pin the real owner public key before issuing a release license')
 if not 1<=args.hours<=24:raise SystemExit('License lifetime must be 1–24 hours')
 installations=[x for x in config.get('installations',[]) if x['installation_id']==args.installation_id and x.get('enabled') is True]
 if len(installations)!=1:raise SystemExit('Enroll the installation first')
 key=serialization.load_pem_private_key(Path(args.private_key).read_bytes(),password=getpass.getpass('Offline founder-key passphrase: ').encode())
 if b64(key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw))!=config['public_key']:raise SystemExit('Founder key mismatch')
 now=int(time.time());claims=dict(audience=AUDIENCE,issuer=config['issuer'],epoch=config['epoch'],license_id=uuid.uuid4().hex,installation_id=args.installation_id,installation_public_key=installations[0]['public_key'],issued_at=now,expires_at=now+args.hours*3600,mode='DEMO_ONLY',runtime_digest=runtime_digest())
 body=canonical(claims);write_new(args.out,(b64(body)+'.'+b64(key.sign(DOMAIN+body))).encode());print('Owner license issued: '+claims['license_id']+'; execution remains DEMO_ONLY')
if __name__=='__main__':main()
