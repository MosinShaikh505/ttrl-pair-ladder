"""Local encrypted SQLite backup/restore. No network endpoint or authority material."""
import hashlib,json,math,os,sqlite3,tempfile,time
from decimal import Decimal
from contextlib import closing
from pathlib import Path
from .access import strict_json
from .ledger import reconcile
from .live_paper import verify_observed_accounts
from .evaluation_store import verify_archived_reports

MAGIC=b'TTRLDB01'
MAX_BYTES=128*1024*1024

def verify_database(db):
    """Read-only structural/state checks and every session's existing journal chain."""
    if db.execute('PRAGMA integrity_check').fetchall()[0][0]!='ok':raise ValueError('SQLite integrity check failed')
    for table,columns in {'sessions':{'id','state','created'},'events':{'seq','session','kind','payload','prev','hash'},'commands':{'session','key','request','response'}}.items():
        row=db.execute("SELECT type FROM sqlite_master WHERE name=?",(table,)).fetchone()
        if not row or row[0]!='table':raise ValueError('Missing required recovery table: '+table)
        if not columns.issubset({r[1] for r in db.execute('PRAGMA table_info('+table+')')}):raise ValueError('Unsupported recovery schema')
    heads={};states={};values={};records={}
    for row in db.execute('SELECT id,state,created FROM sessions ORDER BY id'):
        sid,state,created=row
        if not isinstance(sid,str) or not isinstance(state,str):raise ValueError('Invalid persisted session encoding')
        value=strict_json(state)
        if not isinstance(value,dict) or value.get('id')!=sid or type(value.get('tick')) is not int or value['tick']<0:raise ValueError('Invalid persisted session identity/clock')
        if type(value.get('running')) is not bool or type(value.get('killed')) is not bool:raise ValueError('Invalid persisted mode flags')
        for field in ('cash','initial','fees','realized'):
            try:number=Decimal(str(value[field]))
            except Exception:raise ValueError('Invalid persisted accounting')
            if not number.is_finite() or field!='realized' and number<0:raise ValueError('Invalid persisted accounting')
        if not math.isfinite(float(created)) or value.get('created')!=created:raise ValueError('Invalid persisted creation time')
        heads[sid]=dict(count=0,head='0'*64);states[sid]=hashlib.sha256(state.encode()).hexdigest();values[sid]=value;records[sid]=[]
    for _,sid,kind,payload,prev,digest in db.execute('SELECT seq,session,kind,payload,prev,hash FROM events ORDER BY seq'):
        if sid not in heads:raise ValueError('Orphan journal session')
        if not all(isinstance(v,str) for v in (kind,payload,prev,digest)):raise ValueError('Invalid journal encoding')
        head=heads[sid];expected=hashlib.sha256((head['head']+'|'+kind+'|'+payload).encode()).hexdigest()
        if prev!=head['head'] or digest!=expected:raise ValueError('Journal hash chain failed for session '+sid)
        records[sid].append((kind,strict_json(payload)));head['head']=digest;head['count']+=1
    reconciled={sid:reconcile(values[sid],records[sid]) for sid in values}
    commands=0
    for sid,key,request,response in db.execute('SELECT session,key,request,response FROM commands'):
        if sid not in heads:raise ValueError('Orphan command session')
        strict_json(request);strict_json(response);commands+=1
    return dict(valid=True,evaluations=verify_archived_reports(db),observed_paper=verify_observed_accounts(db),reconciliation=reconciled,sessions=len(heads),journal_events=sum(x['count'] for x in heads.values()),commands=commands,journals=heads,state_sha256=states,scope='SQLite structure, all local journal chains and journal-to-state accounting; not venue reconciliation or external attestation')

def _key(password,salt):
    if not isinstance(password,str) or len(password)<16:raise ValueError('Backup passphrase must contain at least 16 characters')
    return hashlib.scrypt(password.encode(),salt=salt,n=32768,r=8,p=1,maxmem=64*1024*1024,dklen=32)

def _sync_directory(path):
    if os.name=='posix':
        fd=os.open(path,os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)

def _publish_new(source,destination):
    # Same-directory hard link publishes a complete file without replacing any existing name.
    os.link(source,destination);_sync_directory(destination.parent)

def _destination(path):
    p=Path(path).absolute();p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    if os.path.lexists(p) or any(os.path.lexists(str(p)+suffix) for suffix in ('-wal','-shm','-journal')):raise FileExistsError('Recovery destination already exists or has SQLite sidecars')
    return p

def _inspect_file(path):
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
        db.execute('PRAGMA trusted_schema=OFF');return verify_database(db)

def _write(path,raw):
    with open(path,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())

def create_backup(source,destination,password):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    src=Path(source).resolve(strict=True);dest=_destination(destination);started=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='.ttrl-backup-',dir=dest.parent) as tmp:
        snapshot=Path(tmp)/'snapshot.sqlite3'
        with closing(sqlite3.connect(src.as_uri()+'?mode=ro',uri=True,timeout=5)) as live,closing(sqlite3.connect(snapshot)) as target:
            page_size=live.execute('PRAGMA page_size').fetchone()[0]
            def progress(status,left,total):
                if total*page_size>MAX_BYTES:raise ValueError('Database exceeds supported 128MiB backup limit')
                if time.monotonic()-started>30:raise TimeoutError('Backup snapshot timed out')
            live.backup(target,pages=256,progress=progress,sleep=.01)
        if snapshot.stat().st_size>MAX_BYTES:raise ValueError('Database exceeds supported 128MiB backup limit')
        proof=_inspect_file(snapshot)
        if not proof['sessions']:raise ValueError('Cannot back up an uninitialized terminal')
        salt=os.urandom(16);nonce=os.urandom(12);header=MAGIC+salt+nonce
        encrypted=header+AESGCM(_key(password,salt)).encrypt(nonce,snapshot.read_bytes(),header)
        sealed=Path(tmp)/'sealed';_write(sealed,encrypted);os.chmod(sealed,0o600);_publish_new(sealed,dest)
    return dict(path=str(dest),bytes=len(encrypted),sha256=hashlib.sha256(encrypted).hexdigest(),encryption='AES-256-GCM / scrypt N=32768 r=8 p=1',verification=proof)

def read_archive(source):
    with open(source,'rb') as archive:raw=archive.read(MAX_BYTES+53)
    if len(raw)>MAX_BYTES+52:raise ValueError('Backup exceeds supported size')
    if len(raw)<52 or raw[:8]!=MAGIC:raise ValueError('Unsupported encrypted backup format')
    return raw

def _decrypt_raw(raw,password):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.exceptions import InvalidTag
    if len(raw)>MAX_BYTES+52 or len(raw)<52 or raw[:8]!=MAGIC:raise ValueError('Unsupported encrypted backup format')
    salt=raw[8:24];nonce=raw[24:36]
    try:return AESGCM(_key(password,salt)).decrypt(nonce,raw[36:],raw[:36])
    except InvalidTag:raise ValueError('Backup authentication failed: incorrect passphrase or damaged file') from None

def _decrypt(source,password):return _decrypt_raw(read_archive(source),password)

def verify_backup(source,password):
    raw=_decrypt(source,password)
    with tempfile.TemporaryDirectory(prefix='ttrl-verify-') as tmp:
        p=Path(tmp)/'snapshot';_write(p,raw);return _inspect_file(p)

def restore_backup(source,destination,password,checkpoint=None,owner_root=None,minimum_sequence=1,expected_sha256=None,expected_stream_id=None):
    if checkpoint is None and (owner_root is not None or minimum_sequence!=1 or expected_sha256 is not None or expected_stream_id is not None):raise ValueError('Checkpoint file required for signed restore guards')
    dest=_destination(destination);encrypted=read_archive(source);checkpoint_proof=None
    if checkpoint is not None:
        from .audit_checkpoint import read_receipt,verify_checkpoint_bytes
        checkpoint_proof=verify_checkpoint_bytes(encrypted,read_receipt(checkpoint),owner_root,minimum_sequence,expected_sha256,expected_stream_id=expected_stream_id)
    raw=_decrypt_raw(encrypted,password)
    with tempfile.TemporaryDirectory(prefix='.ttrl-restore-',dir=dest.parent) as tmp:
        p=Path(tmp)/'restored.sqlite3';_write(p,raw);os.chmod(p,0o600);proof=_inspect_file(p)
        if not proof['sessions']:raise ValueError('Cannot restore an uninitialized terminal')
        _publish_new(p,dest)
    return dict(path=str(dest),checkpoint=checkpoint_proof,verification=proof,resume_policy='Engine startup forces strategy paused; kill flags and idempotency records retained')
