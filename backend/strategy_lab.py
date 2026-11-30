"""Causal long-only spot research. Educational rules, not trained predictions."""
import hashlib,math,random

DEMO_ASSETS={'BTC':58700,'ETH':2035,'SOL':150,'BNB':600,'XRP':.6,'DOGE':.12,'ADA':.4,'AVAX':30,'LINK':12,'DOT':5}
STRATEGIES={
 'ema_trend':dict(name='EMA trend',rule='Enter when EMA12 > EMA26; exit when EMA12 < EMA26',risk='Whipsaws in sideways markets'),
 'rsi_reversion':dict(name='RSI mean reversion',rule='Enter when simple 14-period RSI < 30; exit above 55',risk='Oversold assets may keep falling'),
 'breakout':dict(name='20-bar breakout',rule='Enter above the previous 20 highs; exit below previous 10 lows',risk='False breakouts and gap/slippage risk'),
 'buy_hold':dict(name='Buy-and-hold baseline',rule='Enter at the first eligible next open; hold until test end',risk='Full market drawdown exposure'),
}
LESSONS=[
 dict(title='OHLC and the candle body',text='Open/close form the body; high/low form the wicks. Green means close above open, not that the next candle must rise.'),
 dict(title='Wicks, doji and engulfing',text='Long wicks show intrabar price rejection. Doji and engulfing are descriptions; context and later validation matter more than a label.'),
 dict(title='Volume and liquidity',text='Volume measures traded quantity, not buying intent alone. Spreads, depth and impact determine whether a theoretical trade is executable.'),
 dict(title='Entry and exit',text='Rules must state the timeframe, closed-bar signal, next-open execution, invalidation, stop and maximum exposure before the trade.'),
 dict(title='Risk and position size',text='The lab allocates ten percent of virtual cash per entry, with a two percent stop and four percent target. These are illustrative test assumptions, not personal investment advice.'),
 dict(title='No future certainty',text='Indicators summarize past observations. News, liquidation, liquidity gaps and regime changes can invalidate a signal; uncertainty is not a calibrated probability.'),
 dict(title='Learning and validation',text='Train on earlier data, tune on a separate validation period, then freeze rules and evaluate untouched later data. Compare losses, drawdown and turnover against a baseline.'),
 dict(title='Different market contracts',text='Spot long-only research and binary UP/DOWN complete-set strategies have different payoffs, fees and settlement. Never apply a pair-payout rule to a spot coin.'),
]

def validate(candles):
 if not isinstance(candles,list) or not 40<=len(candles)<=300:raise ValueError('Provide 40–300 closed candles')
 result=[];previous=-1
 for x in candles:
  if not isinstance(x,dict) or type(x.get('time')) is not int or x['time']<=previous or x.get('closed') is not True:raise ValueError('Candles must be closed and strictly ordered')
  values={k:float(x[k]) for k in ('open','high','low','close','volume')}
  if any(not math.isfinite(v) for v in values.values()) or any(values[k]<=0 for k in ('open','high','low','close')) or values['volume']<0:raise ValueError('Invalid candle value')
  if values['low']>min(values['open'],values['close']) or values['high']<max(values['open'],values['close']) or values['low']>values['high']:raise ValueError('Invalid OHLC envelope')
  result.append(dict(time=x['time'],closed=True,**values));previous=x['time']
 return result

def synthetic(asset):
 if asset not in DEMO_ASSETS:raise ValueError('Unknown synthetic teaching asset')
 rng=random.Random(int(hashlib.sha256(asset.encode()).hexdigest()[:12],16));p=DEMO_ASSETS[asset];out=[]
 for i in range(120):
  o=p;p=o*math.exp(rng.gauss(.0002,.012));spread=o*rng.uniform(.001,.009)
  out.append(dict(time=1704067200000+i*60000,open=o,close=p,high=max(o,p)+spread,low=min(o,p)-spread,volume=rng.uniform(100,1000),closed=True))
 return out

def ema(values,period):
 value=values[0];a=2/(period+1)
 for x in values[1:]:value=a*x+(1-a)*value
 return value

def indicators(bars):
 closes=[x['close'] for x in bars];changes=[b-a for a,b in zip(closes[-15:-1],closes[-14:])]
 gains=sum(max(0,c) for c in changes)/14;losses=sum(max(0,-c) for c in changes)/14
 rsi=50 if gains==losses==0 else 100 if losses==0 else 100-100/(1+gains/losses)
 ranges=[max(b['high']-b['low'],abs(b['high']-a['close']),abs(b['low']-a['close'])) for a,b in zip(bars[-15:-1],bars[-14:])]
 return dict(ema12=ema(closes,12),ema26=ema(closes,26),rsi14_simple=rsi,atr14_simple=sum(ranges)/14)

def candle_reading(bars):
 x=bars[-1];previous=bars[-2];span=x['high']-x['low'];body=abs(x['close']-x['open']);tags=[]
 if span and body/span<=.1:tags.append('doji-like')
 if span and (min(x['open'],x['close'])-x['low'])/span>=.6:tags.append('long lower wick')
 if span and (x['high']-max(x['open'],x['close']))/span>=.6:tags.append('long upper wick')
 if x['close']>x['open'] and previous['close']<previous['open'] and x['open']<=previous['close'] and x['close']>=previous['open']:tags.append('bullish engulfing body')
 return dict(direction='UP' if x['close']>x['open'] else 'DOWN' if x['close']<x['open'] else 'FLAT',body=body,upper_wick=x['high']-max(x['open'],x['close']),lower_wick=min(x['open'],x['close'])-x['low'],patterns=tags or ['no selected pattern'],meaning='Description of the closed candle; not a future-price forecast')

def decision(bars,strategy):
 if strategy not in STRATEGIES:raise ValueError('Unknown research strategy')
 if len(bars)<30:return 'WAIT'
 v=indicators(bars)
 if strategy=='ema_trend':return 'ENTER' if v['ema12']>v['ema26'] else 'EXIT'
 if strategy=='rsi_reversion':return 'ENTER' if v['rsi14_simple']<30 else 'EXIT' if v['rsi14_simple']>55 else 'WAIT'
 if strategy=='breakout':return 'ENTER' if bars[-1]['close']>max(x['high'] for x in bars[-21:-1]) else 'EXIT' if bars[-1]['close']<min(x['low'] for x in bars[-11:-1]) else 'WAIT'
 return 'ENTER'

def backtest(candles,strategy):
 bars=validate(candles)
 if strategy not in STRATEGIES:raise ValueError('Unknown research strategy')
 cash=10000.;quantity=0.;entry=0.;basis=0.;peak=10000.;drawdown=0.;trades=[];curve=[];fee=.001;slippage=.0005
 def sell(price,index,reason):
  nonlocal cash,quantity,basis
  received=quantity*price*(1-fee);cash+=received;trades.append(dict(exit_index=index,reason=reason,pnl=received-basis));quantity=0.;basis=0.
 for i in range(30,len(bars)):
  bar=bars[i];signal=decision(bars[:i],strategy) # excludes execution candle and every later observation
  if quantity and signal=='EXIT':sell(bar['open']*(1-slippage),i,'rule exit at next open')
  if not quantity and signal=='ENTER':
   budget=cash*.1;entry=bar['open']*(1+slippage);quantity=budget/(entry*(1+fee));basis=budget;cash-=budget
  if quantity and strategy!='buy_hold':
   stop=entry*.98;target=entry*1.04
   if bar['low']<=stop:sell(min(bar['open'],stop)*(1-slippage),i,'stop; stop-first if both touched')
   elif bar['high']>=target:sell(target*(1-slippage),i,'target; conservative threshold fill')
  equity=cash+quantity*bar['close']*(1-fee)*(1-slippage);peak=max(peak,equity);drawdown=max(drawdown,(peak-equity)/peak)
  curve.append(dict(index=i,equity=equity))
 if quantity:sell(bars[-1]['close']*(1-slippage),len(bars)-1,'test end liquidation')
 return dict(initial=10000,final=cash,return_pct=(cash/10000-1)*100,max_drawdown_pct=drawdown*100,trades=trades,curve=curve,assumptions=dict(allocation=.1,fee_each_side=fee,slippage_each_side=slippage,stop=.02,target=.04,stop_first=True),validation='Illustrative in-sample simulation; no queue/depth model, no trained model, no out-of-sample certification')

def analyze(candles,strategy='ema_trend'):
 bars=validate(candles)
 return dict(candles=bars,indicators=indicators(bars),reading=candle_reading(bars),signal=decision(bars,strategy),strategy=dict(id=strategy,**STRATEGIES[strategy]),backtest=backtest(bars,strategy),execution='DISABLED',forecast='No future-price prediction or calibrated probability is supplied')

def demo(asset='SOL',strategy='ema_trend'):
 return dict(asset=asset,provenance='SYNTHETIC HISTORICAL SPOT LESSON · NOT LIVE',assets=list(DEMO_ASSETS),strategies=STRATEGIES,lessons=LESSONS,**analyze(synthetic(asset),strategy))
