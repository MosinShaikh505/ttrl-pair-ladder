"""Pinned clean-source acceptance. Process/workspace isolation, NOT an OS security sandbox."""
import argparse,json,os,shutil,subprocess,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from scripts.buyer_verify import digest,strict,verify_source,MANIFEST

MAX_FILE=16*1024*1024
MAX_TOTAL=128*1024*1024
FORBIDDEN={'.git','.upload','node_modules','__pycache__','secrets'}

def copy_release(source,destination,pin):
    source=Path(source).resolve();destination=Path(destination)
    if destination.exists():raise ValueError('Staging directory must be new')
    proof=verify_source(source,pin);manifest=(source/MANIFEST).read_bytes()
    if digest(manifest)!=pin:raise ValueError('Manifest changed during staging')
    entries=strict(manifest);held={};total=0
    for name,expected in entries.items():
        p=Path(name)
        if FORBIDDEN.intersection(p.parts) or p.name.startswith('.env') or p.suffix in ('.pem','.grant','.license','.ttrlbackup','.checkpoint','.pyc','.sqlite','.sqlite3','.db','.key','.p12','.pfx'):raise ValueError('Private/runtime artifact in release: '+name)
        path=source/name
        if path.is_symlink() or path.stat().st_size>MAX_FILE:raise ValueError('Unsafe or oversized release file')
        with path.open('rb') as f:raw=f.read(MAX_FILE+1)
        total+=len(raw)
        if len(raw)>MAX_FILE or total>MAX_TOTAL:raise ValueError('Release exceeds staging bounds')
        if digest(raw)!=expected:raise ValueError('Release changed during staging: '+name)
        if b'-----BEGIN '+b'PRIVATE KEY-----' in raw or b'-----BEGIN '+b'ENCRYPTED PRIVATE KEY-----' in raw:raise ValueError('Private key marker in release')
        held[name]=raw
    destination.mkdir(mode=0o700)
    for name,raw in held.items():
        path=destination/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    (destination/MANIFEST).parent.mkdir(parents=True,exist_ok=True)
    (destination/MANIFEST).write_bytes(manifest)
    staged=verify_source(destination,pin)
    if staged['code_bundle_sha256']!=proof['code_bundle_sha256']:raise ValueError('Staged code fingerprint changed')
    return dict(files=len(held)+1,bytes=total,source=staged)

def dependency_digest(root):
    root=Path(root).resolve();entries={}
    for path in sorted(root.rglob('*')):
        name=path.relative_to(root).as_posix()
        if path.is_symlink():
            if not path.resolve().is_relative_to(root):raise ValueError('Dependency link escapes installed dependency tree')
            entries[name]='symlink:'+os.readlink(path)
        elif path.is_file():entries[name]=digest(path.read_bytes())
    if not entries:raise ValueError('Installed frontend dependencies required')
    return digest(json.dumps(entries,sort_keys=True,separators=(',',':')).encode())

def isolated_env():
    # Keep OS/tool discovery, never inherited application credentials or Python injection paths.
    allowed=('PATH','HOME','LANG','LC_ALL','SYSTEMROOT','WINDIR','TMPDIR','TEMP','TMP')
    env={k:os.environ[k] for k in allowed if k in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',npm_config_audit='false',npm_config_fund='false')
    return env

def run(source,output,pin):
    source=Path(source).resolve();output=Path(output).absolute()
    if output==source or source in output.resolve().parents:raise ValueError('Output must be outside release source')
    output.mkdir(mode=0o700,parents=True,exist_ok=False);started=time.monotonic()
    report=dict(schema=1,kind='CLEAN_SOURCE_ACCEPTANCE',passed=False,ci_run=False,independent_audit=False,production_ready=False,
        public_feeds_contacted=False,dependency_origin='Copied installed frontend dependencies; reused host Python runtime/packages',
        fresh_dependency_download=False,os_sandbox=False,application_credentials_inherited=False,
        scope='Pinned temporary source tree, sanitized child environment and full local mocked-provider acceptance')
    try:
        dependencies=source/'node_modules';before=dependency_digest(dependencies)
        with tempfile.TemporaryDirectory(prefix='ttrl-clean-source-') as tmp:
            stage=Path(tmp)/'release';report['staging']=copy_release(source,stage,pin)
            shutil.copytree(dependencies,stage/'node_modules',symlinks=True)
            if dependency_digest(stage/'node_modules')!=before:raise ValueError('Copied dependencies differ')
            report['frontend_dependencies_sha256']=before
            report['python_version']=sys.version
            from importlib.metadata import version
            report['python_dependencies']={name:version(name) for name in ('cryptography','websockets','cffi','pycparser')}
            command=[sys.executable,str(stage/'scripts/buyer_verify.py'),'--out',str(output/'acceptance'),'--expected-manifest-sha256',pin]
            with (output/'runner.log').open('xb') as log:
                result=subprocess.run(command,cwd=stage,env=isolated_env(),stdout=log,stderr=subprocess.STDOUT,timeout=240,check=False)
            acceptance=strict((output/'acceptance/report.json').read_bytes())
            report['acceptance_returncode']=result.returncode;report['acceptance']=acceptance
            report['staged_source_after']=verify_source(stage,pin)
            if dependency_digest(stage/'node_modules')!=before:raise ValueError('Dependencies changed during acceptance')
            if acceptance.get('verification_mode')!='FULL_LOCAL' or acceptance.get('local_acceptance_passed') is not True or result.returncode!=0:raise ValueError('Staged buyer acceptance failed')
            if acceptance['source_after']['code_bundle_sha256']!=report['staging']['source']['code_bundle_sha256']:raise ValueError('Tested source differs from staged release')
            report['passed']=True
    except (ValueError,OSError,KeyError,subprocess.TimeoutExpired) as exc:report['error']=str(exc)
    report['elapsed_seconds']=round(time.monotonic()-started,3)
    with (output/'clean-source-report.json').open('x') as f:json.dump(report,f,indent=2);f.write('\n')
    return report

if __name__=='__main__':
    # Permit both module invocation and direct CLI via project-root bootstrap below.
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',required=True);parser.add_argument('--expected-manifest-sha256',required=True);args=parser.parse_args()
    try:result=run(Path(__file__).resolve().parent.parent,args.out,args.expected_manifest_sha256)
    except (ValueError,OSError) as exc:raise SystemExit(str(exc))
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['passed'] else 1)
