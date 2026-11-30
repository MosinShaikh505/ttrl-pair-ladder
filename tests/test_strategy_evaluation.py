import copy
import tempfile
import unittest
from unittest.mock import patch
from backend.access import AccessDenied
from backend.strategy_evaluation import evaluate,approved,demo,SLOTS
from backend.strategy_lab import synthetic
from tests.authority_fixture import AuthorityFixture


class EvaluationTests(unittest.TestCase):
    def setUp(self):self.bars=synthetic('SOL')

    def test_reproducible_and_temporally_disjoint(self):
        first=evaluate(self.bars);self.assertEqual(first,evaluate(self.bars));self.assertEqual(len(first['folds']),3)
        for fold in first['folds']:
            self.assertLess(fold['train_end_time'],fold['test_start_time'])
            self.assertEqual(fold['train_end_exclusive'],fold['test_start'])
        self.assertEqual(first['test_bars'],60);self.assertEqual(first['execution'],'DISABLED')

    def test_future_prices_do_not_change_first_selection_or_prior_curve(self):
        first=evaluate(self.bars);changed=copy.deepcopy(self.bars)
        for b in changed[80:]:
            for name in ['open','high','low','close']:b[name]*=2
        second=evaluate(changed)
        self.assertEqual(first['folds'][0],second['folds'][0])
        self.assertEqual(first['curve'][:21],second['curve'][:21])
        self.assertNotEqual(first['dataset_sha256'],second['dataset_sha256'])

    def test_current_test_window_cannot_choose_its_rule(self):
        first=evaluate(self.bars);changed=copy.deepcopy(self.bars)
        for b in changed[60:80]:
            for name in ['open','high','low','close']:b[name]*=.5
        second=evaluate(changed)
        self.assertEqual(first['folds'][0]['selected_strategy'],second['folds'][0]['selected_strategy'])
        self.assertEqual(first['folds'][0]['training_ranking'],second['folds'][0]['training_ranking'])

    def test_unused_tail_is_reported(self):
        report=evaluate(self.bars[:119]);self.assertEqual(report['test_bars'],40);self.assertEqual(report['unused_tail_bars'],19)

    def test_small_incomplete_gapped_or_nonfinite_data_refused(self):
        for bars in [self.bars[:99],self.bars[:50]+self.bars[51:],copy.deepcopy(self.bars)]:
            if len(bars)==120:bars[-1]['close']=float('nan')
            with self.assertRaises(ValueError):evaluate(bars)

    def test_maximum_dataset_and_capacity_bounds(self):
        SLOTS.acquire();SLOTS.acquire()
        try:
            with self.assertRaisesRegex(ValueError,'capacity'):evaluate(self.bars)
        finally:SLOTS.release();SLOTS.release()
        with self.assertRaises(ValueError):evaluate(self.bars*3)
        self.assertEqual(evaluate(self.bars)['candles'],120)

    def test_flat_baseline_accounts_for_friction(self):
        for b in self.bars:b.update(open=100,high=100,low=100,close=100)
        report=evaluate(self.bars)
        self.assertLess(report['aggregate']['baseline_return_pct'],0)
        self.assertGreaterEqual(report['aggregate']['max_drawdown_pct'],0)

    def test_demo_never_claims_a_trained_model(self):
        report=demo('DOGE');self.assertIn('SYNTHETIC',report['provenance']);self.assertIn('not a trained',str(report['limitations']))

    def test_approved_symbol_scope_checked_before_source_io(self):
        with tempfile.TemporaryDirectory() as root:
            a=AuthorityFixture(root);permit=a.grant(scopes=['binance.candles'],symbols=['SOLUSDT'])
            with patch('backend.spot_research.candles') as source,self.assertRaises(AccessDenied):approved(a.policy,a.client_key,permit,'SOLUSDT')
            source.assert_not_called()

    def test_approved_report_and_revocation_before_publication(self):
        with tempfile.TemporaryDirectory() as root:
            a=AuthorityFixture(root);permit=a.grant(scopes=['binance.candles','research.evaluate'],symbols=['SOLUSDT'])
            snapshot=dict(candles=self.bars,source='mocked-binance',received_at=1)
            with patch('backend.spot_research.candles',return_value=snapshot):
                self.assertEqual(approved(a.policy,a.client_key,permit,'SOLUSDT')['symbol'],'SOLUSDT')
            original=evaluate
            def revoke(bars):
                result=original(bars);a.config['revoked_grants']=['test-grant-1'];a.save();return result
            with patch('backend.spot_research.candles',return_value=snapshot),patch('backend.strategy_evaluation.evaluate',side_effect=revoke),self.assertRaises(AccessDenied):
                approved(a.policy,a.client_key,permit,'SOLUSDT')

    def test_report_protocol_cannot_mutate_future_evaluations(self):
        first=evaluate(self.bars);first['protocol']['candidates'].clear()
        self.assertEqual(len(evaluate(self.bars)['protocol']['candidates']),4)

    def test_nonfinite_simulation_output_fails_closed(self):
        from backend.strategy_lab import backtest
        result=backtest(self.bars,'ema_trend');result['final']=float('inf')
        with patch('backend.strategy_evaluation.backtest',return_value=result),self.assertRaises(ValueError):evaluate(self.bars)
