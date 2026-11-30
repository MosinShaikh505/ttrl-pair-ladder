import copy
import hashlib
import json
import tempfile
import time
import unittest
from unittest.mock import patch
from backend.access import AccessDenied, canonical
from backend.engine import Engine
from backend.market import PolymarketReader
from backend.raw_archive import RawArchive, RecordingLimit, list_runs, verify_run
from backend.research import ResearchService
from backend.streaming import StreamBooks,observe
from tests.authority_fixture import AuthorityFixture

SLUG='btc-updown-5m-test'
SCOPES=['polymarket.read','polymarket.stream','research.raw','research.replay']


class RawArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.auth=AuthorityFixture(self.tmp.name)
        self.e=Engine(self.tmp.name+'/paper.sqlite');self.service=ResearchService(self.e,self.auth.policy)
        self.permit=self.auth.grant(scopes=SCOPES);self.principal=self.auth.policy.authorize(self.auth.client_key,self.permit,'research.raw',SLUG)
        self.market=dict(id='condition-1',tokens=['1','2'],outcomes=['UP','DOWN'])
        self.now=time.time()

    def tearDown(self):
        self.e.close();self.tmp.cleanup()

    def event(self,token='1',**changes):
        result=dict(event_type='book',asset_id=token,market=self.market['id'],timestamp=str(self.now*1000),
                    bids=[dict(price='.4',size='10')],asks=[dict(price='.6',size='12')])
        result.update(changes);return result

    def record(self):
        run=self.service.raw.begin(self.principal,SLUG,self.market);book=StreamBooks(self.market)
        for i,token in enumerate(['1','2']):
            raw=json.dumps(self.event(token),indent=2);received=self.now+i*.001
            book.apply(json.loads(raw),now=received)
            self.service.raw.append(run,received,raw,book.public(now=received))
        self.service.raw.finish(run,'STOPPED');return run

    def verify(self,run):
        return verify_run(self.e,self.auth.policy,self.auth.client_key,self.permit,SLUG,run)

    def test_exact_bytes_and_two_snapshots_rebuild(self):
        before=self.e.s['cash'];run=self.record();result=self.verify(run)
        self.assertEqual(result['frames'],2);self.assertEqual(result['rebuilt_views'],1)
        self.assertEqual(result['final_books']['UP']['bids'],[[.4,10.]])
        raw=self.e.db.execute('SELECT raw FROM raw_frames WHERE run_id=? ORDER BY seq',(run,)).fetchone()[0]
        self.assertEqual(raw,json.dumps(self.event(),indent=2));self.assertEqual(self.e.s['cash'],before)
        self.assertTrue(result['verified']);self.assertEqual(result['execution'],'DISABLED')

    def test_repeat_reconstruction_identical(self):
        run=self.record();self.assertEqual(self.verify(run),self.verify(run))

    def test_frame_edit_denied(self):
        run=self.record();self.e.db.execute("UPDATE raw_frames SET raw='{}' WHERE run_id=? AND seq=1",(run,));self.e.db.commit()
        with self.assertRaisesRegex(ValueError,'checksum'):self.verify(run)

    def test_tail_deletion_denied(self):
        run=self.record();self.e.db.execute('DELETE FROM raw_frames WHERE run_id=? AND seq=2',(run,));self.e.db.commit()
        with self.assertRaisesRegex(ValueError,'count'):self.verify(run)

    def test_metadata_change_denied(self):
        run=self.record();self.e.db.execute("UPDATE raw_runs SET metadata='{}' WHERE id=?",(run,));self.e.db.commit()
        with self.assertRaisesRegex(ValueError,'metadata'):self.verify(run)

    def test_saved_view_change_denied(self):
        run=self.record();self.e.db.execute("UPDATE raw_frames SET view_sha=? WHERE run_id=? AND seq=2",('f'*64,run));self.e.db.commit()
        with self.assertRaises(ValueError):self.verify(run)

    def test_cross_account_device_and_market_isolation(self):
        run=self.record()
        self.e.db.execute("UPDATE raw_runs SET device_id='other-device' WHERE id=?",(run,));self.e.db.commit()
        with self.assertRaisesRegex(ValueError,'not found'):self.verify(run)
        self.assertEqual(list_runs(self.e,self.auth.policy,self.auth.client_key,self.permit,SLUG)['runs'],[])

    def test_market_not_approved(self):
        run=self.record()
        with self.assertRaises(AccessDenied):verify_run(self.e,self.auth.policy,self.auth.client_key,self.permit,'other-market',run)

    def test_separate_scope_required_for_read_and_capture(self):
        permit=self.auth.grant(scopes=['polymarket.read','polymarket.stream','research.replay'])
        with self.assertRaises(AccessDenied):self.service.start(self.auth.client_key,permit,SLUG,stream=True,record_raw=True)
        with self.assertRaises(AccessDenied):list_runs(self.e,self.auth.policy,self.auth.client_key,permit,SLUG)
        self.assertEqual(self.e.db.execute('SELECT COUNT(*) FROM raw_runs').fetchone()[0],0)

    def test_recording_requires_stream(self):
        with self.assertRaises(ValueError):self.service.start(self.auth.client_key,self.permit,SLUG,record_raw=True)

    def test_revocation_denies_historical_read(self):
        run=self.record();self.auth.config['revoked_grants']=['test-grant-1'];self.auth.save()
        with self.assertRaises(AccessDenied):self.verify(run)

    def test_revocation_during_rebuild_denies_result(self):
        run=self.record();original=StreamBooks.apply
        def apply(books,*args,**kwargs):
            result=original(books,*args,**kwargs);self.auth.config['revoked_grants']=['test-grant-1'];self.auth.save();return result
        with patch.object(StreamBooks,'apply',apply),self.assertRaises(AccessDenied):self.verify(run)

    def test_open_run_not_replayed(self):
        run=self.service.raw.begin(self.principal,SLUG,self.market)
        with self.assertRaisesRegex(ValueError,'Stop observation'):self.verify(run)

    def test_restart_marks_interrupted_and_preserves_frames(self):
        run=self.service.raw.begin(self.principal,SLUG,self.market);RawArchive(self.e)
        self.assertEqual(list_runs(self.e,self.auth.policy,self.auth.client_key,self.permit,SLUG)['runs'][0]['status'],'INTERRUPTED')
        self.assertEqual(self.verify(run)['frames'],0)

    def test_frame_and_run_quotas_do_not_silently_drop(self):
        run=self.service.raw.begin(self.principal,SLUG,self.market)
        with patch('backend.raw_archive.MAX_RUN_BYTES',1),self.assertRaises(RecordingLimit):self.service.raw.append(run,self.now,'{}',{})
        self.assertEqual(self.e.db.execute('SELECT COUNT(*) FROM raw_frames').fetchone()[0],0)
        with patch('backend.raw_archive.MAX_RUNS',1),self.assertRaises(RecordingLimit):self.service.raw.begin(self.principal,SLUG,self.market)

    def test_receive_clock_regression_rejected(self):
        run=self.service.raw.begin(self.principal,SLUG,self.market);self.service.raw.append(run,self.now,'{}',{})
        with self.assertRaises(ValueError):self.service.raw.append(run,self.now-1,'{}',{})

    def test_capture_integration_includes_first_partial_snapshot(self):
        self.service.start(self.auth.client_key,self.permit,SLUG,stream=True,record_raw=True)
        reader=PolymarketReader();test=self;before=self.e.snapshot()
        class Socket:
            count=0
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def send(self,msg):pass
            def recv(self,timeout):
                self.count+=1
                if self.count<=2:return json.dumps(test.event(str(self.count)))
                test.service.stop_job(test.auth.client_key,test.permit);return 'PONG'
        def discover(slug):reader.market=test.market;return reader.market
        with patch.object(reader,'discover',side_effect=discover):observe(self.service,copy.deepcopy(self.service.job),self.service.generation,reader,Socket)
        runs=list_runs(self.e,self.auth.policy,self.auth.client_key,self.permit,SLUG)['runs']
        self.assertEqual(len(runs),1);self.assertEqual(runs[0]['frame_count'],2)
        result=self.verify(runs[0]['id']);self.assertEqual(result['rebuilt_views'],1)
        self.assertEqual(self.e.snapshot()['cash'],before['cash']);self.assertEqual(self.e.snapshot()['audit'],before['audit'])
        for row in self.e.db.execute('SELECT raw FROM raw_frames'):
            self.assertNotIn(self.auth.client_key,row[0]);self.assertNotIn(self.permit,row[0])

    def test_no_capture_without_opt_in(self):
        self.service.start(self.auth.client_key,self.permit,SLUG,stream=True)
        self.assertFalse(self.service.job['record_raw'])

    def test_invalid_slug_and_run_id(self):
        with self.assertRaises(ValueError):list_runs(self.e,self.auth.policy,self.auth.client_key,self.permit,None)
        with self.assertRaises(ValueError):self.verify('../not-a-run')

    def test_verification_concurrency_and_time_bounded(self):
        run=self.record()
        with patch('backend.raw_archive.MAX_REBUILD_SECONDS',-1),self.assertRaisesRegex(ValueError,'time budget'):
            self.verify(run)
        from backend.raw_archive import VERIFY_SLOTS
        VERIFY_SLOTS.acquire();VERIFY_SLOTS.acquire()
        try:
            with self.assertRaisesRegex(ValueError,'capacity'):self.verify(run)
        finally:VERIFY_SLOTS.release();VERIFY_SLOTS.release()
        self.assertTrue(self.verify(run)['verified'])

    def test_quota_stops_observer_retry(self):
        self.service.start(self.auth.client_key,self.permit,SLUG,stream=True,record_raw=True)
        with patch('backend.streaming.observe',side_effect=RecordingLimit('full')):self.service.poll_once()
        self.assertIsNone(self.service.job);self.assertEqual(self.service.status,'BLOCKED')
