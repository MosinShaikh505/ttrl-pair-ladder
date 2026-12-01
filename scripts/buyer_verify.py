"""Local buyer acceptance checks. Never dispatches CI, provisions owner keys or connects public feeds."""
import argparse,hashlib,json,re,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
MANIFEST='evidence/source-checksums.json'

def digest(raw):return hashlib.sha256(raw).hexdigest()
def strict(raw):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError('Duplicate manifest path')
            result[key]=value
        return result
    return json.loads(raw,object_pairs_hook=pairs)
def verify_source(root,expected=None):
    root=Path(root).resolve();path=root/MANIFEST
    if path.is_symlink():raise ValueError('Manifest must not be a symlink')
    raw=path.read_bytes()
    if len(raw)>1024*1024:raise ValueError('Manifest exceeds bounds')
    actual=digest(raw)
    if expected is not None and (not re.fullmatch('[a-f0-9]{64}',expected) or expected!=actual):raise ValueError('Independent manifest pin mismatch')
    entries=strict(raw)
    if not isinstance(entries,dict) or not entries:raise ValueError('Empty or invalid source manifest')
    for name,sha in entries.items():
        if not isinstance(name,str) or '\\' in name or name.startswith('/') or any(part in ('','.','..') for part in name.split('/')) or name==MANIFEST:raise ValueError('Unsafe manifest path')
        if not isinstance(sha,str) or not re.fullmatch('[a-f0-9]{64}',sha):raise ValueError('Invalid file digest')
        target=root/name
        if any(p.is_symlink() for p in [target,*target.parents] if p!=root and root in p.parents):raise ValueError('Symlink in manifested source')
        if not target.is_file() or digest(target.read_bytes())!=sha:raise ValueError('Source mismatch: '+name)
    # Extra runtime/test/build files could change behavior without changing a listed hash.
    for folder in ('backend','src','scripts','tests','config','worker','dist/client','dist/server'):
        directory=root/folder
        if directory.is_symlink():raise ValueError('Symlink source directory')
        if not directory.exists():continue
        for target in directory.rglob('*'):
            if '__pycache__' in target.parts:continue
            if target.is_symlink():raise ValueError('Unexpected symlink')
            if target.is_file() and target.relative_to(root).as_posix() not in entries:raise ValueError('Unmanifested source: '+target.relative_to(root).as_posix())
    code={name:sha for name,sha in entries.items() if name.split('/')[0] in ('backend','src','scripts','tests','config','worker') or name in ('package.json','package-lock.json','requirements.txt','requirements-authority.txt','requirements-streaming.txt','vite.config.mjs','index.html','.openai/hosting.json')}
    return dict(passed=True,files_checked=len(entries),manifest_sha256=actual,independently_pinned=expected is not None,
                code_bundle_sha256=digest(json.dumps(code,sort_keys=True,separators=(',',':')).encode()),
                trust='Independent pin must come through a separately trusted channel; local unsigned hashes alone do not prove authorship')

def run(root,output,expected=None,integrity_only=False):
    root=Path(root).resolve();output=Path(output).resolve()
    if output==root or root in output.parents:raise ValueError('Write buyer results outside the source tree')
    output.mkdir(parents=True,exist_ok=True);checks=[];started=time.time()
    result=dict(schema=1,kind='LOCAL_BUYER_ACCEPTANCE',verification_mode='INTEGRITY_ONLY' if integrity_only else 'FULL_LOCAL',started_at_unix=started,ci_run=False,real_orders_sent=0,
                public_feeds_contacted=False,independent_audit=False,production_ready=False,
                evidence_scope='Local source verification and disposable-key/mocked-provider functional checks',checks=checks,
                open_gates=['Independent security review','Authorized sustained public-feed burn-in','Production owner-hosted deployment and recovery','Native signed/device-tested clients','Real order/settlement implementation and certification','Ownership and third-party license due diligence','Current rendered desktop/mobile evidence'])
    try:
        result['source_before']=verify_source(root,expected)
        commands=[] if integrity_only else [
            ('python_tests',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_*.py']),
            ('javascript_tests',['node','--test','tests/approval-request.test.mjs','tests/trust-wallet.test.mjs','tests/sites-worker.test.mjs']),
            ('production_build',['npm','run','build']),
            ('mtls_paper_runtime',[sys.executable,'scripts/automatic_paper_drill.py']),
            ('quote_quality_runtime',[sys.executable,'scripts/data_quality_drill.py']),
            ('backup_checkpoint_runtime',[sys.executable,'scripts/checkpoint_drill.py']),
            ('isolated_recovery_rehearsal',[sys.executable,'scripts/recovery_rehearsal_drill.py']),
            ('backup_readiness_cli',[sys.executable,'scripts/backup_readiness_drill.py']),
            ('agentic_paper_runtime',[sys.executable,'scripts/agentic_paper_drill.py']),
            ('binance_testnet_mock',[sys.executable,'scripts/binance_testnet_mock_drill.py']),
            ('terminal_http_interactions',[sys.executable,'scripts/terminal_interaction_drill.py'])]
        for name,command in commands:
            began=time.monotonic();log=output/(name+'.log')
            with log.open('xb') as stream:
                try:completed=subprocess.run(command,cwd=root,stdout=stream,stderr=subprocess.STDOUT,timeout=180,check=False);passed=completed.returncode==0;reason=None
                except subprocess.TimeoutExpired:passed=False;reason='Local check timeout'
            checks.append(dict(name=name,passed=passed,elapsed_seconds=round(time.monotonic()-began,3),log_sha256=digest(log.read_bytes()),reason=reason))
            if not passed:break
        result['source_after']=verify_source(root,expected)
        result['local_acceptance_passed']=all(c['passed'] for c in checks)
    except (ValueError,OSError) as exc:
        result['local_acceptance_passed']=False;result['error']=str(exc)
    result['elapsed_seconds']=round(time.time()-started,3)
    with (output/'report.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',required=True);parser.add_argument('--expected-manifest-sha256');parser.add_argument('--integrity-only',action='store_true');args=parser.parse_args()
    try:report=run(ROOT,args.out,args.expected_manifest_sha256,args.integrity_only)
    except (ValueError,OSError) as exc:raise SystemExit(str(exc))
    print(json.dumps(report,indent=2));raise SystemExit(0 if report['local_acceptance_passed'] else 1)
