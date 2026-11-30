import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backend.access import AccessDenied
from backend.engine import Engine
from backend.evaluation_store import EvaluationStore,verify_archived_reports
from backend.strategy_evaluation import evaluate
from backend.strategy_lab import synthetic
from backend.recovery import create_backup,restore_backup
from tests.authority_fixture import AuthorityFixture


class EvaluationStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.a=AuthorityFixture(self.tmp.name);self.e=Engine(self.root/'source.sqlite');self.store=EvaluationStore(self.e,self.a.policy)
        self.permit=self.a.grant(scopes=['binance.candles','research.evaluate'],symbols=['SOLUSDT'])
        self.report=dict(symbol='SOLUSDT',interval='5m',source='mocked',received_at=1,provenance='MOCKED CANDLES',**evaluate(synthetic('SOL')))
        self.saved=self.store.save(self.a.client_key,self.permit,self.report);self.id=self.saved['recording']['id']

    def tearDown(self):
        if self.e:self.e.close()
        self.tmp.cleanup()

    def test_save_load_and_reproduce_preserve_account(self):
        before=self.e.snapshot();loaded=self.store.load(self.a.client_key,self.permit,'SOLUSDT',self.id)
        self.assertEqual(loaded,self.saved);self.assertTrue(self.store.reproduce(self.a.client_key,self.permit,'SOLUSDT',self.id)['verified'])
        self.assertEqual(self.e.snapshot()['audit'],before['audit']);self.assertEqual(self.e.snapshot()['cash'],before['cash'])

    def test_identical_dataset_and_runtime_deduplicate(self):
        report=copy.deepcopy(self.report);report['received_at']=999
        repeated=self.store.save(self.a.client_key,self.permit,report)
        self.assertEqual(repeated,self.saved);self.assertEqual(verify_archived_reports(self.e.db)['reports'],1)

    def test_checksum_tamper_blocks_load_and_restart(self):
        self.e.db.execute("UPDATE research_evaluations SET report_sha=? WHERE id=?",('f'*64,self.id));self.e.db.commit()
        with self.assertRaises(ValueError):self.store.load(self.a.client_key,self.permit,'SOLUSDT',self.id)
        self.e.close();self.e=None
        with self.assertRaises(ValueError):Engine(self.root/'source.sqlite')

    def test_cross_device_and_symbol_isolation(self):
        self.e.db.execute("UPDATE research_evaluations SET device_id='other' WHERE id=?",(self.id,));self.e.db.commit()
        self.assertEqual(self.store.list(self.a.client_key,self.permit,'SOLUSDT')['reports'],[])
        with self.assertRaises(ValueError):self.store.load(self.a.client_key,self.permit,'SOLUSDT',self.id)
        with self.assertRaises(AccessDenied):self.store.list(self.a.client_key,self.permit,'XRPUSDT')

    def test_missing_scope_and_revocation_deny_archive(self):
        permit=self.a.grant(scopes=['binance.candles'],symbols=['SOLUSDT'])
        with self.assertRaises(AccessDenied):self.store.list(self.a.client_key,permit,'SOLUSDT')
        self.a.config['revoked_grants']=['test-grant-1'];self.a.save()
        with self.assertRaises(AccessDenied):self.store.load(self.a.client_key,self.permit,'SOLUSDT',self.id)

    def test_revoke_during_reproduction_hides_result(self):
        original=evaluate
        def revoke(bars):
            result=original(bars);self.a.config['revoked_grants']=['test-grant-1'];self.a.save();return result
        with patch('backend.evaluation_store.evaluate',side_effect=revoke),self.assertRaises(AccessDenied):self.store.reproduce(self.a.client_key,self.permit,'SOLUSDT',self.id)

    def test_code_change_allows_historical_view_but_refuses_exact_replay(self):
        with patch('backend.evaluation_store.fingerprint',return_value='f'*64):
            self.assertFalse(self.store.load(self.a.client_key,self.permit,'SOLUSDT',self.id)['recording']['matches_current_runtime'])
            with self.assertRaisesRegex(ValueError,'runtime changed'):self.store.reproduce(self.a.client_key,self.permit,'SOLUSDT',self.id)

    def test_storage_quota_refuses_new_snapshot_without_deleting_old(self):
        report=dict(self.report,**evaluate(synthetic('DOGE')))
        with patch('backend.evaluation_store.MAX_REPORTS',1),self.assertRaisesRegex(ValueError,'quota'):self.store.save(self.a.client_key,self.permit,report)
        self.assertEqual(len(self.store.list(self.a.client_key,self.permit,'SOLUSDT')['reports']),1)

    def test_backup_restore_keeps_report_and_replay(self):
        backup=self.root/'archive.ttrlbackup';destination=self.root/'restored.sqlite'
        create_backup(self.root/'source.sqlite',backup,'temporary-test-backup-password');restore_backup(backup,destination,'temporary-test-backup-password')
        engine=Engine(destination)
        try:
            store=EvaluationStore(engine,self.a.policy);self.assertEqual(store.load(self.a.client_key,self.permit,'SOLUSDT',self.id),self.saved)
            self.assertTrue(store.reproduce(self.a.client_key,self.permit,'SOLUSDT',self.id)['verified'])
        finally:engine.close()

    def test_corrupt_report_cannot_be_used_as_duplicate(self):
        self.e.db.execute("UPDATE research_evaluations SET report='{}' WHERE id=?",(self.id,));self.e.db.commit()
        with self.assertRaises(ValueError):self.store.save(self.a.client_key,self.permit,self.report)

    def test_untrusted_report_payload_scope_is_rejected(self):
        report=copy.deepcopy(self.report);report['dataset_sha256']='f'*64
        with self.assertRaises(ValueError):self.store.save(self.a.client_key,self.permit,report)

    def test_bad_archive_ids_refused(self):
        with self.assertRaises(ValueError):self.store.load(self.a.client_key,self.permit,'SOLUSDT','../file')

    def test_export_reproduces_offline_and_rejects_replacement_digest(self):
        import json
        from scripts.reproduce_evaluation import verify_export
        path=self.root/'export.json';path.write_text(json.dumps(self.saved,indent=2))
        self.assertTrue(verify_export(path,self.saved['recording']['report_sha256'])['verified'])
        with self.assertRaises(ValueError):verify_export(path,'f'*64)
