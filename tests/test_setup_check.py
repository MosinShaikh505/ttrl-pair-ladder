import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from scripts.setup_check import frontend_valid, report
from tests.deployment_fixture import DeploymentFixture
from backend.operator_auth import OperatorAuth,credential

class SetupCheckTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/'source';self.root.mkdir()
        client=self.root/'dist/client';client.mkdir(parents=True)
        (client/'index.html').write_text('<script src="/assets/app.js"></script><link rel="stylesheet" href="/assets/app.css">')
        (client/'assets').mkdir();(client/'assets/app.js').write_text('demo');(client/'assets/app.css').write_text('body{}')
        pin=self.root/'config';pin.mkdir();(pin/'owner-public-key.json').write_text('{"schema":1,"public_key":null}')
    def test_unprovisioned_reports_all_blockers_without_creating_files(self):
        before={p.relative_to(self.root):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        with patch.dict(os.environ,{},clear=True):r=report(self.root)
        self.assertFalse(r['ready_for_local_startup_checks']);self.assertFalse(r['live_execution'])
        blocked={x['check'] for x in r['checks'] if x['status']=='BLOCKED'}
        self.assertTrue({'owner_public_root','trust_file','deployment_license_file','installation_key_file','operator_file','owner_license_verification','operator_configuration'}<=blocked)
        self.assertEqual(before,{p.relative_to(self.root):p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
    def test_real_fixture_approval_and_operator_are_checked_read_only(self):
        f=DeploymentFixture(Path(self.temp.name)/'activation')
        (self.root/'config/owner-public-key.json').write_bytes(f.pin_path.read_bytes())
        account=Path(self.temp.name)/'external-account.json';account.write_text(json.dumps(credential('disposable-test-password')));account.chmod(0o600)
        env=dict(TTRL_TRUST_FILE=str(f.authority.path),TTRL_DEPLOYMENT_LICENSE=str(f.license_path),TTRL_INSTALLATION_KEY=str(f.path),TTRL_OPERATOR_FILE=str(account))
        before={p:p.read_bytes() for p in Path(self.temp.name).rglob('*') if p.is_file()}
        with patch.dict(os.environ,env,clear=True),patch('backend.deployment.DeploymentLicense.from_env',return_value=f.policy):
            r=report(self.root)
        self.assertTrue(r['ready_for_local_startup_checks']);self.assertEqual(before,{p:p.read_bytes() for p in Path(self.temp.name).rglob('*') if p.is_file()})
        f.issue(expires_at=1)
        with patch.dict(os.environ,env,clear=True),patch('backend.deployment.DeploymentLicense.from_env',return_value=f.policy):self.assertFalse(report(self.root)['ready_for_local_startup_checks'])
    def test_no_private_values_or_exception_details_exported(self):
        sentinel='SECRET-SENTINEL-PATH-AND-EXCEPTION'
        with patch.dict(os.environ,{'TTRL_OPERATOR_FILE':'/'+sentinel},clear=True),patch('backend.deployment.DeploymentLicense.from_env',side_effect=RuntimeError(sentinel)),patch.object(OperatorAuth,'configuration',side_effect=RuntimeError(sentinel)):
            encoded=json.dumps(report(self.root))
        self.assertNotIn(sentinel,encoded)
    def test_internal_operator_config_blocks_support_readiness(self):
        account=self.root/'private.json';account.write_text('{}')
        with patch.dict(os.environ,{'TTRL_OPERATOR_FILE':str(account)},clear=True):r=report(self.root)
        self.assertEqual(next(x for x in r['checks'] if x['check']=='operator_file_external')['status'],'BLOCKED')
    def test_missing_traversal_external_and_encoded_asset_references_blocked(self):
        index=self.root/'dist/client/index.html'
        for url in ['/missing.js','https://elsewhere.invalid/app.js','/%2e%2e/secret.js','/assets%5capp.js','/assets/app.js?other=1']:
            index.write_text('<script src="'+url+'"></script>');self.assertFalse(frontend_valid(self.root),url)
        index.write_text('<html>no compiled script</html>');self.assertFalse(frontend_valid(self.root))
    def test_symlink_outside_frontend_blocked(self):
        outside=self.root/'outside.js';outside.write_text('outside')
        target=self.root/'dist/client/assets/app.js';target.unlink();target.symlink_to(outside)
        self.assertFalse(frontend_valid(self.root))
    def test_cli_json_is_redacted_and_has_nonzero_locked_exit(self):
        result=subprocess.run([sys.executable,'scripts/setup_check.py','--json'],env={k:v for k,v in os.environ.items() if not k.startswith('TTRL_')},capture_output=True,text=True)
        self.assertEqual(result.returncode,2,result.stderr);data=json.loads(result.stdout)
        self.assertFalse(data['ready_for_local_startup_checks']);self.assertFalse(data['live_execution'])
