import json,os,time
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from tests.authority_fixture import AuthorityFixture
from backend.access import b64,canonical
from backend.deployment import DeploymentLicense,AUDIENCE,DOMAIN,runtime_digest
class DeploymentFixture:
 def __init__(self,directory):
  Path(directory).mkdir(parents=True,exist_ok=True)
  self.authority=AuthorityFixture(directory);self.key=Ed25519PrivateKey.generate();self.path=Path(directory)/'host-key.pem';self.path.write_bytes(self.key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));os.chmod(self.path,0o600)
  self.public=b64(self.key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw));self.authority.config['installations']=[dict(installation_id='test-installation',public_key=self.public,enabled=True)];self.authority.save();self.license_path=Path(directory)/'test.license';self.issue();self.pin_path=Path(directory)/'owner-root.json';self.pin_path.write_text(json.dumps(dict(schema=1,public_key=self.authority.config['public_key'])));self.policy=DeploymentLicense(self.authority.path,self.license_path,self.path,owner_public_key_file=self.pin_path)
 def issue(self,**changes):
  now=int(time.time());self.claims=dict(audience=AUDIENCE,issuer='test-founder',epoch=1,license_id='test-license-1',installation_id='test-installation',installation_public_key=self.public,issued_at=now,expires_at=now+3600,mode='DEMO_ONLY',runtime_digest=runtime_digest());self.claims.update(changes);raw=canonical(self.claims);self.license_path.write_text(b64(raw)+'.'+b64(self.authority.key.sign(DOMAIN+raw)))
