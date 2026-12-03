"""Read-only local setup diagnostics. No activation, sockets, DB writes or secret export."""
from __future__ import annotations
import argparse
import importlib
import json
import os
from pathlib import Path
import sys
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

class Assets(HTMLParser):
    def __init__(self):
        super().__init__(); self.refs=[]; self.scripts=0
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag == 'script' and attrs.get('src'):
            self.refs.append(attrs['src']); self.scripts+=1
        if tag == 'link' and attrs.get('rel') in ('stylesheet','modulepreload') and attrs.get('href'):
            self.refs.append(attrs['href'])

def frontend_valid(root):
    client=(root/'dist/client').resolve()
    index=client/'index.html'
    if not index.is_file() or index.stat().st_size>1024*1024: return False
    parser=Assets(); parser.feed(index.read_text(encoding='utf-8'))
    if parser.scripts<1: return False
    for ref in parser.refs:
        u=urlsplit(ref)
        if u.scheme or u.netloc or u.query or u.fragment: return False
        path=unquote(u.path)
        if '\\' in path or not path or '\x00' in path: return False
        target=(client/path.lstrip('/')).resolve()
        if not target.is_relative_to(client) or not target.is_file(): return False
    return True

def report(root=ROOT):
    """Return fixed, redacted findings; exception text and file contents never enter output."""
    from backend.access import strict_json, unb64
    from backend.deployment import DeploymentLicense
    from backend.operator_auth import OperatorAuth
    findings=[]
    def add(name, ok, action, optional=False):
        findings.append(dict(check=name,status='PASS' if ok else ('WARN' if optional else 'BLOCKED'),
                             next_step='None' if ok else action))
    add('python',sys.version_info >= (3,11),'Install Python 3.11+ with the Windows launcher when using the EXE.')
    for name,module,action,optional in [
        ('signature_dependency','cryptography.hazmat.primitives.asymmetric.ed25519','Install requirements-authority.txt using your Python environment.',False),
        ('streaming_dependency','websockets','Install requirements-streaming.txt before using streaming research.',True)]:
        try: importlib.import_module(module); ok=True
        except Exception: ok=False
        add(name,ok,action,optional)
    try: frontend=frontend_valid(root)
    except Exception: frontend=False
    add('compiled_frontend',frontend,'Rebuild with npm ci and npm run build before owner activation.')
    try:
        pin=root/'config/owner-public-key.json'
        if pin.stat().st_size>16384: raise ValueError()
        data=strict_json(pin.read_bytes())
        pinned=data.get('schema')==1 and len(unb64(data.get('public_key')))==32
    except Exception: pinned=False
    add('owner_public_root',pinned,'Owner must pin the genuine public root using docs/OWNER_SECURITY.md. Never generate a substitute activation.')
    for name,var,action in [
        ('trust_file','TTRL_TRUST_FILE','Set TTRL_TRUST_FILE to the external owner trust policy.'),
        ('deployment_license_file','TTRL_DEPLOYMENT_LICENSE','Obtain the owner-signed DEMO license for this exact release and set TTRL_DEPLOYMENT_LICENSE.'),
        ('installation_key_file','TTRL_INSTALLATION_KEY','Set TTRL_INSTALLATION_KEY to the registered external installation key.'),
        ('operator_file','TTRL_OPERATOR_FILE','Provision the operator account using docs/SETUP_CHECK.md and set TTRL_OPERATOR_FILE.')]:
        try:
            path=Path(os.environ.get(var,''))
            ok=bool(os.environ.get(var)) and path.is_file()
            # Private configuration belongs outside the distributed source tree.
            external=ok and not path.resolve().is_relative_to(root.resolve())
        except Exception: ok=external=False
        add(name,ok,action)
        if ok: add(name+'_external',external,'Move activation/operator configuration outside the distributed source tree and update its environment variable.')
    try: DeploymentLicense.from_env().check(); licensed=True
    except Exception: licensed=False
    add('owner_license_verification',licensed,'Owner must review expiry, registered installation, trust epoch, revocation and exact release digest; reissue only after review.')
    try: OperatorAuth.from_env().configuration(); operator=True
    except Exception: operator=False
    add('operator_configuration',operator,'Provision a valid operator account; on POSIX use private file permissions. Never include its contents in a support report.')
    blocked=sum(x['status']=='BLOCKED' for x in findings)
    return dict(schema=1,profile='local-desktop-paper',ready_for_local_startup_checks=blocked==0,
                blocked_checks=blocked,checks=findings,live_execution=False,
                limitations=['Offline configuration snapshot only; the server rechecks authorization at startup and on requests.',
                             'No socket, database, Windows runtime, Android/iOS device or remote HTTPS/mTLS connectivity test was performed.',
                             'No configuration, license, password, API key, installation ID, private path or exception detail is exported.'])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--json',action='store_true',help='Print redacted support JSON to stdout');a=p.parse_args()
    result=report()
    if a.json: print(json.dumps(result,indent=2))
    else:
        print('TTRL offline setup check — local paper backend only')
        for x in result['checks']:
            print(x['status']+'  '+x['check'])
            if x['status']!='PASS': print('  Next: '+x['next_step'])
        print('Result: '+('Configuration checks passed; server authorization still applies.' if result['ready_for_local_startup_checks'] else str(result['blocked_checks'])+' blocker(s). Startup remains locked.'))
        print('This does not certify network, database or device readiness. No changes made.')
    return 0 if result['ready_for_local_startup_checks'] else 2
if __name__=='__main__': raise SystemExit(main())
