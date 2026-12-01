"""Manual virtual trading on approved, fresh observed books. No network or signer."""
import copy
import hashlib
import json
import time
import uuid
from decimal import Decimal, ROUND_HALF_EVEN
from .access import canonical, strict_json

ZERO=Decimal(0)
INITIAL=Decimal('10000.000000')
FEE_RATE=Decimal('.01')  # Explicit illustrative fee, NOT a venue-certified schedule.
MAX_FILLS=10000
MAX_EVENT_BYTES=8*1024*1024


def amount(value):
    if isinstance(value,bool):raise ValueError('Invalid decimal amount')
    try:n=Decimal(str(value))
    except (ValueError,TypeError,ArithmeticError) as exc:raise ValueError('Invalid decimal amount') from exc
    if not n.is_finite():raise ValueError('Non-finite decimal amount')
    return n


def money(n):return n.quantize(Decimal('.000001'),rounding=ROUND_HALF_EVEN)


def authorized(policy,key,permit,slug):
    if not isinstance(slug,str) or not 3<=len(slug)<=160 or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in slug):raise ValueError('Exact market slug required')
    policy.authorize(key,permit,'polymarket.read',slug)
    return policy.authorize(key,permit,'research.paper',slug)


def initial():return dict(cash=str(INITIAL),fees='0',realized='0',positions={},fills=0,liquidity={},condition=None)


def apply_fill(state,fill):
    """Pure reducer used for transactional application and all-history reconstruction."""
    if state['condition'] is not None and state['condition']!=fill['condition']:raise ValueError('Observed paper condition changed')
    state['condition']=fill['condition']
    side=fill['side'];token=fill['token'];qty=amount(fill['qty'])
    if side not in ('BUY','SELL') or qty<=0 or qty>500:raise ValueError('Invalid paper fill')
    total=ZERO;fee=ZERO;quantity=ZERO
    for level in fill['levels']:
        p=amount(level['price']);q=amount(level['qty'])
        if not 0<p<1 or q<=0:raise ValueError('Invalid paper fill level')
        total+=money(p*q);fee+=money(q*p*(1-p)*FEE_RATE);quantity+=q
    if quantity!=qty or money(total)!=amount(fill['notional']) or money(fee)!=amount(fill['fee']):raise ValueError('Paper fill accounting mismatch')
    position=state['positions'].get(token,dict(outcome=fill['outcome'],qty='0',cost='0'))
    old_qty=amount(position['qty']);old_cost=amount(position['cost'])
    if position['outcome']!=fill['outcome']:raise ValueError('Paper token/outcome changed')
    cash=amount(state['cash']);realized=amount(state['realized'])
    if side=='BUY':
        cash-=total+fee;new_qty=old_qty+qty;cost=old_cost+total+fee
    else:
        if qty>old_qty:raise ValueError('No short selling in paper account')
        basis=old_cost if qty==old_qty else money(old_cost*qty/old_qty)
        cash+=total-fee;realized+=total-fee-basis;new_qty=old_qty-qty;cost=old_cost-basis
    if cash<0:raise ValueError('Insufficient virtual cash')
    state['cash']=str(money(cash));state['realized']=str(money(realized))
    state['fees']=str(money(amount(state['fees'])+fee));state['fills']+=1
    if new_qty:state['positions'][token]=dict(outcome=fill['outcome'],qty=str(new_qty),cost=str(money(cost)))
    else:state['positions'].pop(token,None)
    # Consumption is reconstructed too; identical repeated snapshots cannot replenish it.
    now=fill['received_at']
    state['liquidity']={k:v for k,v in state['liquidity'].items() if now-v['at']<=18}
    for level in fill['levels']:
        key=level['liquidity_key'];old=state['liquidity'].get(key,dict(qty='0',at=now))
        state['liquidity'][key]=dict(qty=str(amount(old['qty'])+amount(level['qty'])),at=now)
    if len(state['liquidity'])>2000:raise ValueError('Paper liquidity tracking capacity reached')


def verify_account(db,row):
    state=initial();previous='0'*64;count=0
    for event in db.execute('SELECT seq,payload,prev,hash FROM observed_paper_events WHERE account=? ORDER BY seq',(row['id'],)):
        count+=1
        if count>MAX_FILLS or event['seq']!=count:raise ValueError('Paper event order/size mismatch')
        digest=hashlib.sha256((previous+'|'+event['payload']).encode()).hexdigest()
        if event['prev']!=previous or event['hash']!=digest:raise ValueError('Paper journal checksum mismatch')
        apply_fill(state,strict_json(event['payload']));previous=digest
    if strict_json(row['state'])!=state:raise ValueError('Observed paper state does not reconcile with journal')
    return dict(valid=True,fills=count,head=previous,state=state)


def verify_observed_accounts(db):
    exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='observed_paper_accounts'").fetchone()
    if not exists:return dict(accounts=0,valid=True)
    # Recovery callers may use tuple rows. Keep row handling independent of connection row_factory.
    names=[x[1] for x in db.execute('PRAGMA table_info(observed_paper_accounts)')]
    accounts=list(db.execute('SELECT * FROM observed_paper_accounts'))
    old=db.row_factory
    import sqlite3
    try:
        db.row_factory=sqlite3.Row
        for raw in accounts:verify_account(db,dict(zip(names,raw)))
    finally:db.row_factory=old
    return dict(accounts=len(accounts),valid=True)


class ObservedPaper:
    def __init__(self,engine,policy,clock=time.time):
        self.engine=engine;self.policy=policy;self.clock=clock
        with engine.lock:
            engine.db.executescript('''
            CREATE TABLE IF NOT EXISTS observed_paper_accounts(
              id TEXT PRIMARY KEY,account_id TEXT NOT NULL,device_id TEXT NOT NULL,slug TEXT NOT NULL,
              state TEXT NOT NULL,created REAL NOT NULL,UNIQUE(account_id,device_id,slug));
            CREATE TABLE IF NOT EXISTS observed_paper_events(
              account TEXT NOT NULL REFERENCES observed_paper_accounts(id),seq INTEGER NOT NULL,
              payload TEXT NOT NULL,prev TEXT NOT NULL,hash TEXT NOT NULL,PRIMARY KEY(account,seq));
            CREATE TABLE IF NOT EXISTS observed_paper_commands(
              account TEXT NOT NULL REFERENCES observed_paper_accounts(id),key TEXT NOT NULL,
              request TEXT NOT NULL,response TEXT NOT NULL,PRIMARY KEY(account,key));
            ''');engine.db.commit()
            verify_observed_accounts(engine.db)

    def row(self,principal,slug,account):
        if not isinstance(account,str) or len(account)!=32:raise ValueError('Invalid observed paper account')
        row=self.engine.db.execute('SELECT * FROM observed_paper_accounts WHERE id=? AND account_id=? AND device_id=? AND slug=?',
            (account,principal['account_id'],principal['device_id'],slug)).fetchone()
        if not row:raise ValueError('Observed paper account not found for this principal/market')
        return row

    def create(self,key,permit,slug):
        principal=authorized(self.policy,key,permit,slug)
        with self.engine.lock:
            db=self.engine.db
            row=db.execute('SELECT id FROM observed_paper_accounts WHERE account_id=? AND device_id=? AND slug=?',
                           (principal['account_id'],principal['device_id'],slug)).fetchone()
            if row:account=row['id']
            else:
                if db.execute('SELECT COUNT(*) FROM observed_paper_accounts').fetchone()[0]>=100:raise ValueError('Observed paper account capacity reached')
                account=uuid.uuid4().hex
                authorized(self.policy,key,permit,slug)
                db.execute('INSERT INTO observed_paper_accounts VALUES(?,?,?,?,?,?)',
                    (account,principal['account_id'],principal['device_id'],slug,canonical(initial()).decode(),self.clock()));db.commit()
        return self.snapshot(key,permit,slug,account)

    def snapshot(self,key,permit,slug,account):
        principal=authorized(self.policy,key,permit,slug)
        with self.engine.lock:
            row=self.row(principal,slug,account);proof=verify_account(self.engine.db,row)
            fills=[strict_json(x[0]) for x in self.engine.db.execute('SELECT payload FROM observed_paper_events WHERE account=? ORDER BY seq DESC LIMIT 30',(account,))]
        authorized(self.policy,key,permit,slug)
        return dict(account=account,market_slug=slug,mode='OBSERVED_DATA_PAPER_ONLY',execution='DISABLED',
                    state={k:v for k,v in proof['state'].items() if k!='liquidity'},fills=fills,
                    audit={k:v for k,v in proof.items() if k!='state'},
                    assumptions=dict(fee_rate=str(FEE_RATE),max_order='50',max_exposure='500',loss_limit='200',
                        initial_cash=str(INITIAL),matching='Snapshot depth; no queue, latency or venue fee certification'),
                    settlement='No automatic payouts; an official resolution/redemption adapter is not connected')

    def book(self,principal,slug):
        row=self.engine.db.execute('''SELECT id,received_at,payload FROM research_observations
          WHERE account_id=? AND device_id=? AND CASE WHEN json_valid(payload) THEN json_extract(payload,'$.market.market.slug') END=?
          ORDER BY id DESC LIMIT 1''',(principal['account_id'],principal['device_id'],slug)).fetchone()
        if not row or not -2<=self.clock()-row['received_at']<=15:raise ValueError('Fresh approved observed market snapshot required')
        if len(row['payload'].encode())>2*1024*1024:raise ValueError('Observed snapshot exceeds bounds')
        payload=strict_json(row['payload']);live=payload['market'];market=live['market']
        if market.get('slug')!=slug or market.get('closed') is not False or market.get('active') is not True or market.get('accepting_orders') is not True:
            raise ValueError('Observed market is not active/accepting orders')
        if not isinstance(market.get('id'),str) or not market['id']:raise ValueError('Observed market condition identity required')
        from datetime import datetime
        try:
            end_date=datetime.fromisoformat(market['end'].replace('Z','+00:00'))
            if end_date.tzinfo is None:raise ValueError('Timezone required')
            end=end_date.timestamp()
        except Exception:raise ValueError('Observed market end timestamp required')
        if self.clock()>=end:raise ValueError('Observed market has ended; no synthetic settlement is allowed')
        from .data_quality import assess
        quality=assess(live,self.clock())
        if not quality['safe_for_snapshot_paper']:raise ValueError('Data quality blocked: '+', '.join(quality['reasons']))
        tokens=market['tokens'];outcomes=market['outcomes'];books=live['books']
        if not isinstance(tokens,list) or not isinstance(outcomes,list) or len(tokens)!=2 or len(outcomes)!=2 or len(set(tokens))!=2 or len(set(outcomes))!=2:raise ValueError('Invalid binary market mapping')
        for outcome,token in zip(outcomes,tokens):
            b=books[outcome]
            if b.get('token')!=token or not -2<=self.clock()-float(b['timestamp'])<=15:raise ValueError('Stale or mismatched observed token book')
            for side in ('bids','asks'):
                levels=b[side]
                if not isinstance(levels,list) or not 1<=len(levels)<=15:raise ValueError('Invalid observed depth')
                prices=[]
                for price,qty in levels:
                    p,q=amount(price),amount(qty)
                    if not 0<p<1 or q<=0:raise ValueError('Invalid observed price/depth')
                    prices.append(p)
                if len(set(prices))!=len(prices) or prices!=sorted(prices,reverse=side=='bids'):raise ValueError('Unsorted/duplicate observed depth')
            if amount(b['bids'][0][0])>=amount(b['asks'][0][0]):raise ValueError('Crossed observed book')
        return row,market,books

    def order(self,key,permit,slug,account,idempotency,request,commit_guard=None):
        principal=authorized(self.policy,key,permit,slug)
        if not isinstance(idempotency,str) or not 8<=len(idempotency)<=128:raise ValueError('Idempotency-Key required (8–128 characters)')
        if not isinstance(request,dict) or set(request)!={'outcome','side','qty','limit'}:raise ValueError('Exact observed paper order fields required')
        side=request['side'];qty=amount(request['qty']);limit=amount(request['limit']);encoded=canonical(request).decode()
        if side not in ('BUY','SELL') or qty!=qty.to_integral_value() or not 1<=qty<=500 or not 0<limit<1:raise ValueError('Invalid paper side, whole-share quantity or limit')
        with self.engine.lock:
            db=self.engine.db;row=self.row(principal,slug,account);proof=verify_account(db,row);state=copy.deepcopy(proof['state'])
            saved=db.execute('SELECT request,response FROM observed_paper_commands WHERE account=? AND key=?',(account,idempotency)).fetchone()
            if saved:
                if saved['request']!=encoded:raise ValueError('Paper idempotency key reused with another order')
                authorized(self.policy,key,permit,slug);return strict_json(saved['response'])
            if state['fills']>=MAX_FILLS:raise ValueError('Observed paper fill quota reached')
            observation,market,books=self.book(principal,slug)
            if state['condition'] is not None and state['condition']!=market['id']:raise ValueError('Observed market condition changed; account cannot be rebound')
            outcome=request['outcome']
            if outcome not in market['outcomes']:raise ValueError('Unknown observed outcome')
            token=market['tokens'][market['outcomes'].index(outcome)];book=books[outcome]
            if side=='SELL' and qty>amount(state['positions'].get(token,dict(qty='0'))['qty']):raise ValueError('Insufficient virtual shares')
            # Liquidation-based mark for the fixed loss cap; no payout or fair-value guess.
            equity=amount(state['cash'])
            for held,p in state['positions'].items():
                if held not in market['tokens']:raise ValueError('Market token mapping changed; paper execution blocked')
                b=books[market['outcomes'][market['tokens'].index(held)]];left=amount(p['qty'])
                for price,depth in b['bids']:
                    liquidity_key=hashlib.sha256(canonical(dict(condition=market.get('id'),token=held,stamp=b['timestamp'],side='SELL',price=str(amount(price))))).hexdigest()
                    available=max(ZERO,amount(depth)-amount(state['liquidity'].get(liquidity_key,dict(qty='0'))['qty']))
                    n=min(left,available);equity+=money(n*amount(price))-money(n*amount(price)*(1-amount(price))*FEE_RATE);left-=n
            if side=='BUY' and INITIAL-equity>=200:raise ValueError('Observed paper loss cap reached; only reductions allowed')
            levels=[];left=qty;notional=ZERO;fees=ZERO;now=self.clock()
            for price,depth in book['asks' if side=='BUY' else 'bids']:
                p=amount(price)
                if side=='BUY' and p>limit or side=='SELL' and p<limit:break
                liquidity_key=hashlib.sha256(canonical(dict(condition=market.get('id'),token=token,stamp=book['timestamp'],side=side,price=str(p)))).hexdigest()
                used=state['liquidity'].get(liquidity_key,dict(qty='0',at=now))
                take=min(left,max(ZERO,amount(depth)-amount(used['qty'])))
                take=take.quantize(Decimal('.000001'),rounding='ROUND_DOWN')
                if take<=0:continue
                n=money(take*p);f=money(take*p*(1-p)*FEE_RATE)
                levels.append(dict(price=str(p),qty=str(take),liquidity_key=liquidity_key));notional+=n;fees+=f;left-=take
                if left==0:break
            if not levels:raise ValueError('No unconsumed observed depth within limit')
            if notional<=0:raise ValueError('Observed paper fill below supported cash precision')
            if notional+fees>50:raise ValueError('Observed paper maximum order 50 exceeded')
            exposure=sum((amount(p['cost']) for p in state['positions'].values()),ZERO)
            if side=='BUY' and exposure+notional+fees>500:raise ValueError('Observed paper exposure cap 500 exceeded')
            fill=dict(condition=market['id'],side=side,outcome=outcome,token=token,qty=str(qty-left),requested=str(qty),unfilled=str(left),
                notional=str(money(notional)),fee=str(money(fees)),levels=levels,observation_id=observation['id'],
                source_received_at=observation['received_at'],source_ts=book['timestamp'],received_at=now,
                provenance='OBSERVED SNAPSHOT PAPER FILL',matching='ASSUMED SNAPSHOT DEPTH; NO REAL ORDER')
            apply_fill(state,fill)
            body=canonical(fill).decode();digest=hashlib.sha256((proof['head']+'|'+body).encode()).hexdigest()
            result=dict(ok=True,account=account,fill=fill,execution='DISABLED')
            total_bytes=db.execute('SELECT COALESCE(SUM(length(CAST(payload AS BLOB))),0) FROM observed_paper_events').fetchone()[0]
            if total_bytes+len(body.encode())>MAX_EVENT_BYTES:raise ValueError('Observed paper journal storage quota reached')
            try:
                authorized(self.policy,key,permit,slug)
                if commit_guard:commit_guard()
                db.execute('INSERT INTO observed_paper_events VALUES(?,?,?,?,?)',(account,state['fills'],body,proof['head'],digest))
                db.execute('UPDATE observed_paper_accounts SET state=? WHERE id=?',(canonical(state).decode(),account))
                db.execute('INSERT INTO observed_paper_commands VALUES(?,?,?,?)',(account,idempotency,encoded,canonical(result).decode()))
                db.commit()
            except Exception:
                db.rollback();raise
            return result
