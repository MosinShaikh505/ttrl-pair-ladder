"""Development module: explicit single-step PAPER entry bridge. Not a live trader or background worker."""
import hashlib
from datetime import datetime
from decimal import Decimal
from .access import canonical,strict_json
from .live_paper import amount,verify_account
from .paper_strategy import principal
from .agentic_planner import AgentLimits,risk_gate

class AgentPaperBridge:
    def __init__(self,paper,coordinator,legacy_strategy,clock=None):
        self.paper=paper;self.coordinator=coordinator;self.legacy=legacy_strategy
        self.clock=clock or paper.clock;self.limits=AgentLimits()

    def _context(self,owner,slug,account):
        row=self.paper.row(owner,slug,account);state=verify_account(self.paper.engine.db,row)['state']
        observation,market,books=self.paper.book(owner,slug)
        outcomes=market['outcomes'];tokens=market['tokens'];depth=[]
        for name,token in zip(outcomes,tokens):
            b=books[name];price=amount(b['asks'][0][0])
            identity=hashlib.sha256(canonical(dict(condition=market['id'],token=token,stamp=b['timestamp'],side='BUY',price=str(price)))).hexdigest()
            used=amount(state['liquidity'].get(identity,dict(qty='0'))['qty'])
            depth.append(str(max(Decimal(0),amount(b['asks'][0][1])-used)))
        candidate=dict(slug=slug,snapshot_id=observation['id'],active=market['active'],closed=market['closed'],
            accepting_orders=market['accepting_orders'],end=datetime.fromisoformat(market['end'].replace('Z','+00:00')).timestamp(),
            timestamps=[books[n]['timestamp'] for n in outcomes],outcomes=list(outcomes),
            asks=[str(amount(books[n]['asks'][0][0])) for n in outcomes],
            bids=[str(amount(books[n]['bids'][0][0])) for n in outcomes],depth=depth)
        # This field is realized PnL only, NOT certified daily drawdown. ObservedPaper
        # independently enforces its liquidation-based loss cap again before each fill.
        budget=dict(killed=False,cash=state['cash'],
            exposure=str(sum((amount(p['cost']) for p in state['positions'].values()),Decimal(0))),
            daily_pnl=state['realized'])
        return candidate,budget,state,market

    @staticmethod
    def _command_key(account,decision):
        return 'agent-paper-'+hashlib.sha256(canonical([account,decision['decision_id']])).hexdigest()

    def _saved(self,key,permit,slug,account,decision,guard):
        owner=principal(self.paper.policy,key,permit,slug);guard()
        row=self.paper.row(owner,slug,account)
        verify_account(self.paper.engine.db,row)
        request=dict(side='BUY',outcome=decision['outcome'],qty=decision['qty'],limit=decision['limit'])
        command=self._command_key(account,decision)
        saved=self.paper.engine.db.execute('SELECT request,response FROM observed_paper_commands WHERE account=? AND key=?',(account,command)).fetchone()
        if not saved:return None
        if saved['request']!=canonical(request).decode():raise ValueError('Committed paper command differs from intent')
        response=strict_json(saved['response'])
        if not isinstance(response,dict) or set(response)!={'ok','account','fill','execution'} or response['ok'] is not True or response['account']!=account or response['execution']!='DISABLED':raise ValueError('Malformed committed paper response')
        fill=response['fill']
        if not isinstance(fill,dict) or fill.get('side')!='BUY' or fill.get('outcome')!=decision['outcome'] or fill.get('observation_id')!=decision['snapshot_id']:raise ValueError('Committed fill is bound to another decision')
        if amount(fill.get('requested'))!=amount(decision['qty']) or not 0<amount(fill.get('qty'))<=amount(decision['qty']):raise ValueError('Committed fill quantity differs from intent')
        if any(amount(level['price'])>amount(decision['limit']) for level in fill['levels']):raise ValueError('Committed fill exceeds intent limit')
        matches=self.paper.engine.db.execute('SELECT COUNT(*) FROM observed_paper_events WHERE account=? AND payload=?',(account,canonical(fill).decode())).fetchone()[0]
        if matches!=1:raise ValueError('Cached response does not match exactly one reconciled journal fill')
        principal(self.paper.policy,key,permit,slug);guard()
        return dict(decision=decision,paper_result=response,recovered=True,historical_only=True,
            no_trade_attempted=True,requires_inventory_review=True,execution='DISABLED')

    def recover(self,key,permit,slug,account,decision_id,guard):
        """Read old committed fill or unfilled intent without fresh quotes or any order call."""
        with self.legacy.lock,self.coordinator.lock,self.paper.engine.lock:
            guard();owner=principal(self.paper.policy,key,permit,slug)
            self.paper.row(owner,slug,account)
            decision=self.coordinator.find_decision(key,permit,slug,account,decision_id,guard)
            if decision is None:raise ValueError('Decision not found for this owner/account/market')
            if decision['action']!='PROPOSE_ENTRY' or decision['mode']!='PAPER_ONLY':raise ValueError('Historical decision is not a paper entry')
            result=self._saved(key,permit,slug,account,decision,guard)
            if result is not None:return result
            principal(self.paper.policy,key,permit,slug);guard()
            return dict(decision=decision,status='UNFILLED_INTENT',paper_result=None,recovered=False,
                historical_only=True,no_trade_attempted=True,requires_inventory_review=True,execution='DISABLED')

    def step(self,key,permit,slug,account,guard):
        # Fixed lock order: legacy strategy -> coordinator -> single paper writer.
        with self.legacy.lock,self.coordinator.lock,self.paper.engine.lock:
            guard();owner=principal(self.paper.policy,key,permit,slug)
            if self.legacy.status=='RUNNING':raise ValueError('Pause legacy automatic paper strategy before agent entry')
            candidate,budget,state,market=self._context(owner,slug,account)
            old=self.coordinator.lookup(key,permit,[candidate],guard,binding=account)
            if old and old['action']=='PROPOSE_ENTRY':
                saved=self._saved(key,permit,slug,account,old,guard)
                if saved:return saved
            quantities=[amount(state['positions'].get(t,dict(qty='0'))['qty']) for t in market['tokens']]
            if set(state['positions'])-set(market['tokens']) or quantities[0]!=quantities[1]:
                raise ValueError('Unbalanced inventory: manual hedge review required before new agent entry')
            if old is None:
                decision=self.coordinator.evaluate(key,permit,[candidate],budget,guard,self.limits,binding=account)['decision']
            else:decision=old
            if decision['action']=='HOLD':return dict(decision=decision,execution='DISABLED',paper_result=None)
            risk_gate(decision,candidate,[slug],budget,self.clock(),self.limits)
            def commit_guard():
                guard();current=principal(self.paper.policy,key,permit,slug)
                fresh,new_budget,_,_=self._context(current,slug,account)
                if fresh['snapshot_id']!=decision['snapshot_id']:raise ValueError('Observation changed before virtual fill')
                risk_gate(decision,fresh,[slug],new_budget,self.clock(),self.limits)
            request=dict(side='BUY',outcome=decision['outcome'],qty=decision['qty'],limit=decision['limit'])
            result=self.paper.order(key,permit,slug,account,self._command_key(account,decision),request,commit_guard=commit_guard)
            partial=amount(result['fill']['qty'])!=amount(decision['qty'])
            return dict(decision=decision,paper_result=result,recovered=False,requires_inventory_review=True,
                partial_fill=partial,execution='DISABLED')
