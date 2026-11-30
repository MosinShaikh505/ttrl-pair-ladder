"""Single-writer paper execution engine with Decimal accounting and SQLite transactions."""
from __future__ import annotations
import copy, hashlib, json, math, sqlite3, statistics, threading, time, uuid
from decimal import Decimal
from pathlib import Path
from .market import D, money, fee, fixture, PolymarketReader
from .recovery import verify_database
from .ledger import reconcile

def encode(x): return json.dumps(x,default=lambda v:str(v) if isinstance(v,Decimal) else v,sort_keys=True,separators=(',',':'),allow_nan=False)
def public(x):return json.loads(json.dumps(x,default=lambda v:float(v) if isinstance(v,Decimal) else v,allow_nan=False))
class Rejected(ValueError):pass
DEFAULTS=dict(max_order=50,max_exposure=500,loss_limit=200,min_edge=.005,entry_edge=.025,order_size=12,slippage=.012)

class Engine:
    def __init__(self,path='data/terminal.sqlite3'):
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        self.lock=threading.RLock();self.changed=threading.Condition(self.lock);self.db=sqlite3.connect(path,check_same_thread=False)
        self.db.row_factory=sqlite3.Row
        self.db.executescript('''PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,state TEXT NOT NULL,created REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT,session TEXT NOT NULL,kind TEXT NOT NULL,payload TEXT NOT NULL,prev TEXT NOT NULL,hash TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS event_session ON events(session,seq);
        CREATE TABLE IF NOT EXISTS commands(session TEXT NOT NULL,key TEXT NOT NULL,request TEXT NOT NULL,response TEXT NOT NULL,PRIMARY KEY(session,key));
        CREATE UNIQUE INDEX IF NOT EXISTS command_global_key ON commands(key);''')
        try:self.startup_verification=verify_database(self.db)
        except Exception:
            self.db.close();raise
        row=self.db.execute('SELECT state FROM sessions ORDER BY created DESC LIMIT 1').fetchone()
        self.s=json.loads(row['state']) if row else self.fresh()
        self.s['running']=False # restart must never silently resume execution
        self.reader=PolymarketReader();self.feed=fixture(self.s['tick']);self.live_busy=False
        self._revision=0;self._persist();self.stop=threading.Event();self.worker_expected=False;self.worker_heartbeat=time.monotonic()
    @staticmethod
    def fresh():
        return dict(id=uuid.uuid4().hex[:12],tick=0,running=False,speed=1,killed=False,
          fill_count=0,highwater='10000.000000',max_drawdown='0',cash='10000.000000',initial='10000.000000',fees='0',realized='0',positions={},
          fills=[],settlements=[],history=[],trace=[],config=DEFAULTS.copy(),last_open={},consumed={},created=time.time())
    def _persist(self):
        self.db.execute('INSERT INTO sessions VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET state=excluded.state',(self.s['id'],encode(self.s),self.s['created']))
        self.db.commit();self._revision+=1
        with self.changed:self.changed.notify_all()
    def log(self,kind,payload):
        prev=self.db.execute('SELECT hash FROM events WHERE session=? ORDER BY seq DESC LIMIT 1',(self.s['id'],)).fetchone()
        prev=prev[0] if prev else '0'*64;p=encode(payload)
        h=hashlib.sha256((prev+'|'+kind+'|'+p).encode()).hexdigest()
        self.db.execute('INSERT INTO events(session,kind,payload,prev,hash) VALUES(?,?,?,?,?)',(self.s['id'],kind,p,prev,h))
        self.s['trace'].append(dict(tick=self.s['tick'],kind=kind,detail=payload.get('reason',kind)))
        self.s['trace']=self.s['trace'][-80:]
    def audit(self):
        prev='0'*64;count=0;records=[]
        for row in self.db.execute('SELECT * FROM events WHERE session=? ORDER BY seq',(self.s['id'],)):
            digest=hashlib.sha256((prev+'|'+row['kind']+'|'+row['payload']).encode()).hexdigest()
            if row['prev']!=prev or row['hash']!=digest:return dict(valid=False,count=count,head=prev)
            prev=digest;count+=1;records.append((row['kind'],json.loads(row['payload'])))
        try:reconcile(self.s,records)
        except (ValueError,TypeError,KeyError,ArithmeticError):return dict(valid=False,count=count,head=prev,reconciled=False)
        return dict(valid=True,count=count,head=prev,reconciled=True)
    def _pos(self,market):
        return self.s['positions'].setdefault(market,dict(asset=market.split('-')[0],UP=0,DOWN=0,up_cost='0',down_cost='0',first_tick=self.s['tick']))
    def exposure(self):return sum((D(p['up_cost'])+D(p['down_cost']) for p in self.s['positions'].values()),D(0))
    def equity(self):
        mark=D(0)
        for m,p in self.s['positions'].items():
            a=self.feed.get(p['asset']);books=a['books'] if a and a['market']==m else None
            paired=min(p['UP'],p['DOWN']);mark+=paired # contractual paired payout, unrealized until settlement
            for side in ('UP','DOWN'):
                residual=p[side]-paired
                if not residual:continue
                if books:
                    # Conservatively mark residual at depth-weighted bid, zero value for excess depth.
                    left=residual
                    for price,q in books[side].bids:
                        n=min(q,left);mark+=D(n)*price-fee(n,price,books[side].fee_rate);left-=n
                        if left==0:break
        return money(D(self.s['cash'])+mark)
    def buy(self,asset,side,qty,limit):
        if asset not in self.feed or side not in ('UP','DOWN'):raise Rejected('Invalid asset or outcome')
        if isinstance(qty,bool) or not isinstance(qty,int) or not 1<=qty<=500:raise Rejected('Quantity must be 1–500 whole shares')
        try:limit=D(str(limit))
        except Exception:raise Rejected('Invalid limit price')
        if not limit.is_finite() or not 0<limit<1:raise Rejected('Limit price must be between 0 and 1')
        if self.s['killed']:raise Rejected('Kill switch active; start a new session to rearm')
        c=self.s['config'];equity=self.equity()
        if D(self.s['initial'])-equity>=D(str(c['loss_limit'])):raise Rejected('Session loss limit reached')
        market=self.feed[asset]['market'];book=self.feed[asset]['books'][side]
        book.validate(self.s['tick'])
        max_price=min(limit,book.asks[0][0]+D(str(c['slippage'])))
        consumed=self.s['consumed'];fills=[];left=qty;total=D(0);fees=D(0)
        for price,depth in book.asks:
            if price>max_price:break
            key=f'{market}:{side}:{price}';available=max(0,depth-consumed.get(key,0))
            q=min(left,available)
            if q:
                cost=money(D(q)*price);f=fee(q,price,book.fee_rate)
                fills.append(dict(price=str(price),qty=q,cost=str(cost),fee=str(f),key=key));total+=cost+f;fees+=f;left-=q
            if left==0:break
        got=qty-left
        if not got:raise Rejected('No executable depth within limit / slippage guard')
        if total>D(str(c['max_order'])):raise Rejected('Maximum order notional exceeded (including fees)')
        if self.exposure()+total>D(str(c['max_exposure'])):raise Rejected('Portfolio exposure limit exceeded')
        if total>D(self.s['cash']):raise Rejected('Insufficient paper cash')
        # All validation completes before a single mutable balance or level is touched.
        for fill in fills: consumed[fill['key']]=consumed.get(fill['key'],0)+fill['qty']
        p=self._pos(market);paired_before=min(p['UP'],p['DOWN']);p[side]+=got;ck='up_cost' if side=='UP' else 'down_cost'
        p[ck]=str(money(D(p[ck])+total));self.s['cash']=str(money(D(self.s['cash'])-total));self.s['fees']=str(money(D(self.s['fees'])+fees))
        fill=dict(id=uuid.uuid4().hex[:12],tick=self.s['tick'],asset=asset,market=market,side=side,
          paired_added=min(p['UP'],p['DOWN'])-paired_before,requested=qty,qty=got,unfilled=left,status='FILLED' if left==0 else 'PARTIAL',cost=str(money(total)),fee=str(money(fees)),
          price=str(money((total-fees)/got)),levels=[{k:v for k,v in f.items() if k!='key'} for f in fills],source='SYNTHETIC PAPER')
        self.s['fill_count']=self.s.get('fill_count',0)+1;self.s['fills'].append(fill);self.s['fills']=self.s['fills'][-500:]
        self.log('FILL',dict(**fill,reason=f'BUY {side} {asset} · {got}/{qty} shares · ${total:.4f} incl fees'))
        eq=self.equity()
        self.s['highwater']=str(max(D(self.s.get('highwater','10000')),eq))
        self.s['max_drawdown']=str(max(D(self.s.get('max_drawdown','0')),D(self.s['highwater'])-eq))
        if D(self.s['initial'])-eq>=D(str(c['loss_limit'])):
            self.s['killed']=True;self.s['running']=False;self.log('KILL',dict(reason='Post-fill session loss limit reached; new orders blocked'))
        return fill
    def _settle(self,previous):
        for asset,a in previous.items():
            p=self.s['positions'].pop(a['market'],None)
            if not p:continue
            winner='UP' if a['spot']>=a['strike'] else 'DOWN'
            payout=D(p[winner]);cost=D(p['up_cost'])+D(p['down_cost']);pnl=money(payout-cost)
            self.s['cash']=str(money(D(self.s['cash'])+payout));self.s['realized']=str(money(D(self.s['realized'])+pnl))
            row=dict(tick=self.s['tick'],asset=asset,market=a['market'],winner=winner,payout=str(payout),cost=str(cost),pnl=str(pnl),paired=min(p['UP'],p['DOWN']),UP=p['UP'],DOWN=p['DOWN'])
            self.s['settlements'].append(row)
            self.log('SETTLE',dict(**row,reason=f'{asset} {winner} won · payout ${payout} · net ${pnl}'))
    def strategy(self):
        if self.s['killed']:return
        for asset,a in self.feed.items():
            p=self.s['positions'].get(a['market']);cfg=self.s['config']
            if p and p['UP']!=p['DOWN']:
                held='UP' if p['UP']>p['DOWN'] else 'DOWN';opp='DOWN' if held=='UP' else 'UP'
                avg=D(p['up_cost' if held=='UP' else 'down_cost'])/p[held]
                qty=min(abs(p['UP']-p['DOWN']),cfg['order_size']);b=a['books'][opp]
                worst=b.asks[0][0]+D(str(cfg['slippage']))
                pair=avg+worst+fee(1,worst,b.fee_rate)
                if pair<=1-D(str(cfg['min_edge'])):
                    try:self.buy(asset,opp,qty,worst)
                    except Rejected as e:self.log('GUARD',dict(reason=str(e)))
                elif self.s['tick']%12==0:self.log('HOLD',dict(reason=f'{asset}: second-leg net pair {pair:.4f} > allowed; residual held'))
                continue
            if a['remaining']<=30 or self.s['tick']-self.s['last_open'].get(asset,-100)<15:continue
            fair=a['fair'];choices=[]
            for side,pfair in [('UP',fair),('DOWN',1-fair)]:
                b=a['books'][side];ask=b.asks[0][0];net=D(str(pfair))-ask-fee(1,ask,b.fee_rate)
                choices.append((net,side))
            edge,side=max(choices)
            if edge>=D(str(cfg['entry_edge'])):
                try:
                    self.buy(asset,side,cfg['order_size'],a['books'][side].asks[0][0]+D(str(cfg['slippage'])))
                    self.s['last_open'][asset]=self.s['tick']
                except Rejected as e:
                    if self.s['tick']%15==0:self.log('GUARD',dict(reason=str(e)))
    def _step(self,trade=False):
        old=self.feed;self.s['tick']+=1;self.s['consumed']={};self.feed=fixture(self.s['tick'])
        if self.s['tick']%300==0:self._settle(old)
        if trade:self.strategy()
        eq=self.equity()
        self.s['highwater']=str(max(D(self.s.get('highwater','10000')),eq))
        self.s['max_drawdown']=str(max(D(self.s.get('max_drawdown','0')),D(self.s['highwater'])-eq))
        if D(self.s['initial'])-eq>=D(str(self.s['config']['loss_limit'])) and not self.s['killed']:
            self.s['killed']=True;self.s['running']=False;self.log('KILL',dict(reason='Session loss limit reached'))
        h=dict(tick=self.s['tick'],equity=float(eq),pnl=float(eq-D(self.s['initial'])),
            realized=float(D(self.s['realized'])),exposure=float(self.exposure()),
            btc=self.feed['BTC']['spot'],eth=self.feed['ETH']['spot'],
            up=float(self.feed['BTC']['books']['UP'].asks[0][0]),down=float(self.feed['BTC']['books']['DOWN'].asks[0][0]),
            fair=self.feed['BTC']['fair'],eth_up=float(self.feed['ETH']['books']['UP'].asks[0][0]),eth_fair=self.feed['ETH']['fair'],eth_down=float(self.feed['ETH']['books']['DOWN'].asks[0][0]))
        self.s['history'].append(h);self.s['history']=self.s['history'][-600:]
    def advance(self,count=1,trade=False):
        with self.lock:
            backup=copy.deepcopy(self.s)
            try:
                for _ in range(count):self._step(trade)
                self._persist()
            except Exception:
                self.db.rollback();self.s=backup;self.feed=fixture(self.s['tick']);raise
    def command(self,key,cmd):
        with self.lock:
            if not isinstance(key,str) or not 8<=len(key)<=128:raise Rejected('Idempotency-Key required (8–128 characters)')
            if not self.audit()['valid']:raise Rejected('Journal/accounting integrity failed; restore a verified backup')
            encoded=encode(cmd);sid=self.s['id']
            saved=self.db.execute('SELECT request,response FROM commands WHERE key=?',(key,)).fetchone()
            if saved:
                if saved['request']!=encoded:raise Rejected('Idempotency key reused with different command')
                return json.loads(saved['response'])
            backup=copy.deepcopy(self.s)
            try:
                action=cmd.get('action');result={}
                if action=='run':
                    if self.s['killed']:raise Rejected('Kill switch active; start a new session')
                    self.s['running']=True;self.log('RUN',dict(reason='Synthetic paper strategy started'))
                elif action=='pause':self.s['running']=False;self.log('PAUSE',dict(reason='Strategy paused; paper clock paused'))
                elif action=='kill':self.s['killed']=True;self.s['running']=False;self.log('KILL',dict(reason='Operator kill switch; all new buys blocked, inventory retained'))
                elif action=='step':
                    if self.s['running']:raise Rejected('Pause before manual stepping')
                    count=cmd.get('count',1)
                    if isinstance(count,bool) or not isinstance(count,int) or not 1<=count<=300:raise Rejected('Step count must be 1–300')
                    for _ in range(count):self._step(False)
                elif action=='speed':
                    if cmd.get('value') not in (1,10,60):raise Rejected('Invalid replay speed')
                    self.s['speed']=cmd['value']
                elif action=='order':result=self.buy(cmd.get('asset'),cmd.get('side'),cmd.get('qty'),cmd.get('limit'))
                elif action=='config':
                    if self.s['running']:raise Rejected('Pause before changing risk limits')
                    vals=cmd.get('values',{});bounds=dict(max_order=(1,500),max_exposure=(1,5000),loss_limit=(1,2000),min_edge=(.001,.1),entry_edge=(.001,.2),order_size=(1,100),slippage=(0,.05))
                    if not isinstance(vals,dict) or set(vals)-set(bounds):raise Rejected('Unknown risk setting')
                    for k,v in vals.items():
                        lo,hi=bounds[k]
                        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi:raise Rejected(f'Invalid {k}: allowed {lo}–{hi}')
                        if k=='order_size' and not isinstance(v,int):raise Rejected('Order size must be an integer')
                    merged={**self.s['config'],**vals}
                    if merged['max_order']>merged['max_exposure']:raise Rejected('Order limit cannot exceed portfolio limit')
                    if D(str(merged['max_exposure']))<self.exposure():raise Rejected('New exposure cap is below existing inventory')
                    self.s['config']=merged;self.log('CONFIG',dict(reason='Risk limits updated',values=vals))
                elif action=='new_session':
                    self.s['running']=False
                    self.db.execute('UPDATE sessions SET state=? WHERE id=?',(encode(self.s),sid))
                    self.s=self.fresh();self.feed=fixture(0);self.log('SESSION',dict(reason='New $10,000 synthetic paper account; earlier session retained'))
                else:raise Rejected('Unknown action')
                result=dict(ok=True,session=self.s['id'],action=action,result=public(result))
                self.db.execute('INSERT INTO commands VALUES(?,?,?,?)',(sid,key,encoded,encode(result)))
                self._persist();return result
            except Exception:
                self.db.rollback();self.s=backup;self.feed=fixture(self.s['tick']);raise
    def snapshot(self):
        with self.lock:
            s=self.s;eq=self.equity();fills=s['fills'];settled=s['settlements'];cfg=s['config']
            positions=[];paired=0;resid=0;lock=D(0)
            for market,p in s['positions'].items():
                q=min(p['UP'],p['DOWN']);paired+=q;resid+=abs(p['UP']-p['DOWN'])
                avgup=D(p['up_cost'])/p['UP'] if p['UP'] else D(0);avgdn=D(p['down_cost'])/p['DOWN'] if p['DOWN'] else D(0)
                edge=D(q)*(1-avgup-avgdn);lock+=edge
                positions.append(dict(market=market,**p,paired=q,residual=abs(p['UP']-p['DOWN']),pair_cost=float(avgup+avgdn) if q else None,locked_edge=float(edge)))
            t=max(1,s['tick']);sizes=[float(f['cost']) for f in fills];real=[float(x['pnl']) for x in settled]
            hist=s['history']
            return public(dict(session=s['id'],tick=s['tick'],running=s['running'],speed=s['speed'],killed=s['killed'],
                provenance='SYNTHETIC RESEARCH · NOT LIVE TRADING',cash=D(s['cash']),initial=D(s['initial']),
                equity=eq,pnl=eq-D(s['initial']),realized=D(s['realized']),fees=D(s['fees']),exposure=self.exposure(),
                paired=paired,residual=resid,locked_edge=lock,positions=positions,fills=fills[-60:][::-1],settlements=settled[-60:],
                history=hist,trace=s['trace'][-35:][::-1],config=cfg,
                metrics=dict(win_rate=sum(x>0 for x in real)/len(real) if real else None,settled=len(real),fills=s.get('fill_count',len(fills)),
                    per_hour=s.get('fill_count',len(fills))*3600/t,avg_fill=statistics.mean(sizes) if sizes else None,
                    median_fill=statistics.median(sizes) if sizes else None,drawdown=float(D(s.get('max_drawdown','0')))),
                markets={asset:{**{k:v for k,v in a.items() if k!='books'},'books':{side:b.public() for side,b in a['books'].items()}} for asset,a in self.feed.items()},
                analytics=analytics(hist,real),audit=self.audit(),live=self.reader.public()))
    def worker(self):
        self.worker_expected=True;self.worker_heartbeat=time.monotonic()
        while not self.stop.wait(1):
            self.worker_heartbeat=time.monotonic()
            try:
                with self.lock:
                    if self.s['running']:
                        if not self.audit()['valid']:raise Rejected('Journal/accounting integrity failed')
                        self.advance(self.s['speed'],trade=True)
            except Exception as exc:
                with self.lock:
                    self.s['running']=False;self.s['killed']=True
                    self.log('FAULT',dict(reason=f'Worker stopped: {type(exc).__name__}'));self._persist()
    def close(self):self.stop.set();self.db.close()

def pearson(a,b):
    if len(a)<3:return None
    ma=statistics.mean(a);mb=statistics.mean(b)
    den=math.sqrt(sum((x-ma)**2 for x in a)*sum((x-mb)**2 for x in b))
    return sum((x-ma)*(y-mb) for x,y in zip(a,b))/den if den>1e-14 else None

def eigenvalues(matrix):
    """Jacobi diagonalization of a real symmetric matrix (4x4 correlation)."""
    a=copy.deepcopy(matrix);n=len(a)
    for _ in range(100):
        p,q=max(((i,j) for i in range(n) for j in range(i+1,n)),key=lambda ij:abs(a[ij[0]][ij[1]]))
        if abs(a[p][q])<1e-10:break
        angle=.5*math.atan2(2*a[p][q],a[q][q]-a[p][p]);c=math.cos(angle);s=math.sin(angle)
        app,aqq,apq=a[p][p],a[q][q],a[p][q]
        a[p][p]=c*c*app-2*s*c*apq+s*s*aqq;a[q][q]=s*s*app+2*s*c*apq+c*c*aqq;a[p][q]=a[q][p]=0
        for k in range(n):
            if k in (p,q):continue
            kp,kq=a[k][p],a[k][q];a[k][p]=a[p][k]=c*kp-s*kq;a[k][q]=a[q][k]=s*kp+c*kq
    vals=sorted([max(0,a[i][i]) for i in range(n)],reverse=True);total=sum(vals)
    return [v/total for v in vals] if total else []

def analytics(hist,real):
    recent=hist[-120:];cols=[]
    for key in ('btc','eth','up','eth_up'):
        vals=[h[key] for h in recent];cols.append([b-a for a,b in zip(vals,vals[1:])])
    corr=[[pearson(a,b) for b in cols] for a in cols]
    pca=eigenvalues(corr) if all(v is not None for row in corr for v in row) else []
    costs=[h['up']+h['down'] for h in recent];sd=statistics.pstdev(costs) if costs else 0
    z=(costs[-1]-statistics.mean(costs))/sd if sd>1e-12 else None
    # Normal approximation for mean of synthetic settlement P&L, only after n>=5.
    inference=None
    if len(real)>=5:
        mean=statistics.mean(real);se=statistics.stdev(real)/math.sqrt(len(real))
        inference=dict(mean=mean,se=se,low=mean-1.96*se,high=mean+1.96*se,n=len(real),method='Normal approximation; synthetic settlements only; not a calibrated posterior')
    return dict(correlation=corr,pca=pca,pair_z=z,mean_inference=inference,samples=len(recent),labels=['BTC Δ','ETH Δ','BTC UP Δ','ETH UP Δ'])
