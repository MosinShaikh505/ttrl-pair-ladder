import hashlib
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from backend.access import b64,canonical
from backend.audit_checkpoint import sign_checkpoint,verify_checkpoint,verify_checkpoint_bytes,signed_claims,DOMAIN
from backend.engine import Engine
from backend.recovery import create_backup,restore_backup

PASSWORD='temporary-backup-password'
KEY_PASSWORD='temporary-owner-key-password'


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.e=Engine(self.root/'source.sqlite')
        self.e.command('checkpoint-order-1',dict(action='order',asset='BTC',side='UP',qty=5,limit=.99))
        self.e.command('checkpoint-run-1',dict(action='run'))
        self.archive=self.root/'first.ttrlbackup';create_backup(self.root/'source.sqlite',self.archive,PASSWORD)
        self.key=Ed25519PrivateKey.generate();self.private=self.root/'owner.pem';self.private.write_bytes(self.key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(KEY_PASSWORD.encode())));self.private.chmod(0o600)
        self.public=self.root/'owner-public.json';self.public.write_text(json.dumps(dict(schema=1,public_key=b64(self.key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)))))
        self.receipt=sign_checkpoint(self.archive,PASSWORD,self.private,KEY_PASSWORD,self.public);self.path=self.root/'first.checkpoint';self.path.write_bytes(self.receipt)

    def tearDown(self):
        self.e.close();self.tmp.cleanup()

    def sign(self,archive=None,previous=None,**kwargs):
        return sign_checkpoint(archive or self.archive,PASSWORD,self.private,KEY_PASSWORD,self.public,previous,**kwargs)

    def verify(self,**kwargs):return verify_checkpoint(self.archive,self.path,self.public,**kwargs)

    def test_public_verification_needs_no_secret_or_backup_password(self):
        self.private.unlink();result=self.verify();self.assertTrue(result['valid']);self.assertEqual(result['sequence'],1)
        self.assertNotIn(PASSWORD,self.receipt.decode());self.assertNotIn(KEY_PASSWORD,self.receipt.decode())

    def test_archive_and_receipt_edits_denied(self):
        original=self.archive.read_bytes();self.archive.write_bytes(original[:-1]+bytes([original[-1]^1]))
        with self.assertRaisesRegex(ValueError,'Archive'):self.verify()
        self.archive.write_bytes(original);value=json.loads(self.receipt);value['payload']['sessions']=99;self.path.write_bytes(canonical(value))
        with self.assertRaisesRegex(ValueError,'signature'):self.verify()

    def test_untrusted_self_asserted_owner_key_refused(self):
        other=Ed25519PrivateKey.generate();value=json.loads(self.receipt);value['signature']=b64(other.sign(DOMAIN+canonical(value['payload'])));self.path.write_bytes(canonical(value))
        with self.assertRaises(ValueError):self.verify()

    def test_distinct_signing_domain_refused(self):
        value=json.loads(self.receipt);value['signature']=b64(self.key.sign(b'TTRL-RESEARCH-GRANT-v1\0'+canonical(value['payload'])));self.path.write_bytes(canonical(value))
        with self.assertRaises(ValueError):self.verify()

    def test_rollback_rejected_by_external_latest_digest(self):
        second=self.sign(previous=self.receipt);second_path=self.root/'second.checkpoint';second_path.write_bytes(second)
        latest=hashlib.sha256(second).hexdigest()
        with self.assertRaises(ValueError):self.verify(expected_sha256=latest)
        result=verify_checkpoint(self.archive,second_path,self.public,minimum_sequence=2,expected_sha256=latest,previous=self.path)
        self.assertTrue(result['previous_link_checked']);self.assertTrue(result['latest_digest_pinned'])

    def test_sequence_minimum_requires_correct_stream(self):
        second=self.sign(previous=self.receipt);path=self.root/'second.checkpoint';path.write_bytes(second);stream=json.loads(second)['payload']['stream_id']
        with self.assertRaisesRegex(ValueError,'sequence'):self.verify(minimum_sequence=2,expected_stream_id=stream)
        self.assertTrue(verify_checkpoint(self.archive,path,self.public,minimum_sequence=2,expected_stream_id=stream)['valid'])
        with self.assertRaises(ValueError):verify_checkpoint(self.archive,path,self.public,minimum_sequence=2)
        with self.assertRaises(ValueError):verify_checkpoint(self.archive,path,self.public,expected_stream_id='f'*32)

    def test_previous_link_cannot_be_substituted(self):
        second=self.sign(previous=self.receipt);other=self.sign();other_path=self.root/'other.checkpoint';other_path.write_bytes(other)
        with self.assertRaisesRegex(ValueError,'Previous'):
            verify_checkpoint_bytes(self.archive.read_bytes(),second,self.public,previous=other)

    def test_signed_restore_and_paused_startup(self):
        restored=self.root/'restored.sqlite';digest=hashlib.sha256(self.receipt).hexdigest()
        result=restore_backup(self.archive,restored,PASSWORD,self.path,self.public,expected_sha256=digest)
        self.assertTrue(result['checkpoint']['valid']);engine=Engine(restored)
        try:self.assertFalse(engine.s['running']);self.assertEqual(engine.s['cash'],self.e.s['cash'])
        finally:engine.close()

    def test_failed_signature_or_latest_pin_publishes_no_restore(self):
        destination=self.root/'denied.sqlite'
        with self.assertRaises(ValueError):restore_backup(self.archive,destination,PASSWORD,self.path,self.public,expected_sha256='f'*64)
        self.assertFalse(destination.exists())

    def test_wrong_password_never_signed(self):
        with self.assertRaises(ValueError):sign_checkpoint(self.archive,'wrong-password-long-enough',self.private,KEY_PASSWORD,self.public)
        with self.assertRaises(ValueError):sign_checkpoint(self.archive,PASSWORD,self.private,'wrong-owner-password',self.public)

    def test_corrupted_archive_not_signed(self):
        raw=self.archive.read_bytes();self.archive.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        with self.assertRaises(ValueError):self.sign()

    def test_owner_key_permissions_fail_closed(self):
        if os.name!='posix':self.skipTest('POSIX permissions')
        self.private.chmod(0o644)
        with self.assertRaisesRegex(ValueError,'permissions'):self.sign()

    def test_unprovisioned_default_owner_root_fails(self):
        with self.assertRaises((ValueError,OSError)):verify_checkpoint(self.archive,self.path)

    def test_noncanonical_or_duplicate_receipt_refused(self):
        self.path.write_bytes(self.receipt+b'\n')
        with self.assertRaises(ValueError):self.verify()
        self.path.write_bytes(b'{"payload":{},"payload":{},"signature":"a"}')
        with self.assertRaises(ValueError):self.verify()

    def test_oversized_receipt_or_bad_numeric_guard_refused(self):
        with self.assertRaises(ValueError):verify_checkpoint_bytes(self.archive.read_bytes(),b' '*16385,self.public)
        with self.assertRaises(ValueError):self.verify(minimum_sequence=True)

    def test_clock_regression_and_future_receipts_refused(self):
        with self.assertRaises(ValueError):self.sign(previous=self.receipt,clock=lambda:time.time()-60)
        with self.assertRaises(ValueError):signed_claims(self.receipt,self.public,clock=lambda:0)

    def test_changed_database_and_reencrypted_backup_mismatch_original(self):
        self.e.command('checkpoint-pause-1',dict(action='pause'));self.e.command('checkpoint-step-1',dict(action='step',count=30));changed=self.root/'changed.ttrlbackup';create_backup(self.root/'source.sqlite',changed,PASSWORD)
        with self.assertRaises(ValueError):verify_checkpoint(changed,self.path,self.public)

    def test_signed_restore_guards_are_not_silently_ignored(self):
        with self.assertRaisesRegex(ValueError,'Checkpoint file required'):
            restore_backup(self.archive,self.root/'bad.sqlite',PASSWORD,expected_sha256='f'*64)

    def test_consistently_rewritten_local_journal_cannot_replace_pinned_archive(self):
        # A local administrator rewrites state AND history consistently, bypassing local hashes.
        old=self.e.s;fresh=self.e.fresh();fresh['id']=old['id'];fresh['created']=old['created']
        self.e.db.execute('DELETE FROM commands');self.e.db.execute('DELETE FROM events');self.e.s=fresh;self.e._persist()
        rewritten=self.root/'rewritten.ttrlbackup';proof=create_backup(self.root/'source.sqlite',rewritten,PASSWORD)
        self.assertTrue(proof['verification']['valid']);self.assertEqual(proof['verification']['journal_events'],0)
        with self.assertRaisesRegex(ValueError,'Archive'):
            verify_checkpoint(rewritten,self.path,self.public,expected_sha256=hashlib.sha256(self.receipt).hexdigest())
