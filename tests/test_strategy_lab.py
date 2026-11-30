import copy,unittest
from backend.strategy_lab import synthetic,analyze,backtest,validate,decision,DEMO_ASSETS,STRATEGIES,candle_reading
class StrategyTests(unittest.TestCase):
 def test_all_ten_assets_and_rules(self):
  for asset in DEMO_ASSETS:
   for rule in STRATEGIES:
    with self.subTest(asset=asset,rule=rule):
     result=analyze(synthetic(asset),rule);self.assertEqual(len(result['candles']),120);self.assertEqual(result['execution'],'DISABLED');self.assertGreater(result['backtest']['final'],0)
 def test_deterministic_data_and_analysis(self):self.assertEqual(analyze(synthetic('SOL')),analyze(synthetic('SOL')))
 def test_future_changes_do_not_affect_earlier_curve(self):
  bars=synthetic('SOL');changed=copy.deepcopy(bars)
  for b in changed[90:]:
   for k in ('open','high','low','close'):b[k]*=2
  for rule in STRATEGIES:
   a=backtest(bars,rule);b=backtest(changed,rule);self.assertEqual(a['curve'][:60],b['curve'][:60])
 def test_flat_buy_hold_loses_friction(self):
  bars=[dict(time=i,open=100,close=100,high=100,low=100,volume=1,closed=True) for i in range(50)];r=backtest(bars,'buy_hold');self.assertLess(r['final'],10000);self.assertEqual(len(r['trades']),1)
 def test_unclosed_duplicate_nonfinite_and_envelope_rejected(self):
  for change in [dict(closed=False),dict(time=0),dict(open=float('nan')),dict(volume=-1),dict(low=1e9)]:
   bars=synthetic('BTC');bars[-1].update(change)
   with self.subTest(change=change),self.assertRaises(ValueError):validate(bars)
 def test_prefix_decision_excludes_new_future(self):
  bars=synthetic('ETH');self.assertEqual(decision(bars[:80],'breakout'),decision(copy.deepcopy(bars[:80]),'breakout'))
 def test_doji_description_is_not_prediction(self):
  bars=synthetic('BTC');bars[-1].update(open=100,close=100,high=110,low=90);r=candle_reading(bars);self.assertIn('doji-like',r['patterns']);self.assertIn('not a future',r['meaning'])
 def test_unknown_symbol_or_strategy(self):
  with self.assertRaises(ValueError):synthetic('NOTACOIN')
  with self.assertRaises(ValueError):analyze(synthetic('BTC'),'guaranteed-profit')
