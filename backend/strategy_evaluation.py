"""Causal rolling selection among fixed educational rules, not model training."""
import hashlib
import copy
import math
import threading
from .access import canonical
from .strategy_lab import STRATEGIES,backtest,validate,synthetic

SLOTS=threading.BoundedSemaphore(2)
PROTOCOL=dict(train_bars=60,test_bars=20,warmup_bars=30,selection='Maximum training net return; alphabetical strategy-ID tie break',
              candidates=sorted(STRATEGIES),baseline='buy_hold',capital_per_fold=10000,
              reset='Positions liquidated and indicator/account state reset each fold; returns compounded analytically')


def drawdown(curve):
    peak=10000.;maximum=0.
    for point in curve:
        peak=max(peak,point['equity']);maximum=max(maximum,(peak-point['equity'])/peak)
    return maximum*100


def summarize(result):
    if any(not math.isfinite(result[k]) for k in ('return_pct','max_drawdown_pct','final')) or any(not math.isfinite(x['equity']) for x in result['curve']):raise ValueError('Simulation exceeded supported numeric range')
    return dict(return_pct=result['return_pct'],max_drawdown_pct=result['max_drawdown_pct'],
                closed_trades=len(result['trades']),final=result['final'])


def run_backtest(bars,strategy):
    try:
        result=backtest(bars,strategy)
        summarize(result)
        return result
    except ArithmeticError as exc:
        raise ValueError('Simulation exceeded supported numeric range') from exc


def evaluate(candles):
    if not SLOTS.acquire(blocking=False):raise ValueError('Evaluation capacity reached; retry later')
    try:
        bars=validate(candles)
        if len(bars)<100:raise ValueError('At least 100 contiguous closed candles required for two folds')
        interval=bars[1]['time']-bars[0]['time']
        if any(b['time']-a['time']!=interval for a,b in zip(bars,bars[1:])):raise ValueError('Evaluation candles must be contiguous at one interval')
        digest=hashlib.sha256(canonical(bars)).hexdigest();folds=[];equity=10000.;baseline_equity=10000.
        curve=[dict(index=59,time=bars[59]['time'],equity=equity)];baseline_curve=[dict(index=59,time=bars[59]['time'],equity=baseline_equity)]
        trades=0
        for start in range(60,len(bars)-19,20):
            training=bars[start-60:start]
            ranking=[dict(strategy=s,**summarize(run_backtest(training,s))) for s in sorted(STRATEGIES)]
            ranking.sort(key=lambda x:(-x['return_pct'],x['strategy']))
            selected=ranking[0]['strategy']
            # Only the frozen selected ID is evaluated on the later fold; no test-based re-selection.
            test_input=bars[start-30:start+20]
            tested=run_backtest(test_input,selected);baseline=run_backtest(test_input,'buy_hold')
            for destination,simulation,capital in [(curve,tested,equity),(baseline_curve,baseline,baseline_equity)]:
                for point in simulation['curve']:
                    index=start+point['index']-30
                    destination.append(dict(index=index,time=bars[index]['time'],equity=capital*point['equity']/10000))
                destination[-1]['equity']=capital*simulation['final']/10000
            equity*=tested['final']/10000;baseline_equity*=baseline['final']/10000;trades+=len(tested['trades'])
            folds.append(dict(fold=len(folds)+1,train_start=start-60,train_end_exclusive=start,
                test_start=start,test_end_exclusive=start+20,train_end_time=bars[start-1]['time'],test_start_time=bars[start]['time'],
                selected_strategy=selected,training_ranking=ranking,selected_test=summarize(tested),baseline_test=summarize(baseline)))
        if not all(math.isfinite(x['equity']) for x in curve+baseline_curve):raise ValueError('Aggregate simulation exceeded supported numeric range')
        selected_return=(equity/10000-1)*100;baseline_return=(baseline_equity/10000-1)*100
        return dict(schema=1,protocol=copy.deepcopy(PROTOCOL),dataset_sha256=digest,dataset=bars,candles=len(bars),interval_ms=interval,
            test_bars=len(folds)*20,unused_tail_bars=len(bars)-(60+len(folds)*20),folds=folds,
            aggregate=dict(selected_return_pct=selected_return,baseline_return_pct=baseline_return,
                excess_return_percentage_points=selected_return-baseline_return,max_drawdown_pct=drawdown(curve),
                baseline_max_drawdown_pct=drawdown(baseline_curve),closed_trades=trades,final=equity,
                baseline_final=baseline_equity,cash_baseline_return_pct=0),
            curve=curve,baseline_curve=baseline_curve,assumptions=tested['assumptions'],execution='DISABLED',
            verdict='RESEARCH ONLY: no promotion to live or automatic paper strategy',
            limitations=['Short rolling samples; no statistical significance or profitability certification',
                'Fixed rule selection, not a trained predictive model or calibrated forecast',
                'Illustrative fee/slippage and candle stops; no queue/depth or venue matching certification',
                'Equal 10-percent allocation baseline; not full-capital buy-and-hold',
                'Earlier test bars can become later training history after they are observable',
                'Report concerns spot long-only rules, not binary pair-cost strategy validation'])
    finally:SLOTS.release()


def demo(asset='SOL'):
    return dict(asset=asset,provenance='SYNTHETIC HISTORICAL CANDLES · EDUCATIONAL WALK-FORWARD',**evaluate(synthetic(asset)))


def approved(policy,key,permit,symbol,interval='5m'):
    policy.authorize(key,permit,'research.evaluate',symbol=symbol)
    from .spot_research import candles
    snapshot=candles(policy,key,permit,symbol,interval)
    policy.authorize(key,permit,'research.evaluate',symbol=symbol)
    report=evaluate(snapshot['candles'])
    policy.authorize(key,permit,'binance.candles',symbol=symbol)
    policy.authorize(key,permit,'research.evaluate',symbol=symbol)
    return dict(symbol=symbol,interval=interval,source=snapshot['source'],received_at=snapshot['received_at'],
                provenance='APPROVED CLOSED-CANDLE SNAPSHOT · HISTORICAL VALIDATION ONLY',**report)
