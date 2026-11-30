import tempfile,unittest
from backend.engine import Engine
from backend.health import HealthMonitor
from backend.research import ResearchService
from backend.access import AccessPolicy
class HealthTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.e=Engine(self.tmp.name+'/db');self.r=ResearchService(self.e,AccessPolicy());self.h=HealthMonitor(self.e,self.r,clock=lambda:10)
 def tearDown(self):self.e.close();self.tmp.cleanup()
 def test_manual_mode_is_not_dead_worker(self):self.assertFalse(self.h.late());self.assertEqual(self.h.snapshot()['status'],'OK')
 def test_watchdog_kills_started_stale_worker(self):
  self.e.command('health-run-001',dict(action='run'));self.e.worker_expected=True;self.e.worker_heartbeat=0;self.h.check();self.assertTrue(self.e.s['killed']);self.assertFalse(self.e.s['running']);self.assertEqual(self.h.snapshot()['status'],'CRITICAL');self.assertTrue(self.e.audit()['valid'])
 def test_alert_deduplicated(self):
  self.e.worker_expected=True;self.e.worker_heartbeat=0
  for _ in range(50):self.h.check()
  self.assertEqual(len(self.h.alerts),1)
 def test_recovery_does_not_rearm_kill(self):
  self.e.command('health-run-001',dict(action='run'));self.e.worker_expected=True;self.e.worker_heartbeat=0;self.h.check();self.e.worker_heartbeat=10;self.h.check();self.assertTrue(self.e.s['killed']);self.assertEqual(self.h.snapshot()['status'],'OK');self.assertEqual(len(self.h.alerts),2)
 def test_monitor_does_not_publish_research_prices(self):self.assertNotIn('books',str(self.h.snapshot()))
