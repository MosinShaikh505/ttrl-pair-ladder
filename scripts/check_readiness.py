"""Read-only local release checks. Does not connect exchanges or enable trading."""
import argparse
import importlib.metadata
import json
import sqlite3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.deployment import DeploymentLicense
from backend.operator_auth import OperatorAuth
from backend.recovery import verify_database


def inspect(db_path=None):
    checks = []
    def check(name, operation):
        try:
            operation()
            checks.append(dict(name=name, passed=True))
        except Exception as exc:
            checks.append(dict(name=name, passed=False, error=str(exc)))
    check('owner_deployment_license', lambda: DeploymentLicense.from_env().check())
    check('operator_credentials', lambda: OperatorAuth.from_env().configuration())
    for dependency in ('cryptography', 'websockets'):
        check('dependency_' + dependency, lambda name=dependency: importlib.metadata.version(name))
    root=Path(__file__).resolve().parent.parent
    for filename in ('dist/client/index.html', 'dist/server/index.js', 'dist/.openai/hosting.json'):
        def exists(name=filename):
            if not (root/name).is_file():raise ValueError('Required build output missing')
        check(filename, exists)
    if db_path:
        def database():
            # Read-only, WAL-aware connection: never create or mutate a missing DB.
            uri=Path(db_path).resolve(strict=True).as_uri()+'?mode=ro'
            db=sqlite3.connect(uri, uri=True)
            try:verify_database(db)
            finally:db.close()
        check('database_reconciliation', database)
    return dict(local_checks_passed=all(x['passed'] for x in checks), checks=checks,
        execution='DEMO_ONLY', production_ready=False,
        external_gates=['Owner-controlled TLS/mTLS deployment and firewall validation',
            'Sustained authorized exchange observation and raw-feed recovery evidence',
            'Live signer/order lifecycle and venue balance/settlement reconciliation',
            'Independent model evaluation and strategy calibration',
            'Native signed platform builds and device testing',
            'Owner-hosted authority or hardware-backed keys for stronger clone resistance'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--db')
    result=inspect(parser.parse_args().db)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result['local_checks_passed'] else 1)
