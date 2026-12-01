import hashlib,json,tempfile,unittest
from pathlib import Path
from scripts.buyer_verify import verify_source
class BuyerIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);(self.root/'evidence').mkdir();(self.root/'backend').mkdir();(self.root/'backend/main.py').write_text('safe')
        self.path=self.root/'evidence/source-checksums.json';self.entries={'backend/main.py':hashlib.sha256(b'safe').hexdigest()};self.write()
    def tearDown(self):self.temp.cleanup()
    def write(self):self.path.write_text(json.dumps(self.entries))
    def test_matching_source_and_independent_pin(self):
        pin=hashlib.sha256(self.path.read_bytes()).hexdigest();self.assertTrue(verify_source(self.root,pin)['independently_pinned']);self.assertFalse(verify_source(self.root)['independently_pinned'])
    def test_modified_and_missing_file(self):
        (self.root/'backend/main.py').write_text('tampered')
        with self.assertRaisesRegex(ValueError,'Source mismatch'):verify_source(self.root)
        (self.root/'backend/main.py').unlink()
        with self.assertRaises(ValueError):verify_source(self.root)
    def test_extra_runtime_file(self):
        (self.root/'backend/injected.py').write_text('bad')
        with self.assertRaisesRegex(ValueError,'Unmanifested'):verify_source(self.root)
    def test_parent_traversal_and_absolute_paths(self):
        for name in ['../outside','/tmp/outside','backend/../other','backend\\other']:
            self.entries={name:'a'*64};self.write()
            with self.assertRaises(ValueError):verify_source(self.root)
    def test_symlink_rejected(self):
        (self.root/'backend/main.py').unlink();(self.root/'backend/main.py').symlink_to(self.path)
        with self.assertRaisesRegex(ValueError,'Symlink'):verify_source(self.root)
    def test_pin_mismatch(self):
        with self.assertRaisesRegex(ValueError,'pin mismatch'):verify_source(self.root,'0'*64)
    def test_duplicate_manifest_key(self):
        self.path.write_text('{"same":"a","same":"b"}')
        with self.assertRaisesRegex(ValueError,'Duplicate'):verify_source(self.root)
    def test_root_build_inputs_change_code_fingerprint(self):
        for name in ('index.html','.openai/hosting.json'):
            p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('before');self.entries[name]=hashlib.sha256(b'before').hexdigest();self.write();before=verify_source(self.root)['code_bundle_sha256']
            p.write_text('after');self.entries[name]=hashlib.sha256(b'after').hexdigest();self.write();self.assertNotEqual(before,verify_source(self.root)['code_bundle_sha256'])
