"""Verify a saved/exported historical evaluation locally without network access."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.access import canonical,strict_json
from backend.evaluation_store import fingerprint,MAX_REPORT_BYTES
from backend.strategy_evaluation import evaluate


def verify_export(path,expected_sha256=None):
    with open(path,'rb') as source:raw=source.read(MAX_REPORT_BYTES+65537)
    if len(raw)>MAX_REPORT_BYTES+65536:raise ValueError('Exported report exceeds supported size')
    report=strict_json(raw);metadata=report.pop('recording')
    digest=hashlib.sha256(canonical(report)).hexdigest()
    if digest!=metadata['report_sha256']:raise ValueError('Exported report checksum mismatch')
    if expected_sha256 is not None and digest!=expected_sha256:raise ValueError('Export does not match separately trusted report digest')
    if metadata['code_sha256']!=fingerprint():raise ValueError('Evaluator source/runtime changed; use the original reviewed environment')
    rebuilt=evaluate(report['dataset'])
    if canonical(rebuilt)!=canonical({k:report[k] for k in rebuilt}):raise ValueError('Exported computation does not reproduce')
    return dict(verified=True,report_sha256=digest,dataset_sha256=rebuilt['dataset_sha256'],external_digest_pinned=expected_sha256 is not None,
        execution='DISABLED',integrity='Local unsigned reproduction; not owner signature, provider attestation or profitability certification')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--report',required=True);parser.add_argument('--expected-report-sha256');args=parser.parse_args()
    try:result=verify_export(args.report,args.expected_report_sha256)
    except (ValueError,OSError,KeyError,TypeError) as exc:raise SystemExit(str(exc))
    print(json.dumps(result,indent=2))
