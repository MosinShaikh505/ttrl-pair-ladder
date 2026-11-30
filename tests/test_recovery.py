import json,os,sqlite3,tempfile,unittest
from pathlib import Path
from backend.engine import Engine
from backend.research import ResearchService
from backend.access import AccessPolicy
from backend.recovery import create_backup,restore_backup,verify_backup,verify_database

PASSWORD='temporary-drill-passphrase-only'
class RecoveryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.source=self.root/'source.db';self.engine=Engine(self.source);self.backup=self.root/'archive.ttrlbackup';self.restored=self.root/'restored.db'
 def tearDown(self):
  if self.engine:self.engine.close()
  self.tmp.cleanup()
 def seal(self):return create_backup(self.source,self.backup,PASSWORD)
 def test_wal_backup_restores_account_journal_and_idempotency(self):
  command=dict(action='order',asset='BTC',side='UP',qty=12,limit=.55);response=self.engine.command('backup-order-01',command);self.engine.command('backup-run-01',dict(action='run'));self.engine.advance(60,True)
  before=dict(cash=self.engine.s['cash'],tick=self.engine.s['tick'],fills=self.engine.s['fill_count']);proof=self.seal()['verification'];self.assertTrue(self.engine.s['running']);self.assertTrue(proof['valid'])
  restore_backup(self.backup,self.restored,PASSWORD);restored=Engine(self.restored)
  try:
   self.assertFalse(restored.s['running']);self.assertEqual(before,dict(cash=restored.s['cash'],tick=restored.s['tick'],fills=restored.s['fill_count']));self.assertEqual(restored.audit(),self.engine.audit());self.assertEqual(restored.command('backup-order-01',command),response);self.assertEqual(restored.s['fill_count'],before['fills'])
  finally:restored.close()
 def test_all_sessions_verified(self):
  self.engine.command('backup-old-order',dict(action='order',asset='BTC',side='UP',qty=5,limit=.6));self.engine.command('backup-new-session',dict(action='new_session'));proof=self.seal()['verification'];self.assertEqual(proof['sessions'],2);self.assertGreater(proof['journal_events'],0);self.assertEqual(verify_backup(self.backup,PASSWORD),proof)
 def test_research_records_preserved(self):
  ResearchService(self.engine,AccessPolicy());self.engine.db.execute("INSERT INTO research_observations(account_id,device_id,grant_id,received_at,payload) VALUES('a','d','g',1,'{}')");self.engine.db.commit();self.seal();restore_backup(self.backup,self.restored,PASSWORD)
  with sqlite3.connect(self.restored) as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM research_observations').fetchone()[0],1)
 def test_ciphertext_and_restrictive_mode(self):
  result=self.seal();raw=self.backup.read_bytes();self.assertEqual(result['encryption'],'AES-256-GCM / scrypt N=32768 r=8 p=1');self.assertNotIn(b'SQLite format 3',raw);self.assertNotIn(self.engine.s['id'].encode(),raw)
  if os.name=='posix':self.assertEqual(self.backup.stat().st_mode&0o777,0o600)
 def test_wrong_password_leaves_no_restore(self):
  self.seal()
  with self.assertRaises(ValueError):restore_backup(self.backup,self.restored,'incorrect-password-long-enough')
  self.assertFalse(self.restored.exists())
 def test_modified_ciphertext_rejected(self):
  self.seal();raw=bytearray(self.backup.read_bytes());raw[-1]^=1;self.backup.write_bytes(raw)
  with self.assertRaises(ValueError):verify_backup(self.backup,PASSWORD)
 def test_short_passphrase_refused(self):
  with self.assertRaises(ValueError):create_backup(self.source,self.backup,'short')
  self.assertFalse(self.backup.exists())
 def test_existing_backup_not_overwritten(self):
  self.backup.write_bytes(b'preserve')
  with self.assertRaises(FileExistsError):self.seal()
  self.assertEqual(self.backup.read_bytes(),b'preserve')
 def test_existing_restore_not_overwritten(self):
  self.seal();self.restored.write_bytes(b'preserve')
  with self.assertRaises(FileExistsError):restore_backup(self.backup,self.restored,PASSWORD)
  self.assertEqual(self.restored.read_bytes(),b'preserve')
 def test_sidecar_destination_refused(self):
  self.seal();Path(str(self.restored)+'-wal').write_bytes(b'wal')
  with self.assertRaises(FileExistsError):restore_backup(self.backup,self.restored,PASSWORD)
 def test_missing_source_not_created(self):
  missing=self.root/'missing.db'
  with self.assertRaises(FileNotFoundError):create_backup(missing,self.backup,PASSWORD)
  self.assertFalse(missing.exists())
 def test_old_session_tamper_refuses_backup_and_startup(self):
  self.engine.command('backup-old-order',dict(action='order',asset='BTC',side='UP',qty=5,limit=.6));old=self.engine.s['id'];self.engine.command('backup-new-session',dict(action='new_session'))
  self.engine.db.execute("UPDATE events SET payload='{}' WHERE session=?",(old,));self.engine.db.commit()
  with self.assertRaises(ValueError):self.seal()
  self.assertFalse(self.backup.exists());self.engine.close();self.engine=None
  with self.assertRaises(ValueError):Engine(self.source)
 def test_invalid_persisted_cash_refuses_startup(self):
  s=dict(self.engine.s);s['cash']='NaN';self.engine.db.execute('UPDATE sessions SET state=?',(json.dumps(s),));self.engine.db.commit();self.engine.close();self.engine=None
  with self.assertRaises(ValueError):Engine(self.source)
 def test_kill_flag_remains_after_restore(self):
  self.engine.command('backup-kill-01',dict(action='kill'));self.seal();restore_backup(self.backup,self.restored,PASSWORD);restored=Engine(self.restored)
  try:self.assertTrue(restored.s['killed']);self.assertFalse(restored.s['running'])
  finally:restored.close()
 def test_unrelated_database_refused(self):
  other=self.root/'unrelated.db'
  with sqlite3.connect(other) as db:db.execute('CREATE TABLE unrelated(id)')
  with self.assertRaises(ValueError):create_backup(other,self.backup,PASSWORD)
 def test_temporary_files_cleaned(self):
  self.seal();restore_backup(self.backup,self.restored,PASSWORD);self.assertFalse(list(self.root.glob('.ttrl-*')))
