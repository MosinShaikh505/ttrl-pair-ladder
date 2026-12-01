"""Founder-signed research grants. Public verifier only; no signing secret in server."""
from __future__ import annotations
import base64,hashlib,hmac,json,os,time
from pathlib import Path

AUDIENCE='ttrl-pair-ladder'
DOMAIN=b'TTRL-RESEARCH-GRANT-v1\x00'
ROOT=Path(__file__).resolve().parent.parent
class AccessDenied(PermissionError):pass

def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def b64(data):return base64.urlsafe_b64encode(data).decode().rstrip('=')
def unb64(value):
    if not isinstance(value,str) or not value or any(c not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_' for c in value):raise AccessDenied('Invalid grant encoding')
    try:return base64.b64decode(value+'='*(-len(value)%4),altchars=b'-_',validate=True)
    except Exception:raise AccessDenied('Invalid grant encoding')
def strict_json(raw):
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError('Duplicate JSON key')
            out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('Non-finite JSON')))
def strategy_digest():
    h=hashlib.sha256()
    for name in ['binance_testnet.py','agentic_planner.py','agentic_coordinator.py','agentic_paper_bridge.py','data_quality.py','market_rotation.py','evaluation_store.py','strategy_evaluation.py','transport.py','paper_strategy.py','live_paper.py','raw_archive.py','ledger.py','operator_auth.py','access.py','concurrency.py','engine.py','exchanges.py','market.py','performance.py','research.py','replay.py','recovery.py','server.py','streaming.py','wallet.py','health.py','strategy_lab.py','spot_research.py','deployment.py','firewall.py']:
        path=ROOT/'backend'/name
        h.update(name.encode()+b'\x00'+path.read_bytes()+b'\x00')
    return h.hexdigest()
def key_hash(key):return hashlib.sha256(key.encode()).hexdigest()

class AccessPolicy:
    def __init__(self,trust_file=None,clock=time.time):
        self.path=Path(trust_file) if trust_file else None;self.clock=clock
    @classmethod
    def from_env(cls):return cls(os.environ.get('TTRL_TRUST_FILE'))
    def _config(self):
        try:
            if not self.path or self.path.stat().st_size>131072:raise ValueError('No trust configuration')
            config=strict_json(self.path.read_text())
            if config.get('schema')!=1 or config.get('audience')!=AUDIENCE or config.get('disabled',True):raise ValueError('Research disabled')
            if type(config.get('epoch')) is not int or config['epoch']<1:raise ValueError('Invalid epoch')
            if not isinstance(config.get('issuer'),str) or not config['issuer']:raise ValueError('Missing issuer')
            if not isinstance(config.get('clients'),list) or not isinstance(config.get('revoked_grants'),list):raise ValueError('Invalid policy')
            return config
        except Exception:raise AccessDenied('Research locked: founder trust configuration unavailable or disabled')
    def public(self):
        try:self._config();configured=True
        except AccessDenied:configured=False
        return dict(default_mode='DEMO',research_configured=configured,live_execution=False,
            implemented_modes=['DEMO','RESEARCH_READ_ONLY'],strategy_digest=strategy_digest(),
            approval='Ed25519 founder grant + registered client credential',
            device_binding='Registered device label and bearer credential; hardware attestation not implemented')
    def authorize(self,client_key,permit,scope,market=None,wallet_address=None,chain_id=None,symbol=None):
        config=self._config()
        if not isinstance(client_key,str) or not 32<=len(client_key)<=256:raise AccessDenied('Registered client credential required')
        matches=[c for c in config['clients'] if isinstance(c,dict) and c.get('enabled') is True and isinstance(c.get('key_sha256'),str) and hmac.compare_digest(c['key_sha256'],key_hash(client_key))]
        if len(matches)!=1:raise AccessDenied('Client disabled or unknown')
        client=matches[0]
        if not isinstance(permit,str) or len(permit)>16000 or permit.count('.')!=1:raise AccessDenied('Founder-signed grant required')
        body,signature=map(unb64,permit.split('.'))
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            key=unb64(config['public_key']);Ed25519PublicKey.from_public_bytes(key).verify(signature,DOMAIN+body)
            claims=strict_json(body)
            if canonical(claims)!=body:raise ValueError('Noncanonical payload')
        except Exception:raise AccessDenied('Founder signature verification failed')
        if not isinstance(claims,dict):raise AccessDenied('Invalid grant')
        if claims.get('audience')!=AUDIENCE or claims.get('issuer')!=config['issuer'] or claims.get('epoch')!=config['epoch']:raise AccessDenied('Grant authority or epoch mismatch')
        if claims.get('mode')!='RESEARCH_READ_ONLY':raise AccessDenied('Live mode is not implemented and cannot be unlocked')
        if claims.get('account_id')!=client.get('account_id') or claims.get('device_id')!=client.get('device_id'):raise AccessDenied('Grant account/device mismatch')
        if claims.get('strategy_digest')!=strategy_digest():raise AccessDenied('Code changed: renewed founder approval required')
        if not isinstance(claims.get('jti'),str) or not claims['jti'] or claims['jti'] in config['revoked_grants']:raise AccessDenied('Grant revoked or invalid')
        for k in ['issued_at','not_before','expires_at']:
            if type(claims.get(k)) is not int:raise AccessDenied('Invalid grant time')
        now=self.clock()
        if claims['issued_at']>now+30 or claims['not_before']>now or claims['expires_at']<=now or not 0<claims['expires_at']-claims['issued_at']<=86400:raise AccessDenied('Grant expired, not active or lifetime exceeds 24 hours')
        scopes=claims.get('scopes');markets=claims.get('markets')
        if not isinstance(scopes,list) or scope not in scopes:raise AccessDenied('Scope not authorized')
        if not isinstance(markets,list) or (market is not None and market not in markets):raise AccessDenied('Market not approved by founder')
        symbols=claims.get('symbols',[])
        if not isinstance(symbols,list) or symbol is not None and symbol not in symbols:raise AccessDenied('Spot symbol not approved by founder')
        wallets=claims.get('wallets',[])
        if not isinstance(wallets,list):raise AccessDenied('Invalid wallet bindings')
        if scope=='wallet.read' and not any(isinstance(w,dict) and w.get('address')==wallet_address and type(w.get('chain_id')) is int and w['chain_id']==chain_id for w in wallets):raise AccessDenied('Wallet address or chain not approved by founder')
        return dict(symbols=symbols,wallets=wallets,account_id=client['account_id'],device_id=client['device_id'],grant_id=claims['jti'],expires_at=claims['expires_at'],mode=claims['mode'],markets=markets,scopes=scopes)
