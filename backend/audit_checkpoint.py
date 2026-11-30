"""Offline owner signatures for exact encrypted backup artifacts; no signing HTTP API."""
import hashlib
import os
import re
import tempfile
import time
import uuid
from pathlib import Path
from .access import canonical, strict_json, b64, unb64, ROOT
from .recovery import MAX_BYTES, MAGIC, verify_backup, read_archive

DOMAIN=b'TTRL-AUDIT-CHECKPOINT-v1\0'
AUDIENCE='ttrl-encrypted-backup-checkpoint'
MAX_RECEIPT_BYTES=16384
DEFAULT_OWNER_ROOT=ROOT/'config/owner-public-key.json'
HEX=re.compile(r'^[a-f0-9]{64}$')
IDENTITY=re.compile(r'^[a-f0-9]{32}$')


def read_receipt(path):
    with open(path,'rb') as source:raw=source.read(MAX_RECEIPT_BYTES+1)
    if not raw or len(raw)>MAX_RECEIPT_BYTES:raise ValueError('Checkpoint receipt exceeds supported bounds')
    return raw


def owner_key(path=None):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    with open(path or DEFAULT_OWNER_ROOT,'rb') as source:raw=source.read(16385)
    if len(raw)>16384:raise ValueError('Owner public-key configuration too large')
    value=strict_json(raw)
    if value.get('schema')!=1 or not isinstance(value.get('public_key'),str):raise ValueError('Owner public key must be independently provisioned')
    public=unb64(value['public_key'])
    return public,Ed25519PublicKey.from_public_bytes(public)


def signed_claims(receipt,owner_root=None,clock=time.time):
    try:
        if not isinstance(receipt,bytes) or len(receipt)>MAX_RECEIPT_BYTES:raise ValueError('Invalid checkpoint bytes')
        value=strict_json(receipt)
        if not isinstance(value,dict) or set(value)!={'payload','signature'} or canonical(value)!=receipt:raise ValueError('Checkpoint must use its canonical encoding')
        payload=value['payload'];public,key=owner_key(owner_root)
        key.verify(unb64(value['signature']),DOMAIN+canonical(payload))
        fields={'schema','audience','algorithm','owner_key_sha256','stream_id','checkpoint_id','sequence','created_at','previous_checkpoint_sha256','archive_sha256','archive_bytes','verification_sha256','sessions','journal_events','observed_paper_accounts'}
        if not isinstance(payload,dict) or set(payload)!=fields:raise ValueError('Unsupported checkpoint fields')
        if payload['schema']!=1 or payload['audience']!=AUDIENCE or payload['algorithm']!='Ed25519+SHA256' or payload['owner_key_sha256']!=hashlib.sha256(public).hexdigest():raise ValueError('Checkpoint authority/domain mismatch')
        for name in ('stream_id','checkpoint_id'):
            if not isinstance(payload[name],str) or not IDENTITY.fullmatch(payload[name]):raise ValueError('Invalid checkpoint identity')
        for name in ('archive_sha256','verification_sha256','previous_checkpoint_sha256'):
            if not isinstance(payload[name],str) or not HEX.fullmatch(payload[name]):raise ValueError('Invalid checkpoint digest')
        for name in ('sequence','created_at','archive_bytes','sessions','journal_events','observed_paper_accounts'):
            if type(payload[name]) is not int or not 0<=payload[name]<=9223372036854775807:raise ValueError('Invalid checkpoint counter/time')
        if payload['sequence']<1 or payload['created_at']>clock()+30 or not 52<=payload['archive_bytes']<=MAX_BYTES+52 or payload['sessions']<1:raise ValueError('Invalid checkpoint bounds')
        if (payload['sequence']==1)!=(payload['previous_checkpoint_sha256']=='0'*64):raise ValueError('Checkpoint chain start mismatch')
        return payload
    except Exception as exc:
        raise ValueError('Checkpoint signature/structure verification failed') from exc


def sign_checkpoint(archive,backup_password,private_key,key_password,owner_root=None,previous=None,clock=time.time):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    path=Path(private_key).resolve(strict=True)
    if path.is_relative_to(ROOT):raise ValueError('Owner signing key must be outside the repository')
    if os.name=='posix' and path.stat().st_mode&0o077:raise ValueError('Owner signing key requires private file permissions')
    if not isinstance(key_password,str) or len(key_password)<12:raise ValueError('Encrypted owner signing key passphrase required')
    with path.open('rb') as source:pem=source.read(16385)
    if len(pem)>16384:raise ValueError('Owner signing key too large')
    key=serialization.load_pem_private_key(pem,password=key_password.encode())
    if not isinstance(key,Ed25519PrivateKey):raise ValueError('Ed25519 owner key required')
    public=key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)
    if public!=owner_key(owner_root)[0]:raise ValueError('Signing key does not match independently trusted owner key')
    prior=signed_claims(previous,owner_root,clock) if previous is not None else None
    raw=read_archive(archive)
    # Authenticate and reconcile exactly these bytes, even if the original path changes.
    with tempfile.TemporaryDirectory(prefix='ttrl-checkpoint-') as directory:
        snapshot=Path(directory)/'exact.ttrlbackup';snapshot.write_bytes(raw);snapshot.chmod(0o600)
        proof=verify_backup(snapshot,backup_password)
    if not proof['sessions']:raise ValueError('Initialized account snapshot required')
    created=int(clock())
    if prior and created<prior['created_at']:raise ValueError('Checkpoint signing clock regressed')
    payload=dict(schema=1,audience=AUDIENCE,algorithm='Ed25519+SHA256',owner_key_sha256=hashlib.sha256(public).hexdigest(),
        stream_id=prior['stream_id'] if prior else uuid.uuid4().hex,checkpoint_id=uuid.uuid4().hex,
        sequence=prior['sequence']+1 if prior else 1,created_at=created,
        previous_checkpoint_sha256=hashlib.sha256(previous).hexdigest() if prior else '0'*64,
        archive_sha256=hashlib.sha256(raw).hexdigest(),archive_bytes=len(raw),verification_sha256=hashlib.sha256(canonical(proof)).hexdigest(),
        sessions=proof['sessions'],journal_events=proof['journal_events'],observed_paper_accounts=proof['observed_paper']['accounts'])
    receipt=canonical(dict(payload=payload,signature=b64(key.sign(DOMAIN+canonical(payload)))))
    signed_claims(receipt,owner_root,clock)
    return receipt


def verify_checkpoint_bytes(archive,receipt,owner_root=None,minimum_sequence=1,expected_sha256=None,previous=None,clock=time.time,expected_stream_id=None):
    if not isinstance(archive,bytes) or len(archive)>MAX_BYTES+52 or archive[:8]!=MAGIC:raise ValueError('Invalid encrypted backup artifact')
    payload=signed_claims(receipt,owner_root,clock)
    if type(minimum_sequence) is not int or minimum_sequence<1:raise ValueError('Positive minimum checkpoint sequence required')
    if payload['sequence']<minimum_sequence:raise ValueError('Checkpoint rollback refused: sequence below trusted minimum')
    if expected_stream_id is not None and (not isinstance(expected_stream_id,str) or not IDENTITY.fullmatch(expected_stream_id) or payload['stream_id']!=expected_stream_id):raise ValueError('Checkpoint stream does not match separately trusted stream')
    if minimum_sequence>1 and expected_sha256 is None and expected_stream_id is None:raise ValueError('Minimum sequence requires a separately trusted stream ID or latest receipt digest')
    digest=hashlib.sha256(receipt).hexdigest()
    if expected_sha256 is not None:
        if not isinstance(expected_sha256,str) or not HEX.fullmatch(expected_sha256) or digest!=expected_sha256:raise ValueError('Checkpoint does not match separately trusted latest receipt digest')
    if hashlib.sha256(archive).hexdigest()!=payload['archive_sha256'] or len(archive)!=payload['archive_bytes']:raise ValueError('Archive does not match owner-signed checkpoint')
    if previous is not None:
        prior=signed_claims(previous,owner_root,clock)
        if (hashlib.sha256(previous).hexdigest()!=payload['previous_checkpoint_sha256'] or prior['stream_id']!=payload['stream_id']
                or prior['sequence']+1!=payload['sequence'] or prior['created_at']>payload['created_at']):raise ValueError('Previous owner checkpoint does not match chain')
    return dict(valid=True,sequence=payload['sequence'],stream_id=payload['stream_id'],checkpoint_sha256=digest,
        archive_sha256=payload['archive_sha256'],signature='Ed25519',digest='SHA-256',
        latest_digest_pinned=expected_sha256 is not None,minimum_sequence=minimum_sequence,
        previous_link_checked=previous is not None,scope='Exact encrypted artifact authenticity; not source-data correctness or an online global latest authority')


def verify_checkpoint(archive,checkpoint,owner_root=None,minimum_sequence=1,expected_sha256=None,previous=None,expected_stream_id=None):
    return verify_checkpoint_bytes(read_archive(archive),read_receipt(checkpoint),owner_root,minimum_sequence,expected_sha256,
        read_receipt(previous) if previous else None,expected_stream_id=expected_stream_id)
