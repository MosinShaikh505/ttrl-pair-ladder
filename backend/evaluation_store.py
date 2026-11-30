"""Bounded, scoped historical evaluation reports. Hashes are local, not signatures."""
import hashlib
import re
import sys
import time
import uuid
from .access import canonical,strict_json,strategy_digest
from .strategy_evaluation import approved,evaluate
from .spot_research import SYMBOL,INTERVALS

MAX_REPORTS=64
MAX_REPORT_BYTES=512*1024
MAX_TOTAL_BYTES=8*1024*1024
ID=re.compile(r'^[a-f0-9]{32}$')


def fingerprint():
    return hashlib.sha256(canonical(dict(source=strategy_digest(),python=sys.version))).hexdigest()


def authorize(policy,key,permit,symbol):
    if not isinstance(symbol,str) or not SYMBOL.fullmatch(symbol):raise ValueError('Exact approved spot symbol required')
    principal=policy.authorize(key,permit,'binance.candles',symbol=symbol)
    policy.authorize(key,permit,'research.evaluate',symbol=symbol)
    return principal


def checked(row):
    raw=row['report']
    if not isinstance(raw,str) or len(raw.encode())>MAX_REPORT_BYTES:raise ValueError('Stored evaluation exceeds supported size')
    report=strict_json(raw)
    if canonical(report).decode()!=raw or hashlib.sha256(raw.encode()).hexdigest()!=row['report_sha']:
        raise ValueError('Stored evaluation checksum mismatch')
    if (report.get('symbol')!=row['symbol'] or report.get('interval')!=row['interval'] or report.get('execution')!='DISABLED'
            or hashlib.sha256(canonical(report['dataset'])).hexdigest()!=row['dataset_sha']
            or report.get('dataset_sha256')!=row['dataset_sha']):
        raise ValueError('Stored evaluation dataset/scope mismatch')
    return report


def verify_archived_reports(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='research_evaluations' AND type='table'").fetchone():return dict(valid=True,reports=0)
    total=db.execute('SELECT COUNT(*),COALESCE(SUM(length(CAST(report AS BLOB))),0),COALESCE(MAX(length(CAST(report AS BLOB))),0) FROM research_evaluations').fetchone()
    if total[0]>MAX_REPORTS or total[1]>MAX_TOTAL_BYTES or total[2]>MAX_REPORT_BYTES:raise ValueError('Stored evaluation archive exceeds bounds')
    names=[x[1] for x in db.execute('PRAGMA table_info(research_evaluations)')]
    for row in db.execute('SELECT * FROM research_evaluations'):checked(dict(zip(names,row)))
    return dict(valid=True,reports=total[0])


class EvaluationStore:
    def __init__(self,engine,policy):
        self.engine=engine;self.policy=policy
        with engine.lock:
            engine.db.executescript('''CREATE TABLE IF NOT EXISTS research_evaluations(
              id TEXT PRIMARY KEY,account_id TEXT NOT NULL,device_id TEXT NOT NULL,symbol TEXT NOT NULL,
              interval TEXT NOT NULL,created REAL NOT NULL,code_sha TEXT NOT NULL,dataset_sha TEXT NOT NULL,
              report_sha TEXT NOT NULL,report TEXT NOT NULL,
              UNIQUE(account_id,device_id,symbol,interval,code_sha,dataset_sha));''');engine.db.commit()
            verify_archived_reports(engine.db)

    def run(self,key,permit,symbol,interval='5m'):
        report=approved(self.policy,key,permit,symbol,interval)
        return self.save(key,permit,report)

    def save(self,key,permit,report):
        symbol=report['symbol'];interval=report['interval'];owner=authorize(self.policy,key,permit,symbol)
        if interval not in INTERVALS:raise ValueError('Unsupported evaluation interval')
        raw=canonical(report).decode();dataset=report['dataset_sha256'];code=fingerprint();digest=hashlib.sha256(raw.encode()).hexdigest()
        if len(raw.encode())>MAX_REPORT_BYTES:raise ValueError('Evaluation report too large')
        with self.engine.lock:
            db=self.engine.db
            prior=db.execute('SELECT * FROM research_evaluations WHERE account_id=? AND device_id=? AND symbol=? AND interval=? AND code_sha=? AND dataset_sha=?',
                (owner['account_id'],owner['device_id'],symbol,interval,code,dataset)).fetchone()
            if prior:
                stored=checked(prior);record_id=prior['id']
            else:
                usage=db.execute('SELECT COUNT(*),COALESCE(SUM(length(CAST(report AS BLOB))),0) FROM research_evaluations').fetchone()
                if usage[0]>=MAX_REPORTS or usage[1]+len(raw.encode())>MAX_TOTAL_BYTES:raise ValueError('Evaluation report archive quota reached; archive offline before adding more')
                record_id=uuid.uuid4().hex
                candidate=dict(id=record_id,symbol=symbol,interval=interval,report_sha=digest,dataset_sha=dataset,report=raw)
                checked(candidate)
                authorize(self.policy,key,permit,symbol)
                try:
                    db.execute('INSERT INTO research_evaluations VALUES(?,?,?,?,?,?,?,?,?,?)',
                        (record_id,owner['account_id'],owner['device_id'],symbol,interval,time.time(),code,dataset,digest,raw));db.commit()
                except Exception:db.rollback();raise
        return self.load(key,permit,symbol,record_id)

    def row(self,owner,symbol,record_id):
        if not isinstance(record_id,str) or not ID.fullmatch(record_id):raise ValueError('Invalid stored evaluation ID')
        row=self.engine.db.execute('SELECT * FROM research_evaluations WHERE id=? AND account_id=? AND device_id=? AND symbol=?',
            (record_id,owner['account_id'],owner['device_id'],symbol)).fetchone()
        if not row:raise ValueError('Stored evaluation not found for this principal/symbol')
        return row

    def list(self,key,permit,symbol):
        owner=authorize(self.policy,key,permit,symbol)
        with self.engine.lock:
            rows=self.engine.db.execute('SELECT id,symbol,interval,created,code_sha,dataset_sha,report_sha FROM research_evaluations WHERE account_id=? AND device_id=? AND symbol=? ORDER BY created DESC,id DESC LIMIT 64',
                (owner['account_id'],owner['device_id'],symbol)).fetchall()
            result=[dict(r) for r in rows]
        authorize(self.policy,key,permit,symbol)
        return dict(reports=result,execution='DISABLED',integrity='Local unsigned checksums; not owner signature or independent source attestation')

    def load(self,key,permit,symbol,record_id):
        owner=authorize(self.policy,key,permit,symbol)
        with self.engine.lock:
            row=self.row(owner,symbol,record_id);report=checked(row)
            metadata=dict(id=row['id'],created=row['created'],report_sha256=row['report_sha'],dataset_sha256=row['dataset_sha'],code_sha256=row['code_sha'],
                matches_current_runtime=row['code_sha']==fingerprint(),integrity='Local unsigned SHA-256; protect whole-DB backups with owner-signed checkpoints')
        authorize(self.policy,key,permit,symbol)
        return dict(**report,recording=metadata)

    def reproduce(self,key,permit,symbol,record_id):
        report=self.load(key,permit,symbol,record_id)
        if not report['recording']['matches_current_runtime']:raise ValueError('Evaluator source/runtime changed; historical report can be viewed but exact replay needs its original reviewed runtime')
        rebuilt=evaluate(report['dataset'])
        original={k:report[k] for k in rebuilt}
        if canonical(rebuilt)!=canonical(original):raise ValueError('Recomputed evaluation differs from the archived report')
        authorize(self.policy,key,permit,symbol)
        return dict(verified=True,id=record_id,dataset_sha256=report['dataset_sha256'],report_sha256=report['recording']['report_sha256'],execution='DISABLED',
            scope='Exact historical computation reproduced in this source/runtime; not profitability certification')
