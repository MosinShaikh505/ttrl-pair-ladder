import tempfile
import unittest
from pathlib import Path
from scripts.check_readiness import inspect


class ReadinessTests(unittest.TestCase):
    def test_unprovisioned_release_does_not_claim_production(self):
        result=inspect()
        self.assertFalse(result['production_ready'])
        self.assertFalse(result['local_checks_passed'])
        self.assertEqual(result['execution'],'DEMO_ONLY')

    def test_missing_database_not_created(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'missing.sqlite'
            result=inspect(path)
            self.assertFalse(path.exists())
            self.assertFalse(next(x for x in result['checks'] if x['name']=='database_reconciliation')['passed'])
