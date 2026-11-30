import json,secrets,time
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from backend.access import AccessPolicy,AUDIENCE,DOMAIN,b64,canonical,key_hash,strategy_digest
class AuthorityFixture:
 def __init__(self,directory):
  self.key=Ed25519PrivateKey.generate();self.client_key=secrets.token_urlsafe(48);self.path=Path(directory)/'trust.json'
  self.config=dict(schema=1,audience=AUDIENCE,issuer='test-founder',epoch=1,disabled=False,public_key=b64(self.key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)),clients=[dict(account_id='owner',device_id='desktop-1',key_sha256=key_hash(self.client_key),enabled=True)],revoked_grants=[])
  self.save();self.policy=AccessPolicy(self.path)
 def save(self):self.path.write_text(json.dumps(self.config))
 def grant(self,**changes):
  now=int(time.time());self.claims=dict(audience=AUDIENCE,issuer='test-founder',epoch=1,jti='test-grant-1',account_id='owner',device_id='desktop-1',mode='RESEARCH_READ_ONLY',strategy_digest=strategy_digest(),issued_at=now,not_before=now-1,expires_at=now+3600,markets=['btc-updown-5m-test'],scopes=['polymarket.read','spot.read'])
  self.claims.update(changes);body=canonical(self.claims);return b64(body)+'.'+b64(self.key.sign(DOMAIN+body))
