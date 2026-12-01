"""Development deterministic multi-market PAPER planner. No network, database, worker or signer."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_FLOOR
import hashlib,math,re
from .access import canonical
from .live_paper import amount,money

@dataclass(frozen=True)
class AgentLimits:
    max_shares: int=5
    max_order: Decimal=Decimal('50')
    max_exposure: Decimal=Decimal('500')
    max_loss: Decimal=Decimal('200')
    pair_cost: Decimal=Decimal('.98')
    def __post_init__(self):
        if type(self.max_shares) is not int or not 1<=self.max_shares<=5:raise ValueError('Share policy exceeds hard cap')
        for name,cap in (('max_order','50'),('max_exposure','500'),('max_loss','200'),('pair_cost','.98')):
            n=amount(getattr(self,name))
            if not 0<n<=Decimal(cap):raise ValueError('Policy exceeds hard cap: '+name)
            object.__setattr__(self,name,n)

def account_risk(account,limits):
    if type(account.get('killed')) is not bool:raise ValueError('Explicit kill state required')
    if account['killed']:return 'KILL_ACTIVE'
    cash=amount(account['cash']);exposure=amount(account['exposure']);pnl=amount(account['daily_pnl'])
    if cash<0 or exposure<0:raise ValueError('Negative account balance/exposure')
    if pnl<=-limits.max_loss:return 'LOSS_LIMIT'
    if exposure>=limits.max_exposure:return 'EXPOSURE_LIMIT'
    return None

def inspect(candidate,approved,now):
    if isinstance(now,bool) or not isinstance(now,(int,float)) or not math.isfinite(now):raise ValueError('Finite server time required')
    slug=candidate.get('slug')
    if not isinstance(slug,str) or not re.fullmatch('[a-z0-9-]{3,160}',slug):raise ValueError('Exact market slug required')
    if slug not in approved:return None,'MARKET_NOT_APPROVED'
    if type(candidate.get('snapshot_id')) is not int or candidate['snapshot_id']<1:raise ValueError('Snapshot identity required')
    if candidate.get('active') is not True or candidate.get('closed') is not False or candidate.get('accepting_orders') is not True:return None,'MARKET_INACTIVE'
    end=candidate.get('end')
    if isinstance(end,bool) or not isinstance(end,(int,float)) or not math.isfinite(end):raise ValueError('Finite market end required')
    if end-now<=30:return None,'ENTRY_CUTOFF'
    stamps=candidate['timestamps']
    if not isinstance(stamps,list) or len(stamps)!=2 or any(isinstance(t,bool) or not isinstance(t,(int,float)) or not math.isfinite(t) for t in stamps):raise ValueError('Invalid source timestamps')
    if any(not -2<=now-t<=15 for t in stamps) or abs(stamps[0]-stamps[1])>3:return None,'QUOTE_QUALITY_BLOCKED'
    outcomes=candidate['outcomes']
    if not isinstance(outcomes,list) or len(outcomes)!=2 or any(not isinstance(o,str) or not 1<=len(o)<=64 for o in outcomes) or len(set(outcomes))!=2:raise ValueError('Binary outcome mapping required')
    asks=list(map(amount,candidate['asks']));bids=list(map(amount,candidate['bids']));depth=list(map(amount,candidate['depth']))
    if len(asks)!=2 or len(bids)!=2 or len(depth)!=2 or any(not 0<b<a<1 for b,a in zip(bids,asks)) or any(d<=0 for d in depth):raise ValueError('Invalid quote/depth')
    return dict(asks=asks,bids=bids,depth=depth),None

def fee_cost(price,qty):return money(price*qty)+money(price*(1-price)*qty*Decimal('.01'))

def plan(candidates,approved,account,now,limits=None):
    limits=limits or AgentLimits()
    if not isinstance(candidates,list) or len(candidates)>50:raise ValueError('At most 50 candidate markets')
    if not isinstance(approved,(list,tuple)) or any(not isinstance(s,str) for s in approved):raise ValueError('Explicit approved market list required')
    blocked=account_risk(account,limits)
    if blocked:return dict(action='HOLD',reason=blocked,mode='PAPER_ONLY')
    ranked=[];reasons=[]
    for candidate in candidates:
        quotes,reason=inspect(candidate,approved,now)
        if reason:reasons.append(reason);continue
        qty=int(min(Decimal(limits.max_shares),*quotes['depth']).to_integral_value(rounding=ROUND_FLOOR))
        if qty<1:reasons.append('WHOLE_SHARE_DEPTH_REQUIRED');continue
        pair=sum(fee_cost(p,Decimal(qty)) for p in quotes['asks'])/qty
        if pair>limits.pair_cost:reasons.append('PAIR_COST_TOO_HIGH');continue
        index=0 if quotes['asks'][0]<=quotes['asks'][1] else 1
        cost=fee_cost(quotes['asks'][index],Decimal(qty))
        if cost>limits.max_order or cost>amount(account['cash']) or cost+amount(account['exposure'])>limits.max_exposure:reasons.append('ORDER_BUDGET_BLOCKED');continue
        proposal=dict(action='PROPOSE_ENTRY',mode='PAPER_ONLY',slug=candidate['slug'],snapshot_id=candidate['snapshot_id'],
            side='BUY',outcome=candidate['outcomes'][index],qty=qty,limit=str(quotes['asks'][index]),pair_cost=str(pair),
            reason='APPROVED_FRESH_PAIR_COST_AND_BUDGET')
        proposal['decision_id']=hashlib.sha256(canonical(proposal)).hexdigest()
        ranked.append((pair,candidate['slug'],candidate['snapshot_id'],proposal))
    if not ranked:return dict(action='HOLD',reason='NO_ELIGIBLE_ENTRY',details=sorted(set(reasons)),mode='PAPER_ONLY')
    return sorted(ranked,key=lambda x:x[:3])[0][3]

def risk_gate(proposal,candidate,approved,account,now,limits=None):
    """Revalidate exact input-bound intent; caller must also enforce grants, idempotency and commit-time risk."""
    limits=limits or AgentLimits()
    if proposal.get('mode')!='PAPER_ONLY' or proposal.get('action')!='PROPOSE_ENTRY' or proposal.get('side')!='BUY':raise ValueError('Only paper entry proposals supported')
    expected=plan([candidate],approved,account,now,limits)
    if expected.get('action')!='PROPOSE_ENTRY' or canonical(proposal)!=canonical(expected):raise ValueError('Proposal fails current snapshot/account/policy risk gate')
    return dict(allowed=True,execution='DISABLED',decision_id=expected['decision_id'],
        scope='Pure draft validation only; no authorization, execution or durable budget reservation')
