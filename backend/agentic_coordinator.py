"""Development module: durable PAPER proposal coordination only. Never submits an order."""
import hashlib,os,re,sqlite3,threading,time
from pathlib import Path
from .access import AccessDenied,canonical,strict_json
from .agentic_planner import AgentLimits,plan,risk_gate

HEX=re.compile(r'^[a-f0-9]{64}$')
CANDIDATE_FIELDS={'slug','snapshot_id','active','closed','accepting_orders','end','timestamps','outcomes','asks','bids','depth'}
ACCOUNT_FIELDS={'killed','cash','exposure','daily_pnl'}
MAX_RECORDS=10000

def sha(raw):return hashlib.sha256(raw).hexdigest()
def row_hash(scope,batch,request,reservation,result,previous):
    return sha(canonical([scope,batch,request,reservation,result,previous]))

class DecisionCoordinator:
    def __init__(self,path,policy,clock=time.time):
        self.path=Path(path);self.policy=policy;self.clock=clock;self.lock=threading.RLock()
        self.path.parent.mkdir(parents=True,exist_ok=True)
        if self.path.is_symlink():raise ValueError('Journal path must not be a symlink')
        new=not self.path.exists()
        if new:
            fd=os.open(self.path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
        self.db=sqlite3.connect(self.path,isolation_level=None,check_same_thread=False,timeout=5)
        try:
            self.db.execute('PRAGMA trusted_schema=OFF')
            if not new:
                row=self.db.execute("SELECT version FROM agent_journal_meta").fetchall()
                if row!=[(1,)]:raise ValueError('Unsupported agent journal database')
            else:
                self.db.executescript("""
                CREATE TABLE agent_journal_meta(version INTEGER NOT NULL);
                INSERT INTO agent_journal_meta VALUES(1);
                CREATE TABLE agent_decisions(
                  seq INTEGER PRIMARY KEY AUTOINCREMENT,scope TEXT NOT NULL,batch TEXT NOT NULL,
                  request_hash TEXT NOT NULL,result TEXT NOT NULL,reservation TEXT,
                  previous TEXT NOT NULL,digest TEXT NOT NULL,
                  UNIQUE(scope,batch),UNIQUE(scope,reservation));
                """)
            self.db.execute('PRAGMA journal_mode=WAL')
            self.verify()
        except Exception:self.db.close();raise

    def verify(self):
        with self.lock:
            heads={};count=0
            for scope,batch,request,result,reservation,previous,digest in self.db.execute(
                'SELECT scope,batch,request_hash,result,reservation,previous,digest FROM agent_decisions ORDER BY seq'):
                count+=1
                if count>MAX_RECORDS:raise ValueError('Agent journal record limit')
                if any(not isinstance(s,str) or not HEX.fullmatch(s) for s in (scope,batch,request,previous,digest)):raise ValueError('Malformed journal identity')
                if reservation is not None and (not isinstance(reservation,str) or not HEX.fullmatch(reservation)):raise ValueError('Malformed observation reservation')
                if not isinstance(result,str) or len(result.encode())>16384:raise ValueError('Decision payload exceeds bounds')
                value=strict_json(result)
                if not isinstance(value,dict) or canonical(value).decode()!=result or value.get('mode')!='PAPER_ONLY' or value.get('action') not in ('HOLD','PROPOSE_ENTRY'):raise ValueError('Invalid paper decision')
                expected_previous=heads.get(scope,'0'*64)
                if previous!=expected_previous or row_hash(scope,batch,request,reservation,result,previous)!=digest:raise ValueError('Agent journal checksum mismatch')
                heads[scope]=digest
            return dict(records=count,heads=heads)

    def _owner(self,key,permit,candidates,guard):
        guard();identity=None
        for c in candidates:
            slug=c['slug']
            for permission in ('polymarket.read','research.paper','research.strategy'):
                p=self.policy.authorize(key,permit,permission,slug)
                current=(p['account_id'],p['device_id'])
                if identity is not None and identity!=current:raise AccessDenied('Agent principal changed during validation')
                identity=current
        if identity is None:raise ValueError('At least one candidate required')
        return sha(canonical(identity))

    def evaluate(self,key,permit,candidates,account,guard,limits=None,binding=None):
        # This internal API is NOT an HTTP boundary. Future caller must load reconciled server state.
        if not isinstance(candidates,list) or not 1<=len(candidates)<=50:raise ValueError('One to fifty candidate snapshots required')
        if not isinstance(account,dict) or set(account)!=ACCOUNT_FIELDS:raise ValueError('Only server risk-account fields accepted')
        if any(not isinstance(c,dict) or set(c)!=CANDIDATE_FIELDS for c in candidates):raise ValueError('Exact normalized candidate fields required')
        identities=[(c['slug'],c['snapshot_id']) for c in candidates]
        if any(not isinstance(s,str) or type(i) is not int or i<1 for s,i in identities) or len(set(s for s,_ in identities))!=len(identities):raise ValueError('One distinct current snapshot per market required')
        candidates=sorted(candidates,key=lambda c:c['slug']);limits=limits or AgentLimits()
        raw=canonical(dict(candidates=candidates,account=account,limits={k:str(v) for k,v in vars(limits).items()}))
        if len(raw)>65536:raise ValueError('Agent decision input exceeds bounds')
        # Keep held input values independent from caller mutation during authorization/locking.
        held=strict_json(raw);candidates=held['candidates'];account=held['account']
        owner=self._owner(key,permit,candidates,guard)
        scope=self._scope(owner,binding)
        batch=sha(canonical(sorted(identities)));request=sha(raw)
        with self.lock:
            self.db.execute('BEGIN IMMEDIATE')
            try:
                proof=self.verify()
                if self._owner(key,permit,candidates,guard)!=owner:raise AccessDenied('Agent principal changed')
                old=self.db.execute('SELECT request_hash,result FROM agent_decisions WHERE scope=? AND batch=?',(scope,batch)).fetchone()
                decision=plan(candidates,[c['slug'] for c in candidates],account,self.clock(),limits)
                if old:
                    if old[0]!=request:raise ValueError('Observation batch reused with changed risk/snapshot/policy inputs')
                    previous=strict_json(old[1])
                    if previous['action']=='PROPOSE_ENTRY':
                        selected=next(c for c in candidates if c['slug']==previous['slug'])
                        risk_gate(previous,selected,[c['slug'] for c in candidates],account,self.clock(),limits)
                    if self._owner(key,permit,candidates,guard)!=owner:raise AccessDenied('Agent principal changed before replay')
                    self.db.execute('COMMIT')
                    return dict(decision=previous,replayed=True,execution='DISABLED')
                if proof['records']>=MAX_RECORDS:raise ValueError('Agent journal capacity reached')
                reservation=None
                if decision['action']=='PROPOSE_ENTRY':
                    selected=next(c for c in candidates if c['slug']==decision['slug'])
                    risk_gate(decision,selected,[c['slug'] for c in candidates],account,self.clock(),limits)
                    reservation=sha(canonical([decision['slug'],decision['snapshot_id']]))
                    if self.db.execute('SELECT 1 FROM agent_decisions WHERE scope=? AND reservation=?',(scope,reservation)).fetchone():raise ValueError('Selected observation already has a proposal')
                result=canonical(decision).decode();previous=proof['heads'].get(scope,'0'*64)
                digest=row_hash(scope,batch,request,reservation,result,previous)
                self.db.execute('INSERT INTO agent_decisions(scope,batch,request_hash,result,reservation,previous,digest) VALUES(?,?,?,?,?,?,?)',(scope,batch,request,result,reservation,previous,digest))
                if self._owner(key,permit,candidates,guard)!=owner:raise AccessDenied('Agent principal changed before journal commit')
                self.db.execute('COMMIT')
                return dict(decision=decision,replayed=False,execution='DISABLED')
            except Exception:
                self.db.execute('ROLLBACK');raise

    @staticmethod
    def _scope(owner,binding=None):
        if binding is not None and (not isinstance(binding,str) or not re.fullmatch('[a-f0-9]{32}',binding)):raise ValueError('Virtual account binding must be a 32-character account ID')
        return sha(canonical([owner,binding]))

    def lookup(self,key,permit,candidates,guard,binding=None):
        """Read-only proposal lookup for exact batch; NOT permission to execute it."""
        if not isinstance(candidates,list) or not 1<=len(candidates)<=50:raise ValueError('Bounded snapshot batch required')
        owner=self._owner(key,permit,candidates,guard);scope=self._scope(owner,binding)
        batch=sha(canonical(sorted((c['slug'],c['snapshot_id']) for c in candidates)))
        with self.lock:
            self.verify()
            row=self.db.execute('SELECT result FROM agent_decisions WHERE scope=? AND batch=?',(scope,batch)).fetchone()
            if self._owner(key,permit,candidates,guard)!=owner:raise AccessDenied('Agent principal changed')
            return strict_json(row[0]) if row else None

    def find_decision(self,key,permit,slug,binding,decision_id,guard):
        """Owner/account-bound historical intent lookup. Never authorizes a new fill."""
        if not isinstance(decision_id,str) or not HEX.fullmatch(decision_id):raise ValueError('Exact decision digest required')
        if binding is None:raise ValueError('Virtual account binding required')
        candidates=[dict(slug=slug)]
        owner=self._owner(key,permit,candidates,guard);scope=self._scope(owner,binding)
        with self.lock:
            self.verify();matches=[]
            for row in self.db.execute('SELECT result FROM agent_decisions WHERE scope=? ORDER BY seq',(scope,)):
                result=strict_json(row[0])
                if result.get('decision_id')==decision_id and result.get('slug')==slug:matches.append(result)
            if self._owner(key,permit,candidates,guard)!=owner:raise AccessDenied('Agent principal changed during recovery lookup')
            if len(matches)>1:raise ValueError('Ambiguous historical decision')
            return matches[0] if matches else None

    def close(self):
        with self.lock:self.db.close()
