import hashlib,json,tempfile,unittest,os
from pathlib import Path
from unittest.mock import patch
from scripts.clean_source_verify import copy_release,dependency_digest,isolated_env
class CleanSourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.src=self.root/'src';self.src.mkdir();(self.src/'evidence').mkdir();(self.src/'backend').mkdir();(self.src/'backend/a.py').write_text('verified');self.entries={'backend/a.py':hashlib.sha256(b'verified').hexdigest()};self.dest=self.root/'stage'
    def tearDown(self):self.tmp.cleanup()
    def pin(self):
        raw=json.dumps(self.entries).encode();(self.src/'evidence/source-checksums.json').write_bytes(raw);return hashlib.sha256(raw).hexdigest()
    def test_copies_only_manifested_source(self):
        (self.src/'untracked-secret.txt').write_text('not shipped');pin=self.pin();result=copy_release(self.src,self.dest,pin);self.assertEqual(result['files'],2);self.assertFalse((self.dest/'untracked-secret.txt').exists())
    def test_wrong_pin_creates_no_stage(self):
        self.pin()
        with self.assertRaises(ValueError):copy_release(self.src,self.dest,'0'*64)
        self.assertFalse(self.dest.exists())
    def test_existing_destination_refused(self):
        pin=self.pin();self.dest.mkdir()
        with self.assertRaises(ValueError):copy_release(self.src,self.dest,pin)
    def test_modified_source_rejected(self):
        pin=self.pin();(self.src/'backend/a.py').write_text('modified')
        with self.assertRaises(ValueError):copy_release(self.src,self.dest,pin)
    def test_private_artifacts_refused(self):
        for name in ('owner.pem','secrets/client.json','data/live.sqlite','example.license'):
            path=self.src/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('private');self.entries[name]=hashlib.sha256(b'private').hexdigest()
            with self.assertRaises(ValueError):copy_release(self.src,self.dest,self.pin())
            self.entries.pop(name);path.unlink()
    def test_private_key_content_refused(self):
        raw=b'-----BEGIN '+b'PRIVATE KEY-----';(self.src/'backend/a.py').write_bytes(raw);self.entries['backend/a.py']=hashlib.sha256(raw).hexdigest()
        with self.assertRaises(ValueError):copy_release(self.src,self.dest,self.pin())
    def test_dependency_escape_refused(self):
        deps=self.root/'deps';deps.mkdir();(deps/'escape').symlink_to(self.src/'backend/a.py')
        with self.assertRaises(ValueError):dependency_digest(deps)
    def test_dependency_content_changes_digest(self):
        deps=self.root/'deps';deps.mkdir();p=deps/'package.js';p.write_text('one');a=dependency_digest(deps);p.write_text('two');self.assertNotEqual(a,dependency_digest(deps))
    def test_credentials_and_python_injection_not_inherited(self):
        with patch.dict(os.environ,{'TTRL_TRUST_FILE':'secret','OPENAI_API_KEY':'secret','PYTHONPATH':'bad','NODE_OPTIONS':'bad'}):
            env=isolated_env();self.assertNotIn('TTRL_TRUST_FILE',env);self.assertNotIn('OPENAI_API_KEY',env);self.assertNotIn('PYTHONPATH',env);self.assertNotIn('NODE_OPTIONS',env)
    def test_size_bounds_before_staging(self):
        pin=self.pin()
        with patch('scripts.clean_source_verify.MAX_FILE',4):
            with self.assertRaises(ValueError):copy_release(self.src,self.dest,pin)
        self.assertFalse(self.dest.exists())
