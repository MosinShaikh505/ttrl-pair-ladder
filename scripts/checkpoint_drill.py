"""Disposable-key backup -> owner signature -> pinned verification -> guarded restore proof."""
import hashlib
import json
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from backend.access import b64
from backend.audit_checkpoint import sign_checkpoint,verify_checkpoint
from backend.engine import Engine
from backend.recovery import create_backup,restore_backup


def drill():
    with tempfile.TemporaryDirectory(prefix='ttrl-checkpoint-drill-') as directory:
        root=Path(directory);password='disposable-backup-passphrase';key_password='disposable-owner-passphrase'
        engine=Engine(root/'source.sqlite')
        try:
            engine.command('drill-checkpoint-buy',dict(action='order',asset='BTC',side='UP',qty=5,limit=.99))
            engine.command('drill-checkpoint-run',dict(action='run'))
            before=engine.snapshot();archive=root/'original.ttrlbackup';create_backup(root/'source.sqlite',archive,password)
            key=Ed25519PrivateKey.generate();private=root/'owner.pem';private.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(key_password.encode())));private.chmod(0o600)
            public=root/'owner-public.json';public.write_text(json.dumps(dict(schema=1,public_key=b64(key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)))))
            first=sign_checkpoint(archive,password,private,key_password,public);first_path=root/'first.checkpoint';first_path.write_bytes(first)
            second=sign_checkpoint(archive,password,private,key_password,public,previous=first);second_path=root/'second.checkpoint';second_path.write_bytes(second);latest=hashlib.sha256(second).hexdigest()
            verification=verify_checkpoint(archive,second_path,public,minimum_sequence=2,expected_sha256=latest,previous=first_path)
            rollback=False
            try:verify_checkpoint(archive,first_path,public,expected_sha256=latest)
            except ValueError:rollback=True
            modified=root/'changed.ttrlbackup';data=archive.read_bytes();modified.write_bytes(data[:-1]+bytes([data[-1]^1]));tamper=False
            try:verify_checkpoint(modified,second_path,public,expected_sha256=latest)
            except ValueError:tamper=True
            destination=root/'restored.sqlite';restore=restore_backup(archive,destination,password,second_path,public,minimum_sequence=2,expected_sha256=latest)
            restored=Engine(destination)
            try:
                assert restored.s['cash']==engine.s['cash'] and restored.audit()==engine.audit() and not restored.s['running']
            finally:restored.close()
            assert rollback and tamper and before['cash']==engine.snapshot()['cash']
            return dict(test_only=True,authority='Disposable offline Ed25519 key, discarded after drill',
                verification=verification,rollback_rejected=rollback,archive_tamper_rejected=tamper,
                guarded_restore_verified=restore['checkpoint']['valid'],restored_strategy_paused=True,
                original_account_unchanged=True,source_running_before_backup=before['running'],owner_production_key_provisioned=False,
                off_host_storage_configured=False,real_orders_sent=0,ci_run=False)
        finally:engine.close()


if __name__=='__main__':print(json.dumps(drill(),indent=2))
