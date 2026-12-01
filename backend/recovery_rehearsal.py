"""Isolated signed-backup recovery rehearsal. No server, signer, worker or production DB input."""
import hashlib,re,sqlite3,tempfile,time
from pathlib import Path
from .access import canonical,strict_json
from .audit_checkpoint import read_receipt,signed_claims
from .recovery import read_archive,restore_backup,verify_database


def state_fingerprint(db):
    states={}
    for sid,raw in db.execute('SELECT id,state FROM sessions ORDER BY id'):
        state=strict_json(raw);state.pop('running',None);states[sid]=state
    return hashlib.sha256(canonical(states)).hexdigest()

def rehearse(archive,password,checkpoint,owner_root,expected_checkpoint_sha256,work_parent=None):
    if not isinstance(expected_checkpoint_sha256,str) or not re.fullmatch('[a-f0-9]{64}',expected_checkpoint_sha256):raise ValueError('Separately trusted latest checkpoint SHA-256 is required')
    if not checkpoint or not owner_root:raise ValueError('Checkpoint and independently trusted owner public key required')
    began=time.monotonic();encrypted=read_archive(archive);receipt=read_receipt(checkpoint)
    # Hold exact bytes once. Input files may subsequently be replaced without changing this rehearsal.
    with open(owner_root,'rb') as source:owner=source.read(16385)
    if len(owner)>16384:raise ValueError('Owner public key file exceeds bounds')
    with tempfile.TemporaryDirectory(prefix='ttrl-rehearsal-',dir=work_parent) as directory:
        root=Path(directory);sealed=root/'archive.ttrlbackup';cp=root/'owner.checkpoint';public=root/'owner-public.json'
        for path,raw in [(sealed,encrypted),(cp,receipt),(public,owner)]:path.write_bytes(raw);path.chmod(0o600)
        restored=root/'rehearsal.sqlite';result=restore_backup(sealed,restored,password,cp,public,expected_sha256=expected_checkpoint_sha256)
        proof=result['verification'];claims=signed_claims(receipt,public)
        if hashlib.sha256(canonical(proof)).hexdigest()!=claims['verification_sha256']:raise ValueError('Restored verification does not match signed checkpoint proof')
        with sqlite3.connect(restored) as db:before=state_fingerprint(db)
        from .engine import Engine
        engine=Engine(restored)
        try:
            after=verify_database(engine.db)
            preserved=before==state_fingerprint(engine.db)
            for field in ('journals','commands','sessions','observed_paper','evaluations','reconciliation'):
                if proof[field]!=after[field]:raise ValueError('Recovery changed verified accounting or records: '+field)
            if not preserved or engine.s['running']:raise ValueError('Recovery state changed or strategy resumed')
            report=dict(schema=1,kind='ISOLATED_SIGNED_RECOVERY_REHEARSAL',passed=True,completed_at_unix=time.time(),
                archive_sha256=hashlib.sha256(encrypted).hexdigest(),checkpoint_sha256=result['checkpoint']['checkpoint_sha256'],
                owner_key_sha256=claims['owner_key_sha256'],sequence=result['checkpoint']['sequence'],
                latest_checkpoint_pinned=True,sessions=proof['sessions'],journal_events=proof['journal_events'],commands=proof['commands'],
                observed_paper_accounts=proof['observed_paper']['accounts'],account_state_preserved=True,journals_preserved=True,
                resumed_strategy=False,production_database_opened=False,restored_copy_retained=False,
                elapsed_seconds=round(time.monotonic()-began,3),ci_run=False,real_orders_sent=0,
                scope='Local isolated restore/startup/reconciliation; not off-host durability, production failover or independent attestation')
        finally:engine.close()
    return report
