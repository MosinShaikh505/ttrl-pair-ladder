"""Owner-signed deployment approval. Local key binding is NOT hardware attestation."""
import hashlib,os,secrets,time
from pathlib import Path
from .access import AccessDenied,AccessPolicy,b64,unb64,canonical,strict_json,ROOT
DOMAIN=b'TTRL-DEPLOYMENT-LICENSE-v1\0'
AUDIENCE='ttrl-pair-ladder-deployment'
PINNED_OWNER_FILE=ROOT/'config/owner-public-key.json'

def runtime_digest():
 h=hashlib.sha256()
 paths=[PINNED_OWNER_FILE]+sorted((ROOT/'backend').glob('*.py'))+sorted(p for p in (ROOT/'dist/client').rglob('*') if p.is_file())
 for path in paths:h.update(str(path.relative_to(ROOT)).encode()+b'\0'+path.read_bytes()+b'\0')
 return h.hexdigest()

class DeploymentLicense:
 def __init__(self,trust_file=None,license_file=None,installation_key=None,clock=time.time,owner_public_key_file=None):
  self.owner_key_path=Path(owner_public_key_file) if owner_public_key_file else PINNED_OWNER_FILE
  self.trust=AccessPolicy(trust_file);self.license_path=Path(license_file) if license_file else None;self.key_path=Path(installation_key) if installation_key else None;self.clock=clock
 @classmethod
 def from_env(cls):return cls(os.environ.get('TTRL_TRUST_FILE'),os.environ.get('TTRL_DEPLOYMENT_LICENSE'),os.environ.get('TTRL_INSTALLATION_KEY'))
 def check(self):
  try:
   from cryptography.hazmat.primitives import serialization
   from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey,Ed25519PrivateKey
   config=self.trust._config()
   if self.owner_key_path.stat().st_size>16384:raise ValueError('Invalid pinned owner key')
   pinned=strict_json(self.owner_key_path.read_text())
   if pinned.get('schema')!=1 or not isinstance(pinned.get('public_key'),str) or pinned['public_key']!=config['public_key']:raise ValueError('Trust root does not match the pinned owner release key')
   if not self.license_path or self.license_path.stat().st_size>16384 or not self.key_path or self.key_path.stat().st_size>16384:raise ValueError('Missing activation files')
   if os.name=='posix' and self.key_path.stat().st_mode&0o077:raise ValueError('Installation key permissions must be 0600 or stricter')
   compact=self.license_path.read_text().strip();body,signature=map(unb64,compact.split('.'));claims=strict_json(body)
   Ed25519PublicKey.from_public_bytes(unb64(config['public_key'])).verify(signature,DOMAIN+body)
   if canonical(claims)!=body or claims.get('audience')!=AUDIENCE or claims.get('issuer')!=config['issuer'] or claims.get('epoch')!=config['epoch'] or claims.get('mode')!='DEMO_ONLY':raise ValueError('License authority/mode mismatch')
   if type(claims.get('issued_at')) is not int or type(claims.get('expires_at')) is not int or not claims['issued_at']-30<=self.clock()<claims['expires_at'] or not 0<claims['expires_at']-claims['issued_at']<=86400:raise ValueError('License expired or invalid lifetime')
   if not isinstance(claims.get('license_id'),str) or not claims['license_id'] or claims['license_id'] in config.get('revoked_licenses',[]):raise ValueError('License revoked')
   matches=[x for x in config.get('installations',[]) if isinstance(x,dict) and x.get('enabled') is True and x.get('installation_id')==claims.get('installation_id') and x.get('public_key')==claims.get('installation_public_key')]
   if len(matches)!=1 or claims.get('runtime_digest')!=runtime_digest():raise ValueError('Installation/code mismatch')
   key=serialization.load_pem_private_key(self.key_path.read_bytes(),password=None)
   if not isinstance(key,Ed25519PrivateKey):raise ValueError('Installation key type')
   public=b64(key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw))
   if public!=claims['installation_public_key']:raise ValueError('Wrong installation key')
   challenge=DOMAIN+secrets.token_bytes(32)+body
   Ed25519PublicKey.from_public_bytes(unb64(public)).verify(key.sign(challenge),challenge)
   return dict(licensed=True,mode='DEMO_ONLY',license_id=claims['license_id'],installation_id=claims['installation_id'],expires_at=claims['expires_at'],live_execution=False)
  except Exception as exc:raise AccessDenied('OWNER LICENSE LOCKED: valid owner-signed license, registered installation key and unchanged release are required') from exc
 def public(self):
  try:return self.check()
  except AccessDenied:return dict(licensed=False,mode='LOCKED',live_execution=False)
