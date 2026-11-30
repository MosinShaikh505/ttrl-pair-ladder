import copy
import json
import tempfile
import unittest
from pathlib import Path
from backend.engine import Engine
from backend.recovery import verify_database, create_backup


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'db.sqlite'
        self.e = Engine(self.path)
        self.e.command('ledger-first-order', dict(action='order', asset='BTC', side='UP', qty=5, limit=.99))

    def tearDown(self):
        if self.e:
            self.e.close()
        self.tmp.cleanup()

    def corrupt(self, change):
        state = copy.deepcopy(self.e.s)
        change(state)
        self.e.db.execute('UPDATE sessions SET state=? WHERE id=?', (json.dumps(state), state['id']))
        self.e.db.commit()

    def test_positive_cash_tamper_blocks_restart(self):
        self.corrupt(lambda s:s.update(cash='999999.000000'))
        self.e.close()
        self.e = None
        with self.assertRaisesRegex(ValueError, 'cash'):
            Engine(self.path)

    def test_inventory_cost_and_quantity_tamper(self):
        market = next(iter(self.e.s['positions']))
        for field, value in [('UP', 900), ('up_cost', '0.01'), ('first_tick', 55)]:
            with self.subTest(field=field):
                self.corrupt(lambda s:s['positions'][market].update({field:value}))
                with self.assertRaises(ValueError):
                    verify_database(self.e.db)

    def test_fee_realized_initial_and_history_tamper(self):
        for field, value in [('fees','0'), ('realized','7'), ('initial','20000'), ('fill_count',0), ('fills',[])]:
            with self.subTest(field=field):
                self.corrupt(lambda s:s.update({field:value}))
                with self.assertRaises(ValueError):
                    verify_database(self.e.db)

    def test_old_session_accounting_tamper_blocks_backup(self):
        self.e.command('ledger-new-session', dict(action='new_session'))
        # new_session persists the in-memory original; alter the retained session explicitly.
        sid, raw = self.e.db.execute('SELECT id,state FROM sessions WHERE id!=?', (self.e.s['id'],)).fetchone()
        state=json.loads(raw);state['cash']='999999'
        self.e.db.execute('UPDATE sessions SET state=? WHERE id=?',(json.dumps(state),sid));self.e.db.commit()
        with self.assertRaises(ValueError):
            create_backup(self.path, Path(self.tmp.name)/'bad.ttrlbackup', 'temporary-test-password')

    def test_six_rounds_reconstruct_settlements_and_residuals(self):
        self.e.advance(1800, True)
        proof=verify_database(self.e.db)['reconciliation'][self.e.s['id']]
        self.assertEqual(proof['fills'], self.e.s['fill_count'])
        self.assertGreater(proof['settlements'], 0)

    def test_truncated_fill_display_does_not_truncate_accounting(self):
        self.e.advance(12000, True)
        proof=verify_database(self.e.db)['reconciliation'][self.e.s['id']]
        self.assertGreater(proof['fills'], 500)
        self.assertEqual(len(self.e.s['fills']),500)
