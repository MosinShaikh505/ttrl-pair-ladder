"""Bounded exact WebSocket-frame recording and deterministic book reconstruction.

Checksums detect accidental edits; a local administrator can rewrite this store.
No credentials, HTTP headers, paper commands or execution are recorded here.
"""
import hashlib
import math
import re
import time
import threading
import uuid
from .access import canonical, strict_json

MAX_FRAME_BYTES = 1048576
MAX_RUN_BYTES = 4 * 1024 * 1024
MAX_TOTAL_BYTES = 32 * 1024 * 1024
MAX_FRAMES = 500
MAX_RUNS = 100
VERIFY_SLOTS = threading.BoundedSemaphore(2)
MAX_REBUILD_SECONDS = 5
ZERO = '0' * 64
RUN_ID = re.compile(r'^[a-f0-9]{32}$')


class RecordingLimit(ValueError):
    pass


def digest_frame(run, sequence, received_at, raw, view_sha, previous):
    envelope = dict(run_id=run, sequence=sequence, received_at=received_at,
                    raw=raw, view_sha256=view_sha, previous_sha256=previous)
    return hashlib.sha256(canonical(envelope)).hexdigest()


class RawArchive:
    def __init__(self, engine):
        self.engine = engine
        with engine.lock:
            engine.db.executescript('''
            CREATE TABLE IF NOT EXISTS raw_runs(
              id TEXT PRIMARY KEY, account_id TEXT NOT NULL, device_id TEXT NOT NULL,
              grant_id TEXT NOT NULL, slug TEXT NOT NULL, metadata TEXT NOT NULL,
              metadata_sha TEXT NOT NULL, created REAL NOT NULL, ended REAL,
              status TEXT NOT NULL, frame_count INTEGER NOT NULL, byte_count INTEGER NOT NULL,
              head TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS raw_run_owner ON raw_runs(account_id,device_id,slug,created);
            CREATE TABLE IF NOT EXISTS raw_frames(
              run_id TEXT NOT NULL REFERENCES raw_runs(id), seq INTEGER NOT NULL,
              received_at REAL NOT NULL, raw TEXT NOT NULL, view_sha TEXT NOT NULL,
              prev TEXT NOT NULL, hash TEXT NOT NULL, PRIMARY KEY(run_id,seq));
            ''')
            # One ResearchService is created at process startup. Do not resume a partial stream.
            engine.db.execute("UPDATE raw_runs SET status='INTERRUPTED',ended=? WHERE status='RECORDING'",(time.time(),))
            engine.db.commit()

    def begin(self, principal, slug, metadata):
        meta = {k:metadata[k] for k in ('id','tokens','outcomes')}
        if (not isinstance(meta['id'],str) or not meta['id'] or len(meta['id'])>160
                or not isinstance(meta['tokens'],list) or len(meta['tokens'])!=2
                or any(not isinstance(x,str) or not x.isdigit() or len(x)>160 for x in meta['tokens'])
                or len(set(meta['tokens']))!=2 or not isinstance(meta['outcomes'],list)
                or len(meta['outcomes'])!=2 or any(not isinstance(x,str) or not 1<=len(x)<=80 for x in meta['outcomes'])
                or len(set(meta['outcomes']))!=2):
            raise ValueError('Invalid recording market metadata')
        meta['slug'] = slug
        encoded = canonical(meta).decode()
        sha = hashlib.sha256(encoded.encode()).hexdigest()
        run = uuid.uuid4().hex
        with self.engine.lock:
            db=self.engine.db
            if db.execute('SELECT COUNT(*) FROM raw_runs').fetchone()[0]>=MAX_RUNS:
                raise RecordingLimit('Raw recording run quota reached; export and archive offline')
            if db.execute('SELECT COALESCE(SUM(byte_count),0) FROM raw_runs').fetchone()[0]>=MAX_TOTAL_BYTES:
                raise RecordingLimit('Raw recording storage quota reached')
            db.execute('INSERT INTO raw_runs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (run,principal['account_id'],principal['device_id'],principal['grant_id'],slug,
                 encoded,sha,time.time(),None,'RECORDING',0,0,sha))
            db.commit()
        return run

    def append(self, run, received_at, raw, view):
        if not isinstance(raw,str) or len(raw.encode())>MAX_FRAME_BYTES or not math.isfinite(received_at):
            raise ValueError('Invalid raw recording frame')
        length=len(raw.encode());view_sha=hashlib.sha256(canonical(view)).hexdigest()
        with self.engine.lock:
            db=self.engine.db
            row=db.execute('SELECT * FROM raw_runs WHERE id=?',(run,)).fetchone()
            if not row or row['status']!='RECORDING':raise ValueError('Recording is not active')
            total=db.execute('SELECT COALESCE(SUM(byte_count),0) FROM raw_runs').fetchone()[0]
            if row['frame_count']>=MAX_FRAMES or row['byte_count']+length>MAX_RUN_BYTES or total+length>MAX_TOTAL_BYTES:
                raise RecordingLimit('Raw recording quota reached; observation halted without silent frame drops')
            last=db.execute('SELECT received_at FROM raw_frames WHERE run_id=? ORDER BY seq DESC LIMIT 1',(run,)).fetchone()
            if last and received_at<last[0]:raise ValueError('Recording receive clock regressed')
            seq=row['frame_count']+1
            digest=digest_frame(run,seq,received_at,raw,view_sha,row['head'])
            try:
                db.execute('INSERT INTO raw_frames VALUES(?,?,?,?,?,?,?)',
                    (run,seq,received_at,raw,view_sha,row['head'],digest))
                db.execute('UPDATE raw_runs SET frame_count=?,byte_count=?,head=? WHERE id=?',
                    (seq,row['byte_count']+length,digest,run))
                db.commit()
            except Exception:
                db.rollback();raise
        return digest

    def finish(self, run, status):
        if status not in ('ENDED','STOPPED','FAILED'):raise ValueError('Invalid recording status')
        with self.engine.lock:
            self.engine.db.execute('UPDATE raw_runs SET status=?,ended=? WHERE id=? AND status=?',
                (status,time.time(),run,'RECORDING'))
            self.engine.db.commit()


def authorize(policy,key,permit,slug):
    if not isinstance(slug,str) or not 3<=len(slug)<=160 or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in slug):
        raise ValueError('Exact market slug required')
    for scope in ('polymarket.read','research.replay','research.raw'):
        principal=policy.authorize(key,permit,scope,slug)
    return principal


def list_runs(engine,policy,key,permit,slug):
    principal=authorize(policy,key,permit,slug)
    with engine.lock:
        rows=engine.db.execute('''SELECT id,slug,created,ended,status,frame_count,byte_count,head
          FROM raw_runs WHERE account_id=? AND device_id=? AND slug=? ORDER BY created DESC LIMIT 100''',
          (principal['account_id'],principal['device_id'],slug)).fetchall()
    authorize(policy,key,permit,slug)
    return dict(runs=[dict(r) for r in rows],execution='DISABLED',
                coverage='Opt-in accepted market WebSocket frames; not a lossless venue feed')


def _verify_run(engine,policy,key,permit,slug,run_id):
    if not isinstance(run_id,str) or not RUN_ID.fullmatch(run_id):raise ValueError('Invalid raw recording ID')
    principal=authorize(policy,key,permit,slug)
    with engine.lock:
        run=engine.db.execute('SELECT * FROM raw_runs WHERE id=? AND account_id=? AND device_id=? AND slug=?',
            (run_id,principal['account_id'],principal['device_id'],slug)).fetchone()
        if not run:raise ValueError('Recording not found for this account/device/market')
        if run['status']=='RECORDING':raise ValueError('Stop observation before verifying the recording')
        if not 0<=run['frame_count']<=MAX_FRAMES or not 0<=run['byte_count']<=MAX_RUN_BYTES:
            raise ValueError('Recording exceeds supported bounds')
        if len(run['metadata'].encode())>4096:raise ValueError('Recording metadata too large')
        size=engine.db.execute('SELECT COALESCE(SUM(length(CAST(raw AS BLOB))),0),COALESCE(MAX(length(CAST(raw AS BLOB))),0) FROM raw_frames WHERE run_id=?',(run_id,)).fetchone()
        if size[0]>MAX_RUN_BYTES or size[1]>MAX_FRAME_BYTES:raise ValueError('Recording payload exceeds supported bounds')
        rows=list(engine.db.execute('SELECT * FROM raw_frames WHERE run_id=? ORDER BY seq LIMIT ?',
                                   (run_id,MAX_FRAMES+1)))
    if len(rows)!=run['frame_count']:raise ValueError('Raw recording frame count mismatch')
    metadata=strict_json(run['metadata']);previous=hashlib.sha256(run['metadata'].encode()).hexdigest()
    if previous!=run['metadata_sha'] or canonical(metadata).decode()!=run['metadata'] or metadata.get('slug')!=slug:
        raise ValueError('Raw recording metadata checksum mismatch')
    from .streaming import StreamBooks
    books=StreamBooks(metadata);total=0;last_received=-1.;view={};rebuilt=0
    started=time.monotonic()
    for index,row in enumerate(rows,1):
        if time.monotonic()-started>MAX_REBUILD_SECONDS:raise ValueError('Recording rebuild time budget exceeded')
        received=float(row['received_at']);raw=row['raw'];length=len(raw.encode())
        total+=length
        if row['seq']!=index or not math.isfinite(received) or received<last_received or length>MAX_FRAME_BYTES or total>MAX_RUN_BYTES:
            raise ValueError('Raw recording order/size/timestamp mismatch')
        digest=digest_frame(run_id,index,received,raw,row['view_sha'],previous)
        if row['prev']!=previous or row['hash']!=digest:raise ValueError('Raw recording checksum mismatch')
        events=strict_json(raw);events=events if isinstance(events,list) else [events]
        if len(events)>1000 or any(not isinstance(e,dict) for e in events):raise ValueError('Invalid recorded frame batch')
        for event in events:
            if time.monotonic()-started>MAX_REBUILD_SECONDS:raise ValueError('Recording rebuild time budget exceeded')
            books.apply(event,now=received)
        view=books.public(now=received)
        if hashlib.sha256(canonical(view)).hexdigest()!=row['view_sha']:
            raise ValueError('Rebuilt order book does not match recorded view')
        if view:rebuilt+=1
        previous=digest;last_received=received
    if previous!=run['head'] or total!=run['byte_count']:raise ValueError('Raw recording tail/byte checksum mismatch')
    authorize(policy,key,permit,slug)
    return dict(run_id=run_id,market_slug=slug,verified=True,frames=len(rows),rebuilt_views=rebuilt,
                bytes=total,head_sha256=previous,final_books=view,historical=True,execution='DISABLED',
                provenance='EXACT RECORDED WS FRAME RECONSTRUCTION · NOT LIVE',
                integrity='Unsigned local checksum chain; not external attestation or proof of complete venue delivery')


def verify_run(engine,policy,key,permit,slug,run_id):
    authorize(policy,key,permit,slug)
    if not VERIFY_SLOTS.acquire(blocking=False):
        raise ValueError('Recording verification capacity reached; retry later')
    try:
        return _verify_run(engine,policy,key,permit,slug,run_id)
    finally:
        VERIFY_SLOTS.release()
