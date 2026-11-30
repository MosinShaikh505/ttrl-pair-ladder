"""Explicitly armed, process-local pair-cost strategy for virtual accounts only."""
import copy
import hashlib
import threading
import time
from decimal import Decimal, ROUND_FLOOR
from .access import AccessDenied, canonical
from .live_paper import authorized, amount, money, FEE_RATE, verify_account


def principal(policy,key,permit,slug):
    result=authorized(policy,key,permit,slug)
    policy.authorize(key,permit,'research.strategy',slug)
    return result


class PaperStrategy:
    def __init__(self,paper):
        self.paper=paper;self.lock=threading.RLock();self.stop=threading.Event();self.job=None
        self.status='STOPPED';self.reason='Explicit operator arming required';self.steps=0;self.last=None;self.binding=None

    def start(self,key,permit,slug,account,guard):
        owner=principal(self.paper.policy,key,permit,slug)
        guard()
        with self.lock,self.paper.engine.lock:
            if self.status=='RUNNING':raise ValueError('Pause the current paper strategy before arming another')
            row=self.paper.row(owner,slug,account);state=verify_account(self.paper.engine.db,row)['state']
            _,market,_=self.paper.book(owner,slug)
            tokens=market['tokens'];quantities=[amount(state['positions'].get(t,dict(qty='0'))['qty']) for t in tokens]
            if set(state['positions'])-set(tokens) or quantities[0]!=quantities[1]:
                raise ValueError('Unbalanced inventory requires manual review/hedge before arming')
            if state['condition'] is not None and state['condition']!=market['id']:raise ValueError('Paper account condition changed')
            guard();principal(self.paper.policy,key,permit,slug)
            self.binding=(owner['account_id'],owner['device_id'],slug,account)
            self.job=dict(key=key,permit=permit,slug=slug,account=account,owner=owner,guard=guard,last_observation=None,entry=None)
            self.status='RUNNING';self.reason='Armed for virtual snapshot fills only';self.steps=0;self.last=None
        return self.snapshot(key,permit,slug,account)

    def pause(self,reason='Operator paused'):
        with self.lock:
            self.status='PAUSED';self.reason=reason
            # Remove credentials and callbacks; rearming is always explicit.
            self.job=None

    def active(self,account):
        with self.lock:return bool(self.status=='RUNNING' and self.job and self.job['account']==account)

    def snapshot(self,key,permit,slug,account):
        owner=principal(self.paper.policy,key,permit,slug)
        with self.lock,self.paper.engine.lock:
            self.paper.row(owner,slug,account)
            if self.binding and self.binding!=(owner['account_id'],owner['device_id'],slug,account):
                raise AccessDenied('Paper strategy belongs to another account/device/market')
            result=dict(status=self.status,reason=self.reason,steps=self.steps,last=self.last,
                execution='DISABLED',mode='AUTOMATED_PAPER_ONLY',restart='Never auto-resumes',
                rules=dict(max_shares_per_decision=5,entry_pair_cost='0.98',hedge_pair_cost='0.99',new_entry_cutoff_seconds=30))
        principal(self.paper.policy,key,permit,slug)
        return result

    def tick(self):
        with self.lock:
            if not self.job or self.status!='RUNNING':return
            job=self.job
            try:
                job['guard']();owner=principal(self.paper.policy,job['key'],job['permit'],job['slug'])
                with self.paper.engine.lock:
                    row=self.paper.row(owner,job['slug'],job['account']);state=verify_account(self.paper.engine.db,row)['state']
                    observation,market,books=self.paper.book(owner,job['slug'])
                    if observation['id']==job['last_observation']:return
                    job['last_observation']=observation['id'];self.steps+=1
                    tokens=market['tokens'];outcomes=market['outcomes']
                    quantities=[amount(state['positions'].get(t,dict(qty='0'))['qty']) for t in tokens]
                    if set(state['positions'])-set(tokens):raise ValueError('Unexpected inventory token')
                    def best(index):
                        b=books[outcomes[index]];price=amount(b['asks'][0][0]);depth=amount(b['asks'][0][1])
                        digest=hashlib.sha256(canonical(dict(condition=market['id'],token=tokens[index],stamp=b['timestamp'],side='BUY',price=str(price)))).hexdigest()
                        used=amount(state['liquidity'].get(digest,dict(qty='0'))['qty'])
                        return price,max(Decimal(0),depth-used)
                    quotes=[best(0),best(1)];difference=quantities[0]-quantities[1]
                    phase='ENTRY';chosen=None;qty=0
                    if difference:
                        if not job['entry'] or abs(difference)!=job['entry']['remaining']:
                            raise ValueError('Inventory changed outside this strategy; manual review required')
                        chosen=1 if difference>0 else 0;phase='HEDGE'
                        qty=int(min(Decimal(5),abs(difference),quotes[chosen][1]).to_integral_value(rounding=ROUND_FLOOR))
                        if qty:
                            p=quotes[chosen][0];second=(money(Decimal(qty)*p)+money(Decimal(qty)*p*(1-p)*FEE_RATE))/qty
                            if job['entry']['unit_cost']+second>Decimal('.99'):chosen=None
                    else:
                        job['entry']=None
                        from datetime import datetime
                        if datetime.fromisoformat(market['end'].replace('Z','+00:00')).timestamp()-self.paper.clock()<=30:
                            self.reason='Entry cutoff: inventory retained';return
                        qty=int(min(Decimal(5),quotes[0][1],quotes[1][1]).to_integral_value(rounding=ROUND_FLOOR))
                        if qty:
                            cost=sum((money(Decimal(qty)*p)+money(Decimal(qty)*p*(1-p)*FEE_RATE) for p,_ in quotes),Decimal(0))/qty
                            if cost<=Decimal('.98'):chosen=0 if quotes[0][0]<=quotes[1][0] else 1
                    if chosen is None or qty<1:
                        self.reason='HOLD: pair cost or whole-share depth condition not met';return
                    request=dict(side='BUY',outcome=outcomes[chosen],qty=qty,limit=str(quotes[chosen][0]))
                    identity=canonical(dict(account=job['account'],observation=observation['id'],phase=phase,order=request))
                    command_key='auto-paper-'+hashlib.sha256(identity).hexdigest()
                    def guard():
                        job['guard']();principal(self.paper.policy,job['key'],job['permit'],job['slug'])
                    result=self.paper.order(job['key'],job['permit'],job['slug'],job['account'],command_key,request,commit_guard=guard)
                    fill=result['fill'];got=amount(fill['qty'])
                    if got!=qty:raise ValueError('Unexpected partial strategy fill; review residual inventory')
                    if phase=='ENTRY':job['entry']=dict(unit_cost=(amount(fill['notional'])+amount(fill['fee']))/got,remaining=got)
                    else:
                        job['entry']['remaining']-=got
                        if not job['entry']['remaining']:job['entry']=None
                    self.last=dict(phase=phase,observation_id=observation['id'],outcome=fill['outcome'],qty=fill['qty'])
                    self.reason=phase+' virtual fill recorded; no real order'
            except Exception as exc:
                self.pause('Safety pause: '+str(exc))

    def worker(self):
        while not self.stop.wait(.5):self.tick()
